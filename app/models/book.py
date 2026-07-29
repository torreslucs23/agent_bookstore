from typing import Optional
from datetime import date

from sqlmodel import SQLModel, Field


class BookBase(SQLModel):
    title: str = Field(index=True)
    author: str = Field(index=True)
    publication_date: date
    summary: str


class BookCreate(BookBase):
    pass


class BookUpdate(SQLModel):
    title: Optional[str] = None
    author: Optional[str] = None
    publication_date: Optional[date] = None
    summary: Optional[str] = None


class BookRead(BookBase):
    id: int


class Book(BookBase, table=True):
    __tablename__ = "books"

    id: Optional[int] = Field(default=None, primary_key=True)
