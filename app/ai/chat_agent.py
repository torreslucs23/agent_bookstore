from __future__ import annotations

import logging

from langchain.agents import create_agent
from langchain_core.messages import BaseMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.redis import RedisSaver

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a helpful assistant specialized in Python programming. "
    "Give clear, accurate explanations and include short code examples when useful. "
    "Sempre responda em português."
)


def _build_checkpointer(redis_url: str) -> BaseCheckpointSaver:
    """Persist conversation threads in Redis; fall back to in-memory if it's unreachable."""
    try:
        saver = RedisSaver(redis_url=redis_url)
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

    def __init__(self, api_key: str, model: str, redis_url: str) -> None:
        # ChatOpenAI validates credential *presence* at construction time, so an
        # empty key would crash app startup entirely. A placeholder lets the app
        # (and every unrelated route) start normally; only an actual chat request
        # made without a real key fails, at the point where it's actually needed.
        llm = ChatOpenAI(model=model, api_key=api_key or "not-configured", temperature=0.2)

        self._agent = create_agent(
            llm,
            tools=[],
            system_prompt=SYSTEM_PROMPT,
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
