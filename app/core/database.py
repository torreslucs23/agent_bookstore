from sqlalchemy import text
from sqlmodel import Session, create_engine
from dotenv import load_dotenv
import logging
import os

load_dotenv()

logging.basicConfig(level=logging.INFO)
logging.getLogger("sqlalchemy.engine").setLevel(logging.INFO)

logger = logging.getLogger(__name__)

engine = create_engine(os.getenv("DATABASE_URL"), echo=True)


def get_session():
    with Session(engine, expire_on_commit=False) as session:
        yield session


def check_database_connection() -> None:
    """Test database connection and log the result."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        logger.info("Database connection successful: %s", os.getenv("DATABASE_URL"))
    except Exception as exc:
        logger.error("Database connection failed: %s", exc, exc_info=True)
        raise
