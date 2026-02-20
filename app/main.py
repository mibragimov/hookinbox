from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .db import init_db
from .health import router as health_router
from .routes import router
from .views import STATIC_DIR

APP_NAME = "HookInbox"

app = FastAPI(title=APP_NAME)


@app.on_event("startup")
async def _startup() -> None:
    await init_db()


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(health_router)
app.include_router(router)
