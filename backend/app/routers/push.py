import hmac
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..deps import current_user, get_db
from ..models import Nudge, PushSub, Task, User
from ..schemas import SubIn
from ..services import push as pushsvc

router = APIRouter(prefix="/api", tags=["push"])


@router.get("/push/key")
def public_key():
    return {"key": get_settings().vapid_public_key}


@router.post("/push/subscribe", status_code=201)
def subscribe(body: SubIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    sub = db.scalar(select(PushSub).where(PushSub.endpoint == body.endpoint))
    if sub:
        sub.user_id, sub.p256dh, sub.auth, sub.device = user.id, body.keys.p256dh, body.keys.auth, body.device
    else:
        db.add(PushSub(user_id=user.id, endpoint=body.endpoint, p256dh=body.keys.p256dh, auth=body.keys.auth, device=body.device))
    db.commit()
    return {"ok": True}


def _deliver(db: Session, user_id: int, payload: dict) -> int:
    sent = 0
    for sub in db.scalars(select(PushSub).where(PushSub.user_id == user_id)).all():
        res = pushsvc.send_push(sub, payload)
        if res == "ok":
            sent += 1
        elif res == "gone":
            db.delete(sub)
    db.commit()
    return sent


@router.post("/push/test")
def test_push(user: User = Depends(current_user), db: Session = Depends(get_db)):
    n = _deliver(db, user.id, {"title": "▸ TEST TRANSMISSION", "body": "Channel secure. Notifications are live.", "url": "/"})
    return {"delivered": n}


@router.post("/cron/tick")
def tick(x_cron_token: str = Header(default=""), db: Session = Depends(get_db)):
    """Ping every ~5 min from a free cron service. Sends due nudges for still-pending tasks."""
    token = get_settings().cron_token
    if not token or not hmac.compare_digest(x_cron_token, token):
        raise HTTPException(401, "Bad token")
    now = datetime.now(timezone.utc)
    due = db.execute(
        select(Nudge, Task).join(Task, Task.id == Nudge.task_id).where(Nudge.sent.is_(False), Nudge.fire_at <= now).limit(50)
    ).all()
    sent = 0
    for nudge, task in due:
        nudge.sent = True  # mark first: never double-fire
        if task.status != "pending":
            continue
        mins = f" · {task.est_minutes} MIN" if task.est_minutes else ""
        sent += _deliver(db, task.user_id, {"title": "▸ NEW MISSION", "body": f"{task.title}{mins}", "url": "/", "tag": f"task-{task.id}"})
    db.commit()
    return {"checked": len(due), "delivered": sent}
