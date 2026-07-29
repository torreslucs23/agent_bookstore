import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from app.ai.chat_agent import ChatAgent
from app.ai.query_translation import QueryTranslator
from app.ai.tools import build_search_tool
from app.ai.vector_store import VectorStoreIndex
from app.core.database import check_database_connection, create_db_and_tables, engine
from app.core.logging_config import setup_logging
from app.core.settings import settings
from app.services.chat_service import ChatService
from app.services.document_service import DocumentService

from .routers.routers import api_router

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    check_database_connection()
    create_db_and_tables()

    vector_store_index = VectorStoreIndex(session_factory=lambda: Session(engine))
    translator = QueryTranslator(api_key=settings.OPENAI_API_KEY, model=settings.OPENAI_MODEL)
    document_service = DocumentService(vector_store_index, translator=translator)
    app.state.document_service = document_service

    chat_agent = ChatAgent(
        api_key=settings.OPENAI_API_KEY,
        model=settings.OPENAI_MODEL,
        redis_url=settings.REDIS_URL,
        tools=[build_search_tool(document_service)],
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
