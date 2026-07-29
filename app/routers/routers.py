from fastapi import APIRouter

from .book_router import book_router

api_router = APIRouter()

api_router.include_router(book_router, prefix='/books', tags=['books'])
