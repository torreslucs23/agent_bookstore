from __future__ import annotations

import logging
import threading

from langchain_community.embeddings import FastEmbedEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

CHUNK_SIZE = 800
CHUNK_OVERLAP = 120

_splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)


def _chunk_document(text: str, parent_id: str, metadata: dict) -> list[Document]:
    """Split text into chunks, tagging each with the parent it belongs to.

    `parent_id` + `chunk_index` let separate chunks of the same source document
    be identified and, if needed, grouped back together later.
    """
    chunks = _splitter.split_text(text)
    return [
        Document(
            page_content=chunk,
            metadata={
                **metadata,
                "parent_id": parent_id,
                "chunk_index": i,
                "chunk_count": len(chunks),
            },
        )
        for i, chunk in enumerate(chunks)
    ]


class VectorStoreIndex:
    """FAISS index over user-uploaded book content.

    Starts completely empty — nothing is auto-loaded from disk or from the
    SQLite book catalog. The only way documents get in is through
    `add_book_content`, called from `POST /books/{book_id}/content` once the
    user uploads a PDF for a book. The underlying FAISS store itself is only
    created lazily, on that first call (or the first `delete`/`list_all`/
    `search` if the index happens to already hold something), so importing or
    booting the app — and running the CRUD test suite — never pays the
    embedding-model loading cost unless semantic search is actually used.
    """

    def __init__(self) -> None:
        self._store: FAISS | None = None
        self._embeddings: FastEmbedEmbeddings | None = None
        self._lock = threading.Lock()

    def _get_embeddings(self) -> FastEmbedEmbeddings:
        if self._embeddings is None:
            self._embeddings = FastEmbedEmbeddings(model_name=EMBEDDING_MODEL)
        return self._embeddings

    def _ensure_built(self) -> FAISS | None:
        # No default corpus to load — the index only ever contains what was
        # explicitly indexed via `add_book_content`. This just returns
        # whatever is already there (or None, before the first upload).
        return self._store

    def search(self, query: str, k: int = 4) -> list[tuple[Document, float]]:
        store = self._ensure_built()
        if store is None:
            return []
        return store.similarity_search_with_score(query, k=k)

    def list_all(self, book_id: int | None = None) -> list[Document]:
        """Return every chunk currently indexed, optionally filtered by book_id."""
        store = self._ensure_built()
        if store is None:
            return []
        documents = list(store.docstore._dict.values())
        if book_id is not None:
            documents = [doc for doc in documents if doc.metadata.get("book_id") == book_id]
        return documents

    def add_book_content(self, book_id: int, title: str, author: str, content: str) -> int:
        """Chunk and index long-form content (e.g. an uploaded article) for a book.

        Each chunk's metadata carries `book_id`, so it can be traced back to the
        book it belongs to. Returns the number of chunks indexed.
        """
        self._ensure_built()  # make sure the base index (and embeddings) exist first
        chunks = _chunk_document(
            content,
            parent_id=f"book:{book_id}",
            metadata={"source": "book", "book_id": book_id, "title": title, "author": author},
        )
        if not chunks:
            return 0

        with self._lock:
            try:
                if self._store is None:
                    self._store = FAISS.from_documents(chunks, self._get_embeddings())
                else:
                    self._store.add_documents(chunks)
            except Exception:
                logger.warning("Could not index uploaded content for book %s.", book_id, exc_info=True)
                return 0
        return len(chunks)

    def delete_book_content(self, book_id: int) -> int:
        """Remove every indexed chunk belonging to a book. Returns how many were removed."""
        store = self._ensure_built()
        if store is None:
            return 0

        with self._lock:
            ids_to_delete = [
                doc_id
                for doc_id, doc in store.docstore._dict.items()
                if doc.metadata.get("book_id") == book_id
            ]
            if not ids_to_delete:
                return 0
            store.delete(ids_to_delete)
        return len(ids_to_delete)

    def clear(self) -> int:
        """Wipe the entire index. Returns how many chunks were removed.

        The index stays empty afterward — there was never a default corpus to
        reload, so this simply drops everything that had been uploaded so far.
        """
        with self._lock:
            count = self._store.index.ntotal if self._store is not None else 0
            self._store = None
            return count