from sqlalchemy import func
from sqlmodel import Session, select

from app.models.book import Book, BookCreate, BookUpdate


class BookRepository:
    def get_all(self, session: Session, skip: int, limit: int) -> tuple[list[Book], int]:
        total = session.exec(select(func.count(Book.id))).one()
        items = list(session.exec(select(Book).offset(skip).limit(limit)).all())
        return items, total

    def get_by_id(self, session: Session, book_id: int) -> Book | None:
        return session.get(Book, book_id)

    def search_by_title(self, session: Session, title: str, skip: int, limit: int) -> tuple[list[Book], int]:
        base = select(Book).where(Book.title.ilike(f"%{title}%"))
        total = session.exec(select(func.count()).select_from(base.subquery())).one()
        items = list(session.exec(base.offset(skip).limit(limit)).all())
        return items, total

    def search_by_author(self, session: Session, author: str, skip: int, limit: int) -> tuple[list[Book], int]:
        base = select(Book).where(Book.author.ilike(f"%{author}%"))
        total = session.exec(select(func.count()).select_from(base.subquery())).one()
        items = list(session.exec(base.offset(skip).limit(limit)).all())
        return items, total

    def create(self, session: Session, data: BookCreate) -> Book:
        book = Book.model_validate(data)
        session.add(book)
        session.commit()
        session.refresh(book)
        return book

    def update(self, session: Session, book: Book, data: BookUpdate) -> Book:
        book.sqlmodel_update(data.model_dump(exclude_unset=True))
        session.add(book)
        session.commit()
        session.refresh(book)
        return book

    def delete(self, session: Session, book: Book) -> None:
        session.delete(book)
        session.commit()
