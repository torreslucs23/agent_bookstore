from sqlalchemy import func
from sqlmodel import Session, select
from app.models.user import User


class UserRepository:
    def get_by_email(self, session: Session, email: str) -> User | None:
        statement = select(User).where(User.email == email)
        return session.exec(statement).first()

    def get_by_cpf(self, session: Session, cpf: str) -> User | None:
        value = cpf.strip()
        normalized = value.lower() if "@" in value else value.replace(".", "").replace("-", "")
        statement = select(User).where(User.cpf == normalized)
        return session.exec(statement).first()
