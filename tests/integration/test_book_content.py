"""Integration tests for `POST /books/{book_id}/content` (PDF upload).

The PDF parser and the vector store are both faked: `extract_pdf_text` is
monkeypatched per test, and the document service is the canned
`fake_document_service`.
"""

import pytest
from fastapi.testclient import TestClient

from app.routers import book_router
from tests.conftest import FakeDocumentService


def _create_book(client: TestClient) -> int:
    payload = {
        "title": "Fluent Python",
        "author": "Luciano Ramalho",
        "publication_date": "2015-08-01",
        "summary": "A deep dive into idiomatic Python.",
    }
    return client.post("/books", json=payload).json()["id"]


def test_upload_rejects_a_non_pdf_file(document_client: TestClient):
    response = document_client.post(
        "/books/1/content",
        files={"file": ("notes.txt", b"just text", "text/plain")},
    )

    assert response.status_code == 400


def test_upload_requires_the_book_to_exist(document_client: TestClient):
    response = document_client.post(
        "/books/999/content",
        files={"file": ("book.pdf", b"%PDF-1.4 fake", "application/pdf")},
    )

    assert response.status_code == 404


def test_upload_rejects_a_pdf_with_no_extractable_text(document_client: TestClient, monkeypatch: pytest.MonkeyPatch):
    book_id = _create_book(document_client)
    monkeypatch.setattr(book_router, "extract_pdf_text", lambda _raw: "   ")

    response = document_client.post(
        f"/books/{book_id}/content",
        files={"file": ("book.pdf", b"%PDF-1.4 fake", "application/pdf")},
    )

    assert response.status_code == 400


def test_upload_indexes_the_extracted_text(
    document_client: TestClient,
    fake_document_service: FakeDocumentService,
    monkeypatch: pytest.MonkeyPatch,
):
    book_id = _create_book(document_client)
    monkeypatch.setattr(book_router, "extract_pdf_text", lambda _raw: "chapter one text")

    response = document_client.post(
        f"/books/{book_id}/content",
        files={"file": ("book.pdf", b"%PDF-1.4 fake", "application/pdf")},
    )

    assert response.status_code == 201
    assert response.json() == {"book_id": book_id, "chunks_indexed": 7}
    assert fake_document_service.indexed == [(book_id, "chapter one text")]
