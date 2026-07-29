from fastapi.testclient import TestClient


def _payload(**overrides):
    data = {
        "title": "Dom Casmurro",
        "author": "Machado de Assis",
        "publication_date": "1899-01-01",
        "summary": "A história de Bentinho e sua desconfiança sobre Capitu.",
    }
    data.update(overrides)
    return data


def test_create_book(client: TestClient):
    response = client.post("/books", json=_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["id"] is not None
    assert body["title"] == "Dom Casmurro"
    assert body["author"] == "Machado de Assis"
    assert body["publication_date"] == "1899-01-01"
    assert body["summary"].startswith("A história")


def test_create_book_missing_required_field(client: TestClient):
    payload = _payload()
    del payload["author"]

    response = client.post("/books", json=payload)

    assert response.status_code == 422


def test_get_book_by_id(client: TestClient):
    created = client.post("/books", json=_payload()).json()

    response = client.get(f"/books/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_book_not_found(client: TestClient):
    response = client.get("/books/999")

    assert response.status_code == 404


def test_list_books_paginated(client: TestClient):
    for i in range(3):
        client.post("/books", json=_payload(title=f"Livro {i}"))

    response = client.get("/books", params={"skip": 0, "limit": 2})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert body["skip"] == 0
    assert body["limit"] == 2
    assert len(body["items"]) == 2


def test_search_books_by_title(client: TestClient):
    client.post("/books", json=_payload(title="O Cortiço", author="Aluísio Azevedo"))
    client.post("/books", json=_payload(title="Dom Casmurro", author="Machado de Assis"))

    response = client.get("/books/search/title", params={"title": "cortiço"})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["title"] == "O Cortiço"


def test_search_books_by_author(client: TestClient):
    client.post("/books", json=_payload(title="Dom Casmurro", author="Machado de Assis"))
    client.post("/books", json=_payload(title="Memórias Póstumas", author="Machado de Assis"))
    client.post("/books", json=_payload(title="O Cortiço", author="Aluísio Azevedo"))

    response = client.get("/books/search/author", params={"author": "machado"})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    titles = {item["title"] for item in body["items"]}
    assert titles == {"Dom Casmurro", "Memórias Póstumas"}


def test_update_book(client: TestClient):
    created = client.post("/books", json=_payload()).json()

    response = client.patch(f"/books/{created['id']}", json={"summary": "Resumo atualizado."})

    assert response.status_code == 200
    body = response.json()
    assert body["summary"] == "Resumo atualizado."
    assert body["title"] == created["title"]


def test_update_book_not_found(client: TestClient):
    response = client.patch("/books/999", json={"summary": "Não existe."})

    assert response.status_code == 404


def test_delete_book(client: TestClient):
    created = client.post("/books", json=_payload()).json()

    delete_response = client.delete(f"/books/{created['id']}")
    assert delete_response.status_code == 204

    get_response = client.get(f"/books/{created['id']}")
    assert get_response.status_code == 404


def test_delete_book_not_found(client: TestClient):
    response = client.delete("/books/999")

    assert response.status_code == 404
