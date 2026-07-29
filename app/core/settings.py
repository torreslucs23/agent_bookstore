from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv(override=True)


@dataclass(frozen=True)
class Settings:
    database_url: str
    FRONTEND_ALLOWED_ORIGINS: list[str]


def _load() -> Settings:
    return Settings(
        database_url=os.getenv("DATABASE_URL", "sqlite:///./db.sqlite3").strip(),
        FRONTEND_ALLOWED_ORIGINS=[
            origin.strip()
            for origin in os.getenv("FRONTEND_ALLOWED_ORIGINS", "").split(",")
            if origin.strip()
        ]
        or ["http://localhost:5173", "http://localhost:8080"],
    )


settings = _load()
