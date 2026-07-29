from __future__ import annotations

import logging

from langchain_openai import ChatOpenAI

logger = logging.getLogger(__name__)

TRANSLATE_PROMPT = (
    "Translate the search query below to English. Reply with only the "
    "translated query and nothing else. If it is already in English, "
    "reply with it unchanged.\n\nQuery: {query}"
)


class QueryTranslator:
    """Translates a search query to English, to help retrieval find content
    written in a different language than the query (e.g. an English book
    searched with a Portuguese question).

    A no-op (returns None) when no OpenAI key is configured, so semantic
    search keeps working key-free — it just won't get the English variant.
    """

    def __init__(self, api_key: str, model: str) -> None:
        self._enabled = bool(api_key)
        self._llm = ChatOpenAI(model=model, api_key=api_key or "not-configured", temperature=0)

    def to_english(self, query: str) -> str | None:
        if not self._enabled:
            return None
        try:
            response = self._llm.invoke(TRANSLATE_PROMPT.format(query=query))
            translated = (response.content or "").strip()
        except Exception:
            logger.warning("Query translation failed; searching in the original language only.", exc_info=True)
            return None
        return translated or None
