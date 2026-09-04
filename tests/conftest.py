"""Shared fixtures and offline fakes for the test suite.

Everything here is designed so tests never touch a real database file, a real
LLM, a real embedding model, or Redis. The DB is in-memory SQLite; the AI
boundaries are replaced with the fakes below and injected through FastAPI's
``dependency_overrides``.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import BaseMessage
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, create_engine

from app.core.database import get_session
from app.main import app
from app.models.book import Book
from app.routers.chat_router import get_chat_service
from app.routers.document_router import get_document_service
from app.schemas.document import (
    DocumentClearResponse,
    DocumentListResponse,
    DocumentSearchResponse,
    DocumentSearchResult,
    DocumentUploadResponse,
)
from app.services.chat_service import ChatService


# --------------------------------------------------------------------------- #
# Offline fakes for the AI boundaries
# --------------------------------------------------------------------------- #
class FakeChatAgent:
    """Stand-in for ``ChatAgent`` that records calls and never calls an LLM."""

    def __init__(self) -> None:
        self.asked: list[tuple[str, str]] = []
        self.history: dict[str, list[BaseMessage]] = {}

    def ask(self, thread_id: str, message: str) -> str:
        self.asked.append((thread_id, message))
        return f"echo: {message}"

    def get_history(self, thread_id: str) -> list[BaseMessage]:
        return self.history.get(thread_id, [])


class FakeDocumentService:
    """Stand-in for ``DocumentService`` with canned responses for router tests."""

    def __init__(self) -> None:
        self.searched: list[tuple[str, int]] = []
        self.indexed: list[tuple[int, str]] = []
        self.results: list[DocumentSearchResult] = [
            DocumentSearchResult(source="book", title="Example", content="chunk", score=0.1, book_id=1),
        ]

    def search(self, query: str, k: int) -> DocumentSearchResponse:
        self.searched.append((query, k))
        return DocumentSearchResponse(query=query, results=self.results)

    def index_book_content(self, book, content: str) -> DocumentUploadResponse:
        self.indexed.append((book.id, content))
        return DocumentUploadResponse(book_id=book.id, chunks_indexed=7)

    def list_all(self, book_id: int | None = None) -> DocumentListResponse:
        return DocumentListResponse(total=len(self.results), documents=self.results)

    def clear(self) -> DocumentClearResponse:
        return DocumentClearResponse(chunks_deleted=3)


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Book.__table__.create(engine)
    with Session(engine) as session:
        yield session
    Book.__table__.drop(engine)


@pytest.fixture(name="client")
def client_fixture(session: Session):
    """API client wired to the in-memory DB. Use for anything hitting `/books`."""
    app.dependency_overrides[get_session] = lambda: session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="fake_chat_agent")
def fake_chat_agent_fixture() -> FakeChatAgent:
    return FakeChatAgent()


@pytest.fixture(name="chat_client")
def chat_client_fixture(fake_chat_agent: FakeChatAgent):
    """API client whose chat service is the real `ChatService` over a fake agent."""
    app.dependency_overrides[get_chat_service] = lambda: ChatService(fake_chat_agent)
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="fake_document_service")
def fake_document_service_fixture() -> FakeDocumentService:
    return FakeDocumentService()


@pytest.fixture(name="document_client")
def document_client_fixture(session: Session, fake_document_service: FakeDocumentService):
    """API client whose document service is the canned fake (also covers `/books/{id}/content`)."""
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_document_service] = lambda: fake_document_service
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
