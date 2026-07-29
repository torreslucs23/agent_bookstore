import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ai.chat_agent import ChatAgent
from app.core.database import check_database_connection, create_db_and_tables
from app.core.logging_config import setup_logging
from app.core.settings import settings
from app.services.chat_service import ChatService

from .routers.routers import api_router

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    check_database_connection()
    create_db_and_tables()

    chat_agent = ChatAgent(
        api_key=settings.OPENAI_API_KEY,
        model=settings.OPENAI_MODEL,
        redis_url=settings.REDIS_URL,
    )
    app.state.chat_service = ChatService(chat_agent)

    yield


app = FastAPI(
    title="Virtual Library API",
    description="API for registering and searching books in a virtual library.",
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


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
