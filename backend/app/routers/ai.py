from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..deps import current_user, get_db, prefs_of, today_for
from ..models import AiRun, Goal, Task, User
from ..services import planner
from ..services.llm import LLMError, build_router
from ..services.schedule import schedule_nudges, task_out

router = APIRouter(prefix="/api/ai", tags=["ai"])


def budget_left(db: Session, user: User) -> int:
    used = db.scalar(select(func.count(AiRun.id)).where(AiRun.user_id == user.id, AiRun.run_date == today_for(user))) or 0
    return max(0, get_settings().ai_daily_budget - used)


@router.get("/budget")
def budget(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"left": budget_left(db, user), "daily": get_settings().ai_daily_budget}


@router.post("/plan")
def plan_today(force: bool = Query(False), user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Planner agent: today's missions from goals + carry-over. Falls back to a template when AI is unavailable."""
    td = today_for(user)
    existing = db.scalars(select(Task).where(Task.user_id == user.id, Task.source == "ai", Task.due_date == td)).unique().all()
    if existing and not force:
        return {"provider": "existing", "tasks": [task_out(t) for t in existing], "budget_left": budget_left(db, user)}

    goals = db.scalars(select(Goal).where(Goal.user_id == user.id, Goal.active.is_(True))).all()
    gl = [{"name": g.name, "why": g.why, "weekly_target_minutes": g.weekly_target_minutes} for g in goals]
    max_min = prefs_of(user)["max_minutes_per_day"]
    carry = db.scalars(select(Task).where(Task.user_id == user.id, Task.status == "pending", Task.due_date < td).limit(5)).unique().all()
    week = td - timedelta(days=7)
    done = db.scalar(select(func.count(Task.id)).where(Task.user_id == user.id, Task.status == "done", Task.due_date >= week)) or 0
    missed = db.scalar(select(func.count(Task.id)).where(Task.user_id == user.id, Task.status.in_(["pending", "skipped"]), Task.due_date >= week, Task.due_date < td)) or 0

    provider, tasks = "template", None
    llm_router = build_router(get_settings())
    if llm_router.providers and budget_left(db, user) > 0:
        prompt = planner.plan_prompt(gl, [{"title": c.title} for c in carry], {"done": done, "missed": missed}, max_min)
        try:
            provider, tasks = llm_router.generate_json(prompt, lambda d: planner.validate_plan(d, [g["name"] for g in gl], max_min), planner.SYSTEM)
            db.add(AiRun(user_id=user.id, run_date=td, kind="plan", provider=provider))
        except LLMError:
            tasks = None
    if tasks is None:
        provider, tasks = "template", planner.fallback_plan(gl, max_min)

    ids = {g.name: g.id for g in goals}
    created = []
    for t in tasks:
        row = Task(user_id=user.id, goal_id=ids.get(t["goal"]), title=t["title"], source="ai", est_minutes=t["minutes"],
                   priority=t["priority"], time_window=t["time_window"], due_date=td)
        db.add(row)
        created.append(row)
    db.flush()
    schedule_nudges(db, user, created)
    db.commit()
    return {"provider": provider, "tasks": [task_out(t) for t in created], "budget_left": budget_left(db, user)}
