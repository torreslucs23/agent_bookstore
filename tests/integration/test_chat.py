"""Integration tests for the `/chat` routes, with the LLM replaced by a fake."""

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, HumanMessage

from tests.conftest import FakeChatAgent


def test_send_message_starts_a_new_thread(chat_client: TestClient, fake_chat_agent: FakeChatAgent):
    response = chat_client.post("/chat", json={"message": "Como criar uma lista?"})

    assert response.status_code == 200
    body = response.json()
    assert body["thread_id"]
    assert body["answer"] == "echo: Como criar uma lista?"
    assert fake_chat_agent.asked == [(body["thread_id"], "Como criar uma lista?")]


def test_send_message_continues_an_existing_thread(chat_client: TestClient, fake_chat_agent: FakeChatAgent):
    response = chat_client.post("/chat", json={"message": "E uma tupla?", "thread_id": "thread-42"})

    assert response.status_code == 200
    assert response.json()["thread_id"] == "thread-42"
    assert fake_chat_agent.asked[-1] == ("thread-42", "E uma tupla?")


def test_send_message_rejects_empty_message(chat_client: TestClient):
    response = chat_client.post("/chat", json={"message": ""})

    assert response.status_code == 422


def test_get_history_is_empty_for_an_unknown_thread(chat_client: TestClient):
    response = chat_client.get("/chat/does-not-exist")

    assert response.status_code == 200
    assert response.json() == {"thread_id": "does-not-exist", "messages": []}


def test_get_history_returns_stored_messages(chat_client: TestClient, fake_chat_agent: FakeChatAgent):
    fake_chat_agent.history["t1"] = [HumanMessage(content="oi"), AIMessage(content="olá")]

    response = chat_client.get("/chat/t1")

    assert response.status_code == 200
    assert response.json()["messages"] == [
        {"role": "human", "content": "oi"},
        {"role": "ai", "content": "olá"},
    ]
