from fastapi import HTTPException, status
from sqlmodel import Session

from app.models.book import Book, BookCreate, BookRead, BookUpdate
from app.repositories.book_repository import BookRepository
from app.schemas.pagination import Page


class BookService:
    def __init__(self):
        self.repo = BookRepository()

    def get_all(self, session: Session, skip: int, limit: int) -> Page[BookRead]:
        items, total = self.repo.get_all(session, skip, limit)
        return Page(items=items, total=total, skip=skip, limit=limit)

    def get_by_id(self, session: Session, book_id: int) -> Book:
        book = self.repo.get_by_id(session, book_id)
        if not book:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Book not found."
            )
        return book

    def search_by_title(self, session: Session, title: str, skip: int, limit: int) -> Page[BookRead]:
        items, total = self.repo.search_by_title(session, title, skip, limit)
        return Page(items=items, total=total, skip=skip, limit=limit)

    def search_by_author(self, session: Session, author: str, skip: int, limit: int) -> Page[BookRead]:
        items, total = self.repo.search_by_author(session, author, skip, limit)
        return Page(items=items, total=total, skip=skip, limit=limit)

    def create(self, session: Session, data: BookCreate) -> Book:
        return self.repo.create(session, data)

    def update(self, session: Session, book_id: int, data: BookUpdate) -> Book:
        book = self.get_by_id(session, book_id)
        return self.repo.update(session, book, data)

    def delete(self, session: Session, book_id: int) -> None:
        book = self.get_by_id(session, book_id)
        self.repo.delete(session, book)
