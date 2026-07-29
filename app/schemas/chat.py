from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    thread_id: str | None = Field(
        default=None,
        description="Conversation thread id. Omit to start a new conversation.",
    )


class ChatResponse(BaseModel):
    thread_id: str
    answer: str


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatHistoryResponse(BaseModel):
    thread_id: str
    messages: list[ChatMessage]
