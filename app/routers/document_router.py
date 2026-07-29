from fastapi import APIRouter, Depends, Query, Request

from app.schemas.document import DocumentClearResponse, DocumentListResponse, DocumentSearchResponse
from app.services.document_service import DocumentService

document_router = APIRouter()


def get_document_service(request: Request) -> DocumentService:
    return request.app.state.document_service


@document_router.get('/search', response_model=DocumentSearchResponse)
def search_documents(
    query: str = Query(min_length=1),
    k: int = Query(default=6, ge=1, le=20),
    service: DocumentService = Depends(get_document_service),
):
    return service.search(query, k)


@document_router.get('', response_model=DocumentListResponse)
def list_documents(
    book_id: int | None = Query(default=None),
    service: DocumentService = Depends(get_document_service),
):
    """List every chunk currently indexed in the vector store, optionally filtered by book_id."""
    return service.list_all(book_id=book_id)


@document_router.delete('', response_model=DocumentClearResponse)
def clear_documents(
    service: DocumentService = Depends(get_document_service),
):
    """Wipe the entire vector store, including the sample articles.

    The index stays empty afterward — nothing is auto-reloaded — until new
    content is added via `POST /books/{book_id}/content`. Restarting the
    app brings the sample articles back.
    """
    return service.clear()
