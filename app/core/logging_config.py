import logging.config


class _SuppressWebSocketNoise(logging.Filter):
    """Drops uvicorn/websockets connection-lifecycle lines, which log the raw
    URL (including the auth token query param) for every websocket handshake."""

    _SILENCED_MESSAGES = {"connection open", "connection closed"}

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        if message in self._SILENCED_MESSAGES:
            return False
        return "[accepted]" not in message


def setup_logging():
    LOGGING_CONFIG = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "standard": {
                "format": "%(asctime)s - [%(name)s] - %(levelname)s - %(message)s",
            },
        },
        "filters": {
            "suppress_websocket_noise": {
                "()": _SuppressWebSocketNoise,
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "standard",
                "level": "INFO",
                "filters": ["suppress_websocket_noise"],
            },
        },
        "loggers": {
            "sqlalchemy.engine": {
                "level": "CRITICAL",
                "handlers": [],
                "propagate": False,
            },
            "sqlalchemy.pool": {
                "level": "CRITICAL",
                "handlers": [],
                "propagate": False,
            },
            "sqlalchemy.orm": {
                "level": "CRITICAL",
                "handlers": [],
                "propagate": False,
            },
            "httpx": {
                "level": "WARNING",
                "handlers": [],
                "propagate": False,
            },
        },
        "root": {
            "handlers": ["console"],
            "level": "INFO",
        },
    }
    logging.config.dictConfig(LOGGING_CONFIG)
