from datetime import datetime, timezone

from app.models.refresh_token import RefreshToken
from fastapi import HTTPException, status
from sqlmodel import Session, select, delete

from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.auth.utils import get_password_hash, verify_password
from app.auth.jwt_handler import create_access_token, create_refresh_token, create_password_reset_token, verify_password_reset_token
from app.services.email_service import EmailService
from app.core.settings import settings

class AuthService:
    def __init__(self):
        self.user_repo = UserRepository()

    def authenticate_user(self, session: Session, cpf: str, password: str) -> User:
        user = self.user_repo.get_by_cpf(session, cpf)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="CPF não encontrado.",
            )

        if not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Senha incorreta.",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Usuário inativo.",
            )

        return user
    
    def refresh_session(self, session: Session, token: str) -> str:
        statement = select(RefreshToken).where(RefreshToken.token == token)
        db_token = session.exec(statement).first()

        if not db_token or db_token.is_revoked:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Sessão inválida ou expirada."
            )

        expires_at = db_token.expires_at.replace(tzinfo=None)
        current_time = datetime.now(timezone.utc).replace(tzinfo=None)

        if expires_at < current_time:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Sessão inválida ou expirada."
            )

        user = session.get(User, db_token.user_id)

        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuário inválido ou inativo."
            )

        return create_access_token(
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            roles=user.roles,
        )

    def login(self, session: Session, cpf: str, password: str) -> dict:
        user = self.authenticate_user(session, cpf, password)

        user.last_login_at = datetime.now(timezone.utc)

        session.exec(
            delete(RefreshToken)
            .where(RefreshToken.user_id == user.id)
            .where(RefreshToken.expires_at < datetime.now(timezone.utc))
        )

        access_token = create_access_token(
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            roles=user.roles,
        )

        refresh_token_str = create_refresh_token(subject=str(user.id))

        session.add(user)
        session.add(RefreshToken(token=refresh_token_str, user_id=user.id))
        session.commit()

        return {
            "access_token": access_token,
            "refresh_token": refresh_token_str,
            "token_type": "bearer",
        }

    def forgot_password(self, session: Session, email: str) -> bool:
        user = self.user_repo.get_by_email(session, email)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        reset_token = create_password_reset_token(user.email, expires_minutes=15)

        reset_link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={reset_token}"
        email_service = EmailService()
        sent = email_service.send_password_reset(
            to_email=user.email,
            recovery_data=reset_link,
            is_link=True,
        )

        if not sent:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to send password reset email"
            )

        return True
    
    def reset_password(self, session: Session, token: str, email: str, password: str) -> bool:
        email_from_token = verify_password_reset_token(token)

        if not email_from_token or email_from_token != email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Token inválido ou expirado."
            )

        user = self.user_repo.get_by_email(session, email)

        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuário não encontrado ou inativo."
            )

        user.hashed_password = get_password_hash(password)

        session.add(user)
        session.commit()

        return True

    def change_password(
        self,
        session: Session,
        user_id: int,
        current_password: str,
        new_password: str,
    ) -> bool:
        user = session.get(User, user_id)

        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuário não encontrado ou inativo."
            )

        if not verify_password(current_password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Senha atual incorreta."
            )

        user.hashed_password = get_password_hash(new_password)

        session.add(user)
        session.commit()

        return True

    def logout(self, session: Session, refresh_token: str) -> None:
        token = session.exec(
            select(RefreshToken).where(RefreshToken.token == refresh_token)
        ).first()
        if token:
            token.is_revoked = True
            session.add(token)
            session.commit()
