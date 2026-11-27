"""DB-bound helpers: task serialisation + nudge scheduling."""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import aware, prefs_of, user_tz
from ..models import Nudge, Task, User
from .nudges import free_windows, pick_nudges


def task_out(t: Task) -> dict:
    return {
        "id": t.id, "title": t.title, "notes": t.notes, "source": t.source, "est_minutes": t.est_minutes,
        "priority": t.priority, "time_window": t.time_window, "due_date": t.due_date.isoformat() if t.due_date else None,
        "status": t.status, "completed_at": t.completed_at.isoformat() if t.completed_at else None,
        "goal_id": t.goal_id, "goal_name": t.goal.name if t.goal else None,
    }


def schedule_nudges(db: Session, user: User, tasks: list[Task]) -> int:
    """Pick random free-window minutes for today's pending tasks. Past minutes are never chosen."""
    tz = user_tz(user)
    now = datetime.now(tz)
    today = now.date()
    todo = [t for t in tasks if t.status == "pending" and (t.due_date is None or t.due_date == today)]
    if not todo:
        return 0
    free = free_windows(prefs_of(user)["busy"])
    start_utc = datetime(today.year, today.month, today.day, tzinfo=tz).astimezone(timezone.utc)
    existing = db.scalars(
        select(Nudge).join(Task).where(Task.user_id == user.id, Nudge.sent.is_(False), Nudge.fire_at >= start_utc)
    ).all()
    taken = [aware(n.fire_at).astimezone(tz) for n in existing]
    taken_min = [d.hour * 60 + d.minute for d in taken if d.date() == today]
    chosen = pick_nudges(
        [{"id": t.id, "priority": t.priority, "time_window": t.time_window} for t in todo],
        free, now_min=now.hour * 60 + now.minute, taken=taken_min,
    )
    for task_id, minute in chosen:
        fire = datetime(today.year, today.month, today.day, minute // 60, minute % 60, tzinfo=tz)
        db.add(Nudge(task_id=task_id, fire_at=fire.astimezone(timezone.utc)))
    return len(chosen)


def clear_nudges(db: Session, task: Task) -> None:
    for n in db.scalars(select(Nudge).where(Nudge.task_id == task.id, Nudge.sent.is_(False))).all():
        db.delete(n)
