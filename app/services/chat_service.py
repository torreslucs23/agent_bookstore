import uuid

from app.ai.chat_agent import ChatAgent
from app.schemas.chat import ChatHistoryResponse, ChatMessage, ChatResponse


class ChatService:
    def __init__(self, agent: ChatAgent) -> None:
        self._agent = agent

    def send_message(self, thread_id: str | None, message: str) -> ChatResponse:
        thread_id = thread_id or str(uuid.uuid4())
        answer = self._agent.ask(thread_id, message)
        return ChatResponse(thread_id=thread_id, answer=answer)

    def get_history(self, thread_id: str) -> ChatHistoryResponse:
        messages = self._agent.get_history(thread_id)
        return ChatHistoryResponse(
            thread_id=thread_id,
            messages=[ChatMessage(role=m.type, content=m.content) for m in messages],
        )
