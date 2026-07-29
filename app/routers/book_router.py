from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from app.core.database import get_session
from app.models.book import BookCreate, BookRead, BookUpdate
from app.schemas.pagination import Page
from app.services.book_service import BookService

book_router = APIRouter()
book_service = BookService()


@book_router.get('', response_model=Page[BookRead])
def list_books(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_session),
):
    return book_service.get_all(session, skip, limit)


@book_router.get('/search/title', response_model=Page[BookRead])
def search_books_by_title(
    title: str = Query(min_length=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_session),
):
    return book_service.search_by_title(session, title, skip, limit)


@book_router.get('/search/author', response_model=Page[BookRead])
def search_books_by_author(
    author: str = Query(min_length=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_session),
):
    return book_service.search_by_author(session, author, skip, limit)


@book_router.get('/{book_id}', response_model=BookRead)
def get_book(
    book_id: int,
    session: Session = Depends(get_session),
):
    return book_service.get_by_id(session, book_id)


@book_router.post('', response_model=BookRead, status_code=status.HTTP_201_CREATED)
def create_book(
    data: BookCreate,
    session: Session = Depends(get_session),
):
    return book_service.create(session, data)


@book_router.patch('/{book_id}', response_model=BookRead)
def update_book(
    book_id: int,
    data: BookUpdate,
    session: Session = Depends(get_session),
):
    return book_service.update(session, book_id, data)


@book_router.delete('/{book_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_book(
    book_id: int,
    session: Session = Depends(get_session),
):
    book_service.delete(session, book_id)
