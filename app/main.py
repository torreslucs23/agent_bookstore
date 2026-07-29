import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.database import check_database_connection
from app.core.logging_config import setup_logging
from app.core.scheduler import start_scheduler, shutdown_scheduler
from app.core.settings import settings
from app.services.report_events import report_event_manager

from .routers.routers import api_router

UPLOADS_DIR = Path("uploads")
UPLOADS_DIR.mkdir(exist_ok=True)

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        check_database_connection()
    except Exception:
        pass
    report_event_manager.bind_loop(asyncio.get_running_loop())

    start_scheduler()

    yield

    shutdown_scheduler()


app = FastAPI(
    title="CAIS System",
    description=(
        "System for CAIS to manage users, peoples, documents and reports"
    ),
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.FRONTEND_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

app.mount("/files", StaticFiles(directory=str(UPLOADS_DIR)), name="files")


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
