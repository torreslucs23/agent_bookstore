from __future__ import annotations

import logging
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.redis import RedisSaver

logger = logging.getLogger(__name__)

# Once a thread reaches this many messages, older ones are collapsed into a
# single summary message so the prompt sent to the model doesn't grow forever.
SUMMARIZATION_TRIGGER_MESSAGES = 15
# Messages kept verbatim after a summarization pass (the framework requires
# at least 1; there is no true "keep nothing" option).
SUMMARIZATION_KEEP_MESSAGES = 1

# A conversation thread that gets no new message (and isn't even read) for
# this long is considered abandoned. Redis drops the keys natively (native
# TTL, no cron/cleanup job needed); the *next* message with that thread_id
# just starts a brand-new, empty history instead of erroring out.
SESSION_TTL_MINUTES = 4 * 60

SYSTEM_PROMPT = (
    "You are the assistant for a virtual library. You are specialized in Python "
    "programming and can also answer questions about the books in the library "
    "catalog. Use the search_knowledge_base tool whenever the question could be "
    "answered by an indexed Python article or by a specific book's title, author "
    "or summary; for general Python questions unrelated to the indexed content, "
    "answer directly from your own knowledge instead of calling the tool. "
    "Give clear, accurate explanations and include short code examples when useful."
    "just answer questions related to the library and Python programming. If the user asks questions unrelated to these topics, politely decline to answer. "
    "Sempre responda em português."
)


def _build_checkpointer(redis_url: str) -> BaseCheckpointSaver:
    """Persist conversation threads in Redis; fall back to in-memory if it's unreachable.

    Every checkpoint/write key for a thread gets a native Redis TTL of
    ``SESSION_TTL_MINUTES``. ``refresh_on_read=True`` means the TTL is reset
    both when the user sends a new message (a write) and when the history is
    merely read (e.g. `GET /chat/{thread_id}`) — so the clock only runs out
    after 4h with *no* activity at all on the thread. Once it expires, Redis
    deletes the keys itself; there's nothing left to clean up, and the next
    message with that `thread_id` is treated as the start of a new session.
    """
    try:
        saver = RedisSaver(
            redis_url=redis_url,
            ttl={"default_ttl": SESSION_TTL_MINUTES, "refresh_on_read": True},
        )
        saver.setup()
        return saver
    except Exception:
        logger.warning(
            "Redis unavailable at %s, falling back to in-memory chat history.",
            redis_url,
            exc_info=True,
        )
        return InMemorySaver()


class ChatAgent:
    """Conversational Python-tutor agent with per-thread memory persisted via LangGraph."""

    def __init__(
        self,
        api_key: str,
        model: str,
        redis_url: str,
        tools: list[Any] | None = None,
    ) -> None:
        # ChatOpenAI validates credential *presence* at construction time, so an
        # empty key would crash app startup entirely. A placeholder lets the app
        # (and every unrelated route) start normally; only an actual chat request
        # made without a real key fails, at the point where it's actually needed.
        llm = ChatOpenAI(model=model, api_key=api_key or "not-configured", temperature=0.2)

        self._agent = create_agent(
            llm,
            tools=tools or [],
            system_prompt=SYSTEM_PROMPT,
            middleware=[
                SummarizationMiddleware(
                    model=llm,
                    trigger=("messages", SUMMARIZATION_TRIGGER_MESSAGES),
                    keep=("messages", SUMMARIZATION_KEEP_MESSAGES),
                ),
            ],
            checkpointer=_build_checkpointer(redis_url),
        )

    def ask(self, thread_id: str, message: str) -> str:
        result = self._agent.invoke(
            {"messages": [{"role": "user", "content": message}]},
            config={"configurable": {"thread_id": thread_id}},
        )
        return result["messages"][-1].content

    def get_history(self, thread_id: str) -> list[BaseMessage]:
        state = self._agent.get_state({"configurable": {"thread_id": thread_id}})
        if not state.values:
            return []
        return state.values.get("messages", [])