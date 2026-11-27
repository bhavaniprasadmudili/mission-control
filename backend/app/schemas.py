from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

Window = Literal["morning", "afternoon", "evening", "night", "any"]
Source = Literal["ai", "manual", "college"]


class LoginIn(BaseModel):
    email: str
    password: str


class GoalIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    why: str | None = Field(default=None, max_length=1000)
    weekly_target_minutes: int = Field(default=300, ge=0, le=5000)
    active: bool = True


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    notes: str | None = Field(default=None, max_length=2000)
    goal_id: int | None = None
    source: Source = "manual"
    est_minutes: int | None = Field(default=None, ge=1, le=600)
    priority: int = Field(default=2, ge=1, le=3)
    time_window: Window = "any"
    due_date: date | None = None


class TaskPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    notes: str | None = None
    goal_id: int | None = None
    est_minutes: int | None = Field(default=None, ge=1, le=600)
    priority: int | None = Field(default=None, ge=1, le=3)
    time_window: Window | None = None
    due_date: date | None = None


class PrefsIn(BaseModel):
    timezone: str = "Asia/Kolkata"
    busy: list[list[str]] = []
    max_minutes_per_day: int = Field(default=240, ge=30, le=900)


class PasteIn(BaseModel):
    text: str = Field(min_length=1, max_length=8000)


class UrlIn(BaseModel):
    url: str = Field(max_length=2000)


class SubKeys(BaseModel):
    p256dh: str
    auth: str


class SubIn(BaseModel):
    endpoint: str
    keys: SubKeys
    device: str | None = None
