import os

# Must be set BEFORE app imports. In-memory SQLite, no AI providers, no real keys.
os.environ.update(
    SECRET_KEY="test-secret-key-test-secret-key-1234567890",
    DATABASE_URL="sqlite:///:memory:",
    CRON_TOKEN="cron-test-token",
    LLM_PROVIDERS="",
    LLM_API_KEY="",
    CORS_ORIGINS="http://localhost:5173",
)

import pytest
from fastapi.testclient import TestClient

from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import User
from app.security import hash_password

EMAIL, PW = "me@example.com", "correct-horse-battery"


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        db.add(User(email=EMAIL, password_hash=hash_password(PW)))
        db.commit()
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def auth(client):
    r = client.post("/api/auth/login", json={"email": EMAIL, "password": PW})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(autouse=True)
def _reset_login_throttle():
    from app.routers import auth as auth_router

    auth_router._attempts.clear()
    yield
