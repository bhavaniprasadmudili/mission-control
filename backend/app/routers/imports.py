import ipaddress
import socket
import urllib.request
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..deps import current_user, get_db
from ..models import AiRun, Task, User
from ..schemas import PasteIn, UrlIn
from ..services import ics, planner
from ..services.llm import LLMError, build_router
from ..services.schedule import schedule_nudges, task_out
from .ai import budget_left
from ..deps import today_for

router = APIRouter(prefix="/api/imports", tags=["imports"])


def _save(db: Session, user: User, items: list[dict]) -> list[dict]:
    """Insert as source='college', skipping duplicates (same title + due date)."""
    existing = {(t.title.lower(), t.due_date) for t in db.scalars(select(Task).where(Task.user_id == user.id, Task.source == "college")).unique()}
    rows = []
    for it in items:
        key = (it["title"].lower(), it.get("due_date"))
        if key in existing:
            continue
        existing.add(key)
        rows.append(Task(user_id=user.id, title=it["title"], notes=it.get("notes"), source="college",
                         est_minutes=it.get("est_minutes"), priority=2, due_date=it.get("due_date")))
    db.add_all(rows)
    db.flush()
    schedule_nudges(db, user, rows)
    db.commit()
    return [task_out(r) for r in rows]


@router.post("/paste")
def paste(body: PasteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Parser agent: free text (WhatsApp/notice) -> tasks. AI if available, else line-by-line heuristics."""
    items, provider = None, "heuristic"
    r = build_router(get_settings())
    if r.providers and budget_left(db, user) > 0:
        try:
            provider, items = r.generate_json(planner.parse_prompt(body.text), planner.validate_parsed, planner.SYSTEM)
            db.add(AiRun(user_id=user.id, run_date=today_for(user), kind="parse", provider=provider))
        except LLMError:
            items = None
    if items is None:
        provider, items = "heuristic", planner.heuristic_parse(body.text)
    return {"provider": provider, "created": _save(db, user, items)}


@router.post("/ics")
def import_ics_file(file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    limit = get_settings().max_upload_mb * 1024 * 1024
    raw = file.file.read(limit + 1)
    if len(raw) > limit:
        raise HTTPException(413, "File too large")
    items = ics.parse_ics(raw.decode("utf-8", errors="ignore"))
    return {"found": len(items), "created": _save(db, user, items)}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _safe_url(url: str) -> str:
    url = url.strip()
    if url.startswith("webcal://"):
        url = "https://" + url[len("webcal://"):]
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise HTTPException(422, "Only http(s)/webcal URLs")
    try:
        for info in socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80)):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                raise HTTPException(422, "URL not allowed")
    except socket.gaierror:
        raise HTTPException(422, "Cannot resolve host")
    return url


@router.post("/ics-url")
def import_ics_url(body: UrlIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    url = _safe_url(body.url)
    limit = get_settings().max_upload_mb * 1024 * 1024
    try:
        opener = urllib.request.build_opener(_NoRedirect)
        with opener.open(urllib.request.Request(url, headers={"User-Agent": "MissionControl/1.0"}), timeout=20) as resp:
            raw = resp.read(limit + 1)
    except Exception:
        raise HTTPException(502, "Could not fetch calendar URL")
    if len(raw) > limit:
        raise HTTPException(413, "Calendar too large")
    items = ics.parse_ics(raw.decode("utf-8", errors="ignore"))
    return {"found": len(items), "created": _save(db, user, items)}
