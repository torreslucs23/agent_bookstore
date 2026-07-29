from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv(override=True)


@dataclass(frozen=True)
class Settings:
    database_url: str
    FRONTEND_ALLOWED_ORIGINS: list[str]
    OPENAI_API_KEY: str
    OPENAI_MODEL: str
    REDIS_URL: str


def _load() -> Settings:
    return Settings(
        database_url=os.getenv("DATABASE_URL", "sqlite:///./db.sqlite3").strip(),
        FRONTEND_ALLOWED_ORIGINS=[
            origin.strip()
            for origin in os.getenv("FRONTEND_ALLOWED_ORIGINS", "").split(",")
            if origin.strip()
        ]
        or ["http://localhost:5173", "http://localhost:8080"],
        OPENAI_API_KEY=os.getenv("OPENAI_API_KEY", "").strip(),
        OPENAI_MODEL=os.getenv("OPENAI_MODEL", "gpt-4o").strip(),
        REDIS_URL=os.getenv("REDIS_URL", "redis://localhost:6379").strip(),
    )


settings = _load()
