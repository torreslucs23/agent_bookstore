from pydantic import BaseModel


class DocumentSearchResult(BaseModel):
    source: str
    title: str
    content: str
    score: float | None = None
    book_id: int | None = None
    chunk_index: int | None = None
    chunk_count: int | None = None


class DocumentSearchResponse(BaseModel):
    query: str
    results: list[DocumentSearchResult]


class DocumentListResponse(BaseModel):
    total: int
    documents: list[DocumentSearchResult]


class DocumentUploadResponse(BaseModel):
    book_id: int
    chunks_indexed: int


class DocumentDeleteResponse(BaseModel):
    book_id: int
    chunks_deleted: int


class DocumentClearResponse(BaseModel):
    chunks_deleted: int
