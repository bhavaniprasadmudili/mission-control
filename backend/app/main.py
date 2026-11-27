from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .db import Base, engine
from .routers import ai, auth, goals, imports, push, tasks


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)  # fine for solo use; switch to Alembic if the schema starts changing a lot
    yield


settings = get_settings()
app = FastAPI(title="Mission Control", lifespan=lifespan, docs_url="/api/docs", openapi_url="/api/openapi.json")

app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_list, allow_methods=["*"], allow_headers=["*"], allow_credentials=False
)


@app.middleware("http")
async def guard(request: Request, call_next):
    cl = request.headers.get("content-length")
    if cl and cl.isdigit() and int(cl) > (settings.max_upload_mb + 1) * 1024 * 1024:
        return JSONResponse({"detail": "Payload too large"}, status_code=413)
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    return resp


@app.get("/api/health")
def health():
    return {"status": "online"}


for r in (auth.router, goals.router, tasks.router, ai.router, imports.router, push.router):
    app.include_router(r)
