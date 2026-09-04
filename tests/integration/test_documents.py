"""Integration tests for the `/documents` routes, with the vector store faked."""

from fastapi.testclient import TestClient

from tests.conftest import FakeDocumentService


def test_search_documents_passes_query_and_default_k(
    document_client: TestClient, fake_document_service: FakeDocumentService
):
    response = document_client.get("/documents/search", params={"query": "decorators"})

    assert response.status_code == 200
    body = response.json()
    assert body["query"] == "decorators"
    assert len(body["results"]) == 1
    assert fake_document_service.searched == [("decorators", 6)]


def test_search_documents_requires_a_query(document_client: TestClient):
    response = document_client.get("/documents/search")

    assert response.status_code == 422


def test_search_documents_rejects_k_out_of_bounds(document_client: TestClient):
    response = document_client.get("/documents/search", params={"query": "x", "k": 99})

    assert response.status_code == 422


def test_list_documents(document_client: TestClient):
    response = document_client.get("/documents")

    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_clear_documents(document_client: TestClient):
    response = document_client.delete("/documents")

    assert response.status_code == 200
    assert response.json() == {"chunks_deleted": 3}
