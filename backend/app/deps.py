from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import get_settings
from .db import SessionLocal
from .models import DEFAULT_PREFS, User
from .security import decode_token

bearer = HTTPBearer(auto_error=False)


def get_db():
    with SessionLocal() as db:
        yield db


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    uid = decode_token(creds.credentials) if creds else None
    user = db.get(User, uid) if uid else None
    if not user:
        raise HTTPException(401, "Not authenticated")
    return user


def prefs_of(user: User) -> dict:
    return {**DEFAULT_PREFS, "timezone": get_settings().default_timezone, **(user.prefs or {})}


def user_tz(user: User) -> ZoneInfo:
    try:
        return ZoneInfo(prefs_of(user)["timezone"])
    except Exception:
        return ZoneInfo("UTC")


def today_for(user: User) -> date:
    return datetime.now(user_tz(user)).date()


def aware(dt: datetime) -> datetime:
    """SQLite returns naive datetimes; everything we store is UTC."""
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
