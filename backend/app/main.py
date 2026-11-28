import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from .api import briefs, companies, intel, interview
from .config import get_settings
from .db import SessionLocal, init_db
from .errors import register_handlers
from .scheduler import manager

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()  # no-op when `alembic upgrade head` already ran
    manager.start()
    yield
    manager.shutdown()


app = FastAPI(title="SIGNAL STACK API", version="1.0.0", description="Intelligence that drives decisions.", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in get_settings().cors_origins.split(",")], allow_methods=["*"], allow_headers=["*"])
register_handlers(app)
for r in (companies.router, interview.router, intel.router, briefs.router):
    app.include_router(r, prefix="/api")


@app.get("/api/health")
def health():
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "scheduler": manager.scheduler.running}
    finally:
        db.close()
