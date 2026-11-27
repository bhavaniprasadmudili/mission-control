from datetime import date

from app.db import SessionLocal
from app.models import Nudge, PushSub
from app.routers import push as push_router

ICS = "BEGIN:VCALENDAR\nBEGIN:VEVENT\nSUMMARY:DBMS lab record\nDTSTART;VALUE=DATE:20261201\nEND:VEVENT\nEND:VCALENDAR\n"


# ---------- auth ----------
def test_health(client):
    assert client.get("/api/health").json() == {"status": "online"}


def test_login_ok_and_bad(client):
    assert client.post("/api/auth/login", json={"email": "me@example.com", "password": "wrong"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "x"}).status_code == 401


def test_no_signup_route(client):
    for path in ("/api/auth/signup", "/api/auth/register", "/api/signup"):
        assert client.post(path, json={"email": "a@b.c", "password": "x" * 12}).status_code in (404, 405)


def test_requires_auth(client):
    assert client.get("/api/tasks").status_code == 401
    assert client.get("/api/tasks", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_login_throttle(client):
    codes = [client.post("/api/auth/login", json={"email": "me@example.com", "password": "bad"}).status_code for _ in range(10)]
    assert 429 in codes


# ---------- tasks ----------
def test_manual_task_lifecycle(client, auth):
    r = client.post("/api/tasks", json={"title": "Write DBMS record", "source": "college", "due_date": date.today().isoformat(), "est_minutes": 45}, headers=auth)
    assert r.status_code == 201
    tid = r.json()["id"]
    assert client.get("/api/tasks?scope=today", headers=auth).json()[0]["title"] == "Write DBMS record"

    done = client.post(f"/api/tasks/{tid}/complete", headers=auth).json()
    assert done["status"] == "done" and done["completed_at"]
    with SessionLocal() as db:
        assert db.query(Nudge).filter(Nudge.task_id == tid, Nudge.sent.is_(False)).count() == 0  # nudges cancelled

    assert client.get("/api/tasks?scope=history", headers=auth).json()[0]["id"] == tid
    assert client.post(f"/api/tasks/{tid}/reopen", headers=auth).json()["status"] == "pending"
    assert client.patch(f"/api/tasks/{tid}", json={"title": "Renamed"}, headers=auth).json()["title"] == "Renamed"
    assert client.delete(f"/api/tasks/{tid}", headers=auth).status_code == 204
    assert client.post(f"/api/tasks/{tid}/complete", headers=auth).status_code == 404


def test_validation(client, auth):
    assert client.post("/api/tasks", json={"title": ""}, headers=auth).status_code == 422
    assert client.post("/api/tasks", json={"title": "x", "priority": 9}, headers=auth).status_code == 422
    assert client.post("/api/tasks", json={"title": "x", "goal_id": 999}, headers=auth).status_code == 422


def test_stats_streak(client, auth):
    t = client.post("/api/tasks", json={"title": "a", "due_date": date.today().isoformat()}, headers=auth).json()
    client.post(f"/api/tasks/{t['id']}/complete", headers=auth)
    s = client.get("/api/tasks/stats", headers=auth).json()
    assert s["streak"] == 1 and s["done_today"] == 1 and len(s["last7"]) == 7


# ---------- goals + AI ----------
def test_plan_falls_back_to_template_without_ai(client, auth):
    client.post("/api/goals", json={"name": "GATE", "why": "rank"}, headers=auth)
    client.post("/api/goals", json={"name": "Coding"}, headers=auth)
    r = client.post("/api/ai/plan", headers=auth).json()
    assert r["provider"] == "template" and len(r["tasks"]) == 2
    again = client.post("/api/ai/plan", headers=auth).json()
    assert again["provider"] == "existing"  # idempotent per day
    assert client.post("/api/ai/plan?force=true", headers=auth).json()["provider"] == "template"


# ---------- imports ----------
def test_import_ics_and_dedupe(client, auth):
    files = {"file": ("cal.ics", ICS, "text/calendar")}
    r = client.post("/api/imports/ics", files=files, headers=auth).json()
    assert r["found"] == 1 and r["created"][0]["source"] == "college" and r["created"][0]["due_date"] == "2026-12-01"
    r2 = client.post("/api/imports/ics", files={"file": ("cal.ics", ICS, "text/calendar")}, headers=auth).json()
    assert r2["created"] == []


def test_paste_heuristic(client, auth):
    r = client.post("/api/imports/paste", json={"text": "- Submit OS assignment 2026-12-03\n- Bring ID card"}, headers=auth).json()
    assert r["provider"] == "heuristic" and len(r["created"]) == 2


def test_ics_url_blocks_private(client, auth):
    for u in ("http://127.0.0.1/x.ics", "http://localhost/x.ics", "file:///etc/passwd", "http://169.254.169.254/"):
        assert client.post("/api/imports/ics-url", json={"url": u}, headers=auth).status_code == 422


def test_upload_limit(client, auth, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "max_upload_mb", 0)
    r = client.post("/api/imports/ics", files={"file": ("big.ics", "x" * 100, "text/calendar")}, headers=auth)
    assert r.status_code == 413


# ---------- push / cron ----------
def test_prefs_validation(client, auth):
    ok = {"timezone": "Asia/Kolkata", "busy": [["10:00", "11:00"]], "max_minutes_per_day": 200}
    assert client.put("/api/prefs", json=ok, headers=auth).status_code == 200
    assert client.put("/api/prefs", json={**ok, "timezone": "Mars/Base"}, headers=auth).status_code == 422
    assert client.put("/api/prefs", json={**ok, "busy": [["11:00", "10:00"]]}, headers=auth).status_code == 422


def test_cron_requires_token(client):
    assert client.post("/api/cron/tick").status_code == 401
    assert client.post("/api/cron/tick", headers={"X-Cron-Token": "wrong"}).status_code == 401


def test_cron_sends_due_nudges_once(client, auth, monkeypatch):
    sent = []
    monkeypatch.setattr(push_router.pushsvc, "send_push", lambda sub, payload: sent.append(payload) or "ok")
    client.post("/api/push/subscribe", json={"endpoint": "https://push.example/1", "keys": {"p256dh": "k", "auth": "a"}}, headers=auth)
    t = client.post("/api/tasks", json={"title": "Deep work block"}, headers=auth).json()
    from datetime import datetime, timedelta, timezone

    with SessionLocal() as db:  # force every nudge for this task to be due now
        for n in db.query(Nudge).filter(Nudge.task_id == t["id"]):
            n.fire_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        if db.query(Nudge).filter(Nudge.task_id == t["id"]).count() == 0:
            db.add(Nudge(task_id=t["id"], fire_at=datetime.now(timezone.utc) - timedelta(minutes=1)))
        db.commit()
    h = {"X-Cron-Token": "cron-test-token"}
    first = client.post("/api/cron/tick", headers=h).json()
    assert first["delivered"] >= 1 and sent[0]["title"] == "▸ NEW MISSION"
    assert client.post("/api/cron/tick", headers=h).json()["delivered"] == 0  # no double-fire


def test_expired_subscription_removed(client, auth, monkeypatch):
    monkeypatch.setattr(push_router.pushsvc, "send_push", lambda sub, payload: "gone")
    client.post("/api/push/subscribe", json={"endpoint": "https://push.example/2", "keys": {"p256dh": "k", "auth": "a"}}, headers=auth)
    assert client.post("/api/push/test", headers=auth).json()["delivered"] == 0
    with SessionLocal() as db:
        assert db.query(PushSub).count() == 0
