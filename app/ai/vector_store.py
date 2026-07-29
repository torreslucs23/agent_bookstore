from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from pathlib import Path

from langchain_community.embeddings import FastEmbedEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlmodel import Session, select

from app.models.book import Book

logger = logging.getLogger(__name__)

ARTICLES_DIR = Path(__file__).parent / "documents" / "articles"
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


def _load_article_documents() -> list[Document]:
    documents = []
    for path in sorted(ARTICLES_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = text.splitlines()[0].lstrip("# ").strip()
        slug = path.stem
        documents.extend(
            _chunk_document(
                text,
                parent_id=f"article:{slug}",
                metadata={"source": "article", "title": title, "slug": slug},
            )
        )
    return documents


def _book_document_text(title: str, author: str, publication_date, summary: str) -> str:
    return (
        f"Livro: {title}\n"
        f"Autor: {author}\n"
        f"Publicado em: {publication_date}\n"
        f"Resumo: {summary}"
    )


def _load_book_documents(session: Session) -> list[Document]:
    books = session.exec(select(Book)).all()
    documents = []
    for book in books:
        text = _book_document_text(book.title, book.author, book.publication_date, book.summary)
        documents.extend(
            _chunk_document(
                text,
                parent_id=f"book:{book.id}",
                metadata={"source": "book", "book_id": book.id, "title": book.title, "author": book.author},
            )
        )
    return documents


class VectorStoreIndex:
    """FAISS index over the article corpus and the book catalog.

    Built lazily on first search rather than at startup, so importing/booting
    the app (and running unrelated tests) never pays the embedding-model
    loading cost unless semantic search is actually used. New book content can
    be added later via `add_book_content`, which appends to the same index
    instead of rebuilding it from scratch.
    """

    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self._session_factory = session_factory
        self._store: FAISS | None = None
        self._embeddings: FastEmbedEmbeddings | None = None
        self._built = False
        self._lock = threading.Lock()

    def _get_embeddings(self) -> FastEmbedEmbeddings:
        if self._embeddings is None:
            self._embeddings = FastEmbedEmbeddings(model_name=EMBEDDING_MODEL)
        return self._embeddings

    def _ensure_built(self) -> FAISS | None:
        with self._lock:
            if self._built:
                return self._store
            with self._session_factory() as session:
                documents = _load_article_documents() + _load_book_documents(session)
            if documents:
                try:
                    self._store = FAISS.from_documents(documents, self._get_embeddings())
                except Exception:
                    logger.warning("Could not build the semantic search index.", exc_info=True)
                    self._store = None
            self._built = True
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
        """Wipe the entire index (articles included). Returns how many chunks were removed.

        Unlike a fresh `VectorStoreIndex`, this does *not* reload the article
        corpus afterward — the index stays empty until something is added via
        `add_book_content`. Restarting the process brings the articles back.
        """
        with self._lock:
            count = self._store.index.ntotal if self._store is not None else 0
            self._store = None
            self._built = True  # skip the lazy rebuild that would reload the articles
            return count
