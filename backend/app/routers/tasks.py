from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from ..deps import aware, current_user, get_db, today_for, user_tz
from ..models import Goal, Task, User
from ..schemas import TaskIn, TaskPatch
from ..services.schedule import clear_nudges, schedule_nudges, task_out
from ..services.stats import streak

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def _own(db: Session, user: User, task_id: int) -> Task:
    t = db.get(Task, task_id)
    if not t or t.user_id != user.id:
        raise HTTPException(404, "Task not found")
    return t


def _check_goal(db: Session, user: User, goal_id: int | None) -> None:
    if goal_id is not None:
        g = db.get(Goal, goal_id)
        if not g or g.user_id != user.id:
            raise HTTPException(422, "Unknown goal")


@router.get("")
def list_tasks(scope: str = Query("today", pattern="^(today|upcoming|history)$"), user: User = Depends(current_user), db: Session = Depends(get_db)):
    td = today_for(user)
    q = select(Task).where(Task.user_id == user.id)
    if scope == "today":
        q = q.where(or_(Task.due_date == td, and_(Task.status == "pending", or_(Task.due_date.is_(None), Task.due_date < td))))
        q = q.order_by(Task.status.desc(), Task.priority, Task.id)  # 'pending' sorts after 'done' desc -> reverse below
    elif scope == "upcoming":
        q = q.where(Task.status == "pending", Task.due_date > td).order_by(Task.due_date, Task.priority)
    else:
        q = q.where(Task.status.in_(["done", "skipped"])).order_by(Task.completed_at.desc().nullslast(), Task.id.desc()).limit(100)
    rows = list(db.scalars(q).unique())
    if scope == "today":
        rows.sort(key=lambda t: (t.status != "pending", t.priority, t.id))
    return [task_out(t) for t in rows]


@router.post("", status_code=201)
def create_task(body: TaskIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _check_goal(db, user, body.goal_id)
    t = Task(user_id=user.id, **body.model_dump())
    db.add(t)
    db.flush()
    schedule_nudges(db, user, [t])
    db.commit()
    db.refresh(t)
    return task_out(t)


@router.patch("/{task_id}")
def patch_task(task_id: int, body: TaskPatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = _own(db, user, task_id)
    data = body.model_dump(exclude_unset=True)
    _check_goal(db, user, data.get("goal_id"))
    for k, v in data.items():
        setattr(t, k, v)
    db.commit()
    db.refresh(t)
    return task_out(t)


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(_own(db, user, task_id))
    db.commit()


@router.post("/{task_id}/complete")
def complete(task_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = _own(db, user, task_id)
    t.status, t.completed_at = "done", datetime.now(timezone.utc)
    clear_nudges(db, t)
    db.commit()
    return task_out(t)


@router.post("/{task_id}/skip")
def skip(task_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = _own(db, user, task_id)
    t.status, t.completed_at = "skipped", None
    clear_nudges(db, t)
    db.commit()
    return task_out(t)


@router.post("/{task_id}/reopen")
def reopen(task_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = _own(db, user, task_id)
    t.status, t.completed_at = "pending", None
    db.commit()
    return task_out(t)


@router.get("/stats")
def stats(user: User = Depends(current_user), db: Session = Depends(get_db)):
    tz, td = user_tz(user), today_for(user)
    since = datetime.now(timezone.utc) - timedelta(days=60)
    done = db.scalars(select(Task).where(Task.user_id == user.id, Task.status == "done", Task.completed_at >= since)).unique().all()
    days = [aware(t.completed_at).astimezone(tz).date() for t in done if t.completed_at]
    last7 = [(td - timedelta(days=i)) for i in range(6, -1, -1)]
    today_tasks = list_tasks("today", user, db)
    return {
        "streak": streak(set(days), td),
        "done_today": sum(1 for x in today_tasks if x["status"] == "done"),
        "total_today": len(today_tasks),
        "last7": [{"date": d.isoformat(), "done": days.count(d)} for d in last7],
        "minutes_done_7d": sum((t.est_minutes or 0) for t, d in zip(done, days) if d >= last7[0]),
    }
