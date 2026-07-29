from fastapi import APIRouter, Depends, Request

from app.schemas.chat import ChatHistoryResponse, ChatRequest, ChatResponse
from app.services.chat_service import ChatService

chat_router = APIRouter()


def get_chat_service(request: Request) -> ChatService:
    return request.app.state.chat_service


@chat_router.post('', response_model=ChatResponse)
def send_message(
    payload: ChatRequest,
    service: ChatService = Depends(get_chat_service),
):
    return service.send_message(payload.thread_id, payload.message)


@chat_router.get('/{thread_id}', response_model=ChatHistoryResponse)
def get_history(
    thread_id: str,
    service: ChatService = Depends(get_chat_service),
):
    return service.get_history(thread_id)
