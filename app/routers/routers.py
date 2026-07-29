from fastapi import APIRouter

from .book_router import book_router
from .chat_router import chat_router
from .document_router import document_router

api_router = APIRouter()

api_router.include_router(book_router, prefix='/books', tags=['books'])
api_router.include_router(chat_router, prefix='/chat', tags=['chat'])
api_router.include_router(document_router, prefix='/documents', tags=['documents'])
