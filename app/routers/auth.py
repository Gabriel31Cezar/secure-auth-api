from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from jwt.exceptions import PyJWTError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User
from app.schemas import (
    LogoutRequest,
    RefreshTokenRequest,
    Token,
    TwoFactorSetupResponse,
    TwoFactorVerifyRequest,
    UserCreate,
    UserResponse,
)
from app.security import (
    build_totp_uri,
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_qr_code_base64,
    generate_totp_secret,
    get_client_ip,
    get_current_user,
    get_password_hash,
    is_token_revoked,
    limiter,
    log_audit_event,
    oauth2_scheme,
    revoke_token,
    verify_password,
    verify_totp_code,
)

router = APIRouter(prefix="/auth", tags=["Autenticação"])

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register_user(
    request: Request,
    user_in: UserCreate,
    db: Session = Depends(get_db),
):
    ip = get_client_ip(request)

    if db.query(User).filter(User.email == user_in.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="E-mail já cadastrado.",
        )

    if db.query(User).filter(User.username == user_in.username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nome de utilizador já em uso.",
        )

    # Primeiro usuário do sistema ou username definido em FIRST_ADMIN_USERNAME recebe role="admin"
    is_first_user = db.query(User.id).first() is None
    is_configured_admin = (
        bool(settings.FIRST_ADMIN_USERNAME)
        and user_in.username.lower() == settings.FIRST_ADMIN_USERNAME.lower()
    )
    assigned_role = "admin" if (is_first_user or is_configured_admin) else "user"

    new_user = User(
        email=user_in.email,
        username=user_in.username,
        hashed_password=get_password_hash(user_in.password),
        role=assigned_role,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    log_audit_event(
        db=db,
        event_type="REGISTER",
        username=new_user.username,
        ip_address=ip,
        details=f"Usuário registrado com role={assigned_role}",
    )
    return new_user


@router.post("/login", response_model=Token)
@limiter.limit("10/minute")
def login_for_access_token(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    x_2fa_code: Optional[str] = Header(default=None, alias="X-2FA-Code"),
    db: Session = Depends(get_db),
):
    ip = get_client_ip(request)
    identifier = form_data.username.strip()

    user = (
        db.query(User)
        .filter((User.username == identifier) | (User.email == identifier))
        .first()
    )

    if not user:
        log_audit_event(
            db=db,
            event_type="LOGIN_FAILED",
            username=identifier,
            ip_address=ip,
            details="Usuário inexistente",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais inválidas.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    now = datetime.now(timezone.utc)
    locked_until = _ensure_utc(user.locked_until)
    if locked_until and locked_until > now:
        log_audit_event(
            db=db,
            event_type="LOGIN_FAILED",
            username=user.username,
            ip_address=ip,
            details="Conta temporariamente bloqueada por excesso de tentativas",
        )
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail="Conta temporariamente bloqueada devido a múltiplas tentativas falhas. Tente novamente mais tarde.",
        )

    if not verify_password(form_data.password, user.hashed_password):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
        db.commit()

        log_audit_event(
            db=db,
            event_type="LOGIN_FAILED",
            username=user.username,
            ip_address=ip,
            details=f"Senha incorreta (tentativa {user.failed_login_attempts})",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais inválidas.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verifica 2FA se estiver habilitado na conta
    if user.is_2fa_enabled:
        totp_code = x_2fa_code or form_data.client_secret
        if not totp_code:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Código 2FA obrigatório. Envie no cabeçalho X-2FA-Code.",
                headers={"X-2FA-Required": "true"},
            )
        if not user.two_factor_secret or not verify_totp_code(user.two_factor_secret, totp_code.strip()):
            log_audit_event(
                db=db,
                event_type="LOGIN_FAILED",
                username=user.username,
                ip_address=ip,
                details="Código 2FA inválido",
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Código 2FA inválido ou expirado.",
            )

    # Reset de tentativas falhas após sucesso
    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()

    token_claims = {"sub": user.username, "role": user.role}
    access_token = create_access_token(data=token_claims)
    refresh_token = create_refresh_token(data=token_claims)

    log_audit_event(
        db=db,
        event_type="LOGIN_SUCCESS",
        username=user.username,
        ip_address=ip,
        details=f"Login realizado (role={user.role}, 2fa={user.is_2fa_enabled})",
    )

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )


@router.post("/refresh", response_model=Token)
def refresh_access_token(
    body: RefreshTokenRequest,
    db: Session = Depends(get_db),
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Refresh token inválido ou expirado.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(body.refresh_token)
        username: Optional[str] = payload.get("sub")
        token_type: Optional[str] = payload.get("type")
        jti: Optional[str] = payload.get("jti")

        if not username or token_type != "refresh" or not jti:
            raise credentials_exception

        if is_token_revoked(db, jti):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token revogado.",
            )
    except PyJWTError:
        raise credentials_exception

    user = db.query(User).filter(User.username == username).first()
    if not user or not user.is_active:
        raise credentials_exception

    # Rotaciona o refresh token antigo revogando-o e emitindo um novo par
    revoke_token(db, payload)

    token_claims = {"sub": user.username, "role": user.role}
    new_access = create_access_token(data=token_claims)
    new_refresh = create_refresh_token(data=token_claims)

    return Token(
        access_token=new_access,
        refresh_token=new_refresh,
        token_type="bearer",
    )


@router.post("/logout")
def logout_user(
    request: Request,
    body: Optional[LogoutRequest] = None,
    token: str = Depends(oauth2_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        access_payload = decode_token(token)
        revoke_token(db, access_payload)
    except PyJWTError:
        pass

    if body and body.refresh_token:
        try:
            refresh_payload = decode_token(body.refresh_token)
            revoke_token(db, refresh_payload)
        except PyJWTError:
            pass

    log_audit_event(
        db=db,
        event_type="LOGOUT",
        username=current_user.username,
        ip_address=get_client_ip(request),
        details="Sessão encerrada e tokens adicionados à blacklist",
    )
    return {"message": "Logout realizado com sucesso. Token revogado."}


@router.post("/2fa/setup", response_model=TwoFactorSetupResponse)
def setup_two_factor(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    secret = generate_totp_secret()
    current_user.two_factor_secret = secret
    current_user.is_2fa_enabled = False
    db.commit()

    uri = build_totp_uri(current_user.username, secret)
    qr_base64 = generate_qr_code_base64(uri)

    return TwoFactorSetupResponse(
        secret=secret,
        otpauth_uri=uri,
        qr_code_base64=qr_base64,
    )


@router.post("/2fa/verify")
def verify_and_enable_two_factor(
    request: Request,
    payload: TwoFactorVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.two_factor_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Execute /auth/2fa/setup antes de verificar o código.",
        )

    if not verify_totp_code(current_user.two_factor_secret, payload.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Código TOTP inválido.",
        )

    current_user.is_2fa_enabled = True
    db.commit()

    log_audit_event(
        db=db,
        event_type="2FA_ENABLED",
        username=current_user.username,
        ip_address=get_client_ip(request),
        details="Autenticação em dois fatores (TOTP) ativada",
    )
    return {"message": "Autenticação em dois fatores (2FA) ativada com sucesso!"}