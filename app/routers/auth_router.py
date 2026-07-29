import base64
import binascii
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status, Response, Cookie
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from sqlmodel import Session, select

from app.auth.jwt_bearer import get_current_user
from app.core.database import get_session
from app.models.user import User
from app.repositories.address_repository import AddressRepository
from app.repositories.bank_account_repository import BankAccountRepository
from app.repositories.clt_details_repository import CltDetailsRepository
from app.repositories.collaborator_repository import CollaboratorRepository
from app.repositories.scholarship_repository import ScholarshipRepository
from app.schemas.me import MeResponse, OnboardingStatus
from app.services.auth_service import AuthService
from app.services.invite_service import InviteService


auth_router = APIRouter()
auth_service = AuthService()
invite_service = InviteService()

class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    success: bool
    message: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    message: str
    
class ResetPasswordRequest(BaseModel):
    token: str
    email: EmailStr
    new_password: str

class ResetPasswordResponse(BaseModel):
    success: bool
    message: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


@auth_router.post("/login", response_model=LoginResponse)
def login(
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session)
):
    result = auth_service.login(
        session=session,
        cpf=form_data.username,
        password=form_data.password,
    )
    response.set_cookie(
        key="cais_refresh_token",
        value=result["refresh_token"],
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=30 * 24 * 60 * 60,
    )
    
    return LoginResponse(
        access_token=result["access_token"],
        token_type=result["token_type"],
        message="Login successful."
    )

@auth_router.post('/forgot-password', response_model=ForgotPasswordResponse)
def forgot_password(
    request: ForgotPasswordRequest,
    session: Session = Depends(get_session)):
    auth_service.forgot_password(
        session=session,
        email=request.email,
    )
    
    return ForgotPasswordResponse(
        success=True,
        message="Password reset email sent successfully."
    )
    
class RefreshResponse(BaseModel):
    access_token: str
    token_type: str

@auth_router.post("/refresh", response_model=RefreshResponse)
def refresh(
    session: Session = Depends(get_session),
    refresh_token: str = Cookie(alias="cais_refresh_token", default=None)
):
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessão não encontrada."
        )

    new_access_token = auth_service.refresh_session(
        session=session,
        token=refresh_token
    )

    return RefreshResponse(
        access_token=new_access_token,
        token_type="bearer"
    )
    
@auth_router.post('/reset-password', response_model=ResetPasswordResponse)
def reset_password(
    request: ResetPasswordRequest,
    session: Session = Depends(get_session)
):
    auth_service.reset_password(
        session=session,
        token=request.token,
        email=request.email,
        password=request.new_password
    )

    return ResetPasswordResponse(
        success=True,
        message="Senha atualizada com sucesso."
    )


@auth_router.post('/change-password', response_model=ResetPasswordResponse)
def change_password(
    request: ChangePasswordRequest,
    session: Session = Depends(get_session),
    user_id_str: str = Depends(get_current_user),
):
    auth_service.change_password(
        session=session,
        user_id=int(user_id_str),
        current_password=request.current_password,
        new_password=request.new_password,
    )

    return ResetPasswordResponse(
        success=True,
        message="Senha atualizada com sucesso.",
    )


class RegisterAddressRequest(BaseModel):
    zip_code: str | None = None
    street: str | None = None
    number: str | None = None
    complement: str | None = None
    neighborhood: str | None = None
    city: str | None = None
    state: str | None = None


class RegisterBankAccountRequest(BaseModel):
    bank_name: str | None = None
    bank_code: str | None = None
    agency_number: str | None = None
    account_number: str | None = None
    account_digit: str | None = None
    pix_key: str | None = None
    pix_key_type: str | None = None


class RegisterScholarshipRequest(BaseModel):
    institution_name: str | None = None
    course: str | None = None
    start_date: date | None = None
    rg: str | None = None
    matricula: str | None = None
    endereco_ies: str | None = None
    numero_contrato: str | None = None
    cnpj_ies: str | None = None
    supervisor_cais: str | None = None
    supervisor_ies: str | None = None
    horario_inicio: str | None = None
    horario_fim: str | None = None
    horas: str | None = None


class RegisterCorporatePhotoRequest(BaseModel):
    file_name: str
    content_type: str | None = None
    content_base64: str


class RegisterFromInviteRequest(BaseModel):
    token: str
    cpf: str
    full_name: str
    password: str
    social_name: str | None = None
    email_cais: EmailStr | None = None
    phone: str | None = None
    project_name: str | None = None
    address: RegisterAddressRequest | None = None
    bank_account: RegisterBankAccountRequest | None = None
    scholarship: RegisterScholarshipRequest | None = None
    scholarships: list[RegisterScholarshipRequest] | None = None
    corporate_photo: RegisterCorporatePhotoRequest | None = None


class RegisterFromInviteResponse(BaseModel):
    success: bool
    message: str


class UpdateMeRequest(BaseModel):
    email: EmailStr
    email_cais: EmailStr | None = None
    cpf: str
    full_name: str
    social_name: str | None = None


@auth_router.post('/logout', status_code=204)
def logout(
    response: Response,
    session: Session = Depends(get_session),
    refresh_token: str = Cookie(alias='cais_refresh_token', default=None),
):
    if refresh_token:
        auth_service.logout(session, refresh_token)
    response.delete_cookie(key='cais_refresh_token', httponly=True, samesite='lax')


@auth_router.post('/register', response_model=RegisterFromInviteResponse, status_code=201)
def register_from_invite(
    request: RegisterFromInviteRequest,
    session: Session = Depends(get_session),
):
    corporate_photo = None
    if request.corporate_photo:
        try:
            corporate_photo = {
                "file_name": request.corporate_photo.file_name,
                "content_type": request.corporate_photo.content_type,
                "content": base64.b64decode(
                    request.corporate_photo.content_base64,
                    validate=True,
                ),
            }
        except (binascii.Error, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Foto corporativa invalida.",
            ) from exc

    invite_service.register_from_invite(
        session=session,
        token=request.token,
        cpf=request.cpf,
        full_name=request.full_name,
        password=request.password,
        social_name=request.social_name,
        email_cais=request.email_cais,
        phone=request.phone,
        project_name=request.project_name,
        address=request.address.model_dump() if request.address else None,
        bank_account=request.bank_account.model_dump() if request.bank_account else None,
        scholarship=request.scholarship.model_dump() if request.scholarship else None,
        scholarships=(
            [scholarship.model_dump() for scholarship in request.scholarships]
            if request.scholarships
            else None
        ),
        corporate_photo=corporate_photo,
    )

    return RegisterFromInviteResponse(
        success=True,
        message="Conta criada com sucesso.",
    )


_collaborator_repo = CollaboratorRepository()
_address_repo = AddressRepository()
_bank_account_repo = BankAccountRepository()
_scholarship_repo = ScholarshipRepository()
_clt_details_repo = CltDetailsRepository()


@auth_router.get('/me', response_model=MeResponse)
def get_me(
    session: Session = Depends(get_session),
    user_id_str: str = Depends(get_current_user),
):
    user = session.get(User, int(user_id_str))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    collaborator = _collaborator_repo.get_by_user_id(session, user.id)

    addresses = []
    bank_accounts = []
    scholarships = []
    clt_details = None

    if collaborator:
        addresses = _address_repo.get_by_collaborator_id(session, collaborator.id)
        bank_accounts = _bank_account_repo.get_by_collaborator_id(session, collaborator.id)

        if user.employee_type == "bolsista":
            scholarships = _scholarship_repo.get_by_collaborator_id(session, collaborator.id)
        elif user.employee_type == "clt":
            clt_details = _clt_details_repo.get_by_collaborator_id(session, collaborator.id)

    onboarding_status = OnboardingStatus(
        collaborator=collaborator is not None,
        address=len(addresses) > 0,
        bank_account=len(bank_accounts) > 0,
        scholarship=len(scholarships) > 0,
        clt_details=clt_details is not None,
    )

    return MeResponse(
        id=user.id,
        email=user.email,
        email_cais=user.email_cais,
        cpf=user.cpf,
        full_name=user.full_name,
        social_name=user.social_name,
        roles=user.roles,
        employee_type=user.employee_type,
        is_active=user.is_active,
        onboarding_status=onboarding_status,
        collaborator=collaborator,
        addresses=addresses,
        bank_accounts=bank_accounts,
        scholarships=scholarships,
        clt_details=clt_details,
    )


@auth_router.patch('/me', response_model=MeResponse)
def update_me(
    request: UpdateMeRequest,
    session: Session = Depends(get_session),
    user_id_str: str = Depends(get_current_user),
):
    user = session.get(User, int(user_id_str))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    normalized_cpf = request.cpf.replace(".", "").replace("-", "").strip()
    normalized_social_name = request.social_name.strip() if request.social_name else None
    normalized_email_cais = request.email_cais or None

    unique_fields = {
        "email": request.email,
        "email_cais": normalized_email_cais,
        "cpf": normalized_cpf,
    }
    for field, value in unique_fields.items():
        if value is None:
            continue
        existing_user = session.exec(
            select(User).where(getattr(User, field) == value, User.id != user.id)
        ).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"{field} já cadastrado.",
            )

    user.email = request.email
    user.email_cais = normalized_email_cais
    user.cpf = normalized_cpf
    user.full_name = request.full_name.strip()
    user.social_name = normalized_social_name
    session.add(user)
    session.commit()

    return get_me(session=session, user_id_str=user_id_str)
