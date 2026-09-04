"""Unit tests for `DocumentService.search` — the merge/dedup/translation logic.

The FAISS index and the OpenAI translator are replaced with in-memory fakes;
no embedding model is loaded and no network call is made.
"""

from langchain_core.documents import Document

from app.services.document_service import DocumentService


class FakeIndex:
    """Returns pre-canned `(Document, score)` hits per exact query string."""

    def __init__(self, hits_by_query: dict[str, list[tuple[Document, float]]]) -> None:
        self._hits_by_query = hits_by_query
        self.queries: list[str] = []

    def search(self, query: str, k: int = 4) -> list[tuple[Document, float]]:
        self.queries.append(query)
        return self._hits_by_query.get(query, [])


class FakeTranslator:
    def __init__(self, translation: str) -> None:
        self._translation = translation

    def to_english(self, query: str) -> str:
        return self._translation


def _doc(doc_id: str, text: str = "chunk") -> Document:
    return Document(id=doc_id, page_content=text, metadata={"source": "book", "title": "T", "book_id": 1})


def test_search_orders_results_by_score_ascending():
    index = FakeIndex({"query": [(_doc("a"), 0.5), (_doc("b"), 0.1)]})
    service = DocumentService(index)

    response = service.search("query", k=5)

    assert [r.score for r in response.results] == [0.1, 0.5]


def test_search_caps_results_at_k():
    index = FakeIndex({"query": [(_doc(str(i)), float(i)) for i in range(5)]})
    service = DocumentService(index)

    response = service.search("query", k=2)

    assert len(response.results) == 2


def test_search_without_translator_queries_the_index_once():
    index = FakeIndex({"pergunta": [(_doc("a"), 0.2)]})
    service = DocumentService(index, translator=None)

    service.search("pergunta", k=3)

    assert index.queries == ["pergunta"]


def test_search_merges_translated_query_and_dedupes_keeping_best_score():
    shared = _doc("shared")
    index = FakeIndex(
        {
            "pergunta": [(shared, 0.9), (_doc("only-pt"), 0.4)],
            "question": [(shared, 0.3), (_doc("only-en"), 0.7)],
        }
    )
    service = DocumentService(index, translator=FakeTranslator("question"))

    response = service.search("pergunta", k=10)

    assert index.queries == ["pergunta", "question"]
    by_score = {round(r.score, 1) for r in response.results}
    assert 0.9 not in by_score  # the worse score for the shared doc was dropped
    assert 0.3 in by_score
    assert len(response.results) == 3  # shared + only-pt + only-en


def test_search_skips_translation_when_it_matches_the_original_query():
    index = FakeIndex({"list comprehension": [(_doc("a"), 0.2)]})
    service = DocumentService(index, translator=FakeTranslator("list comprehension"))

    service.search("list comprehension", k=3)

    assert index.queries == ["list comprehension"]
