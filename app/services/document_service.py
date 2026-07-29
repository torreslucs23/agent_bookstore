from langchain_core.documents import Document

from app.ai.query_translation import QueryTranslator
from app.ai.vector_store import VectorStoreIndex
from app.models.book import Book
from app.schemas.document import (
    DocumentClearResponse,
    DocumentDeleteResponse,
    DocumentListResponse,
    DocumentSearchResponse,
    DocumentSearchResult,
    DocumentUploadResponse,
)


def _to_result(doc: Document, score: float | None = None) -> DocumentSearchResult:
    return DocumentSearchResult(
        source=doc.metadata.get("source", "unknown"),
        title=doc.metadata.get("title", ""),
        content=doc.page_content,
        score=score,
        book_id=doc.metadata.get("book_id"),
        chunk_index=doc.metadata.get("chunk_index"),
        chunk_count=doc.metadata.get("chunk_count"),
    )


class DocumentService:
    def __init__(self, index: VectorStoreIndex, translator: QueryTranslator | None = None) -> None:
        self._index = index
        self._translator = translator

    def search(self, query: str, k: int) -> DocumentSearchResponse:
        # Keyed by document id so the same chunk found by both the original
        # and the translated query is kept only once, with its best score.
        best: dict[str, tuple[Document, float]] = {}

        def _merge(hits: list[tuple[Document, float]]) -> None:
            for doc, score in hits:
                current = best.get(doc.id)
                if current is None or score < current[1]:
                    best[doc.id] = (doc, score)

        _merge(self._index.search(query, k=k))

        if self._translator is not None:
            translated = self._translator.to_english(query)
            if translated and translated.strip().casefold() != query.strip().casefold():
                _merge(self._index.search(translated, k=k))

        top = sorted(best.values(), key=lambda pair: pair[1])[:k]
        return DocumentSearchResponse(
            query=query,
            results=[_to_result(doc, float(score)) for doc, score in top],
        )

    def list_all(self, book_id: int | None = None) -> DocumentListResponse:
        documents = self._index.list_all(book_id=book_id)
        results = [_to_result(doc) for doc in documents]
        return DocumentListResponse(total=len(results), documents=results)

    def index_book_content(self, book: Book, content: str) -> DocumentUploadResponse:
        chunks_indexed = self._index.add_book_content(
            book_id=book.id,
            title=book.title,
            author=book.author,
            content=content,
        )
        return DocumentUploadResponse(book_id=book.id, chunks_indexed=chunks_indexed)

    def delete_book_content(self, book_id: int) -> DocumentDeleteResponse:
        chunks_deleted = self._index.delete_book_content(book_id)
        return DocumentDeleteResponse(book_id=book_id, chunks_deleted=chunks_deleted)

    def clear(self) -> DocumentClearResponse:
        return DocumentClearResponse(chunks_deleted=self._index.clear())
