from fastapi import APIRouter

from .auth_router import auth_router
from .book_router import book_router



api_router = APIRouter()

api_router.include_router(auth_router, prefix='/auth', tags=['auth'])
api_router.include_router(book_router, prefix='/books', tags=['books'])

