import logging

from sqlalchemy import text
from sqlmodel import Session, SQLModel, create_engine

from app.core.settings import settings

logging.basicConfig(level=logging.INFO)
logging.getLogger("sqlalchemy.engine").setLevel(logging.INFO)

logger = logging.getLogger(__name__)

connect_args = (
    {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
)
engine = create_engine(settings.database_url, echo=True, connect_args=connect_args)


def get_session():
    with Session(engine, expire_on_commit=False) as session:
        yield session


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)


def check_database_connection() -> None:
    """Test database connection and log the result."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        logger.info("Database connection successful: %s", settings.database_url)
    except Exception as exc:
        logger.error("Database connection failed: %s", exc, exc_info=True)
        raise
