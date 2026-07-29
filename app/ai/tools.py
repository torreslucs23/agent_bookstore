from __future__ import annotations

from langchain_core.tools import tool

from app.services.document_service import DocumentService

SEARCH_K = 6


def build_search_tool(document_service: DocumentService):
    @tool
    def search_knowledge_base(query: str) -> str:
        """Search indexed Python articles and the library's book catalog.

        Use this for questions about a specific book (title, author, summary
        or its uploaded content) or about Python topics that might be
        covered by an indexed article (list comprehensions, decorators,
        context managers, generators, virtual environments). Do not use it
        for generic Python questions that are unrelated to the library
        content.
        """
        response = document_service.search(query, k=SEARCH_K)
        if not response.results:
            return "Nothing relevant was found in the knowledge base."
        return "\n\n".join(
            f"[{r.source}] {r.title}\n{r.content}" for r in response.results
        )

    return search_knowledge_base
