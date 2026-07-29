from logging.config import fileConfig
from alembic import context
from dotenv import load_dotenv
import os

from sqlmodel import SQLModel
from app.core.database import engine
from app.models.user import User
from app.models.refresh_token import RefreshToken
from app.models.book import Book
from app.models.contract_type import ContractType
from app.models.collaborator import Collaborator
from app.models.project import Project
from app.models.document import Document
from app.models.report import Report
from app.models.user_invite import UserInvite
from app.models.address import Address
from app.models.bank_account import BankAccount
from app.models.scholarship import Scholarship
from app.models.collaborator_project import CollaboratorProject
from app.models.clt_details import CltDetails


load_dotenv()

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = SQLModel.metadata


def run_migrations_offline() -> None:
    url = os.getenv("DATABASE_URL")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
