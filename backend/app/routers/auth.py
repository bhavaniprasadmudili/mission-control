import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import current_user, get_db, prefs_of
from ..models import User
from ..schemas import LoginIn, PrefsIn
from ..security import create_token, hash_password, verify_password

router = APIRouter(prefix="/api", tags=["auth"])
_attempts: dict[str, deque] = defaultdict(deque)
_DUMMY = hash_password("dummy-password-for-timing")


def _throttle(key: str, limit: int = 8, window: int = 300) -> None:
    q = _attempts[key]
    now = time.time()
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(429, "Too many attempts. Wait a few minutes.")
    q.append(now)


# NOTE: there is intentionally NO signup endpoint. Create your user with: python -m app.cli create-user
@router.post("/auth/login")
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    _throttle(request.client.host if request.client else "unknown")
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    ok = verify_password(body.password, user.password_hash if user else _DUMMY)
    if not user or not ok:
        raise HTTPException(401, "Invalid credentials")
    return {"access_token": create_token(user.id), "token_type": "bearer"}


@router.get("/auth/me")
def me(user: User = Depends(current_user)):
    return {"email": user.email, "prefs": prefs_of(user)}


@router.put("/prefs")
def set_prefs(body: PrefsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    from zoneinfo import ZoneInfo

    try:
        ZoneInfo(body.timezone)
    except Exception:
        raise HTTPException(422, "Unknown timezone")
    for a, b in body.busy:
        if len(a) != 5 or len(b) != 5 or a >= b:
            raise HTTPException(422, "Busy blocks must be HH:MM start < end")
    user.prefs = body.model_dump()
    db.add(user)
    db.commit()
    return prefs_of(user)
