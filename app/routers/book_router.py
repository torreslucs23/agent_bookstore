from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlmodel import Session

from app.ai.pdf_loader import extract_pdf_text
from app.core.database import get_session
from app.models.book import BookCreate, BookRead, BookUpdate
from app.routers.document_router import get_document_service
from app.schemas.document import DocumentDeleteResponse, DocumentUploadResponse
from app.schemas.pagination import Page
from app.services.book_service import BookService
from app.services.document_service import DocumentService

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


@book_router.post('/{book_id}/content', response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_book_content(
    book_id: int,
    file: UploadFile = File(..., description="PDF file with the book's full content."),
    session: Session = Depends(get_session),
    document_service: DocumentService = Depends(get_document_service),
):
    """Upload the full text of a book (e.g. an article or excerpt) as a PDF, for semantic search.

    The PDF's text is extracted, split into chunks and indexed in the FAISS
    vector store, each chunk tagged with this book's id so search results
    can be traced back to it.
    """
    if file.content_type != "application/pdf" and not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only PDF files are supported.")

    book = book_service.get_by_id(session, book_id)

    raw = await file.read()
    try:
        text = extract_pdf_text(raw)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No extractable text found in the PDF (it may be a scanned image without OCR).",
        )

    return document_service.index_book_content(book, text)


@book_router.delete('/{book_id}/content', response_model=DocumentDeleteResponse)
def delete_book_content(
    book_id: int,
    session: Session = Depends(get_session),
    document_service: DocumentService = Depends(get_document_service),
):
    """Remove every indexed chunk for this book from the vector store (the book itself is kept)."""
    book_service.get_by_id(session, book_id)  # 404s if the book doesn't exist
    return document_service.delete_book_content(book_id)
