from datetime import timedelta

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import (
    DUMMY_HASH,
    as_utc,
    create_access_token,
    generate_totp_secret,
    get_totp_uri,
    hash_password,
    hash_token,
    new_refresh_token,
    new_reset_token,
    utcnow,
    verify_password,
    verify_totp_code,
)
from app.db.session import get_db
from app.models.user import PasswordResetToken, RefreshToken, User
from app.schemas.auth import (
    ForgotPasswordIn,
    LoginIn,
    RegisterIn,
    ResetPasswordIn,
    TokenOut,
    TotpCodeIn,
    TotpSetupOut,
    UserOut,
)
from app.services.email_service import send_password_reset_email
from app.services.encryption_service import decrypt_text, encrypt_text

router = APIRouter(prefix="/auth", tags=["auth"])
COOKIE_NAME = "refresh_token"
COOKIE_PATH = "/api/v1/auth"


def _set_refresh_cookie(response: Response, raw: str) -> None:
    s = get_settings()
    response.set_cookie(
        COOKIE_NAME,
        raw,
        max_age=s.refresh_token_days * 86400,
        path=COOKIE_PATH,
        httponly=True,
        secure=s.cookie_secure,
        samesite="strict",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path=COOKIE_PATH)


def _issue_refresh(db: Session, user_id) -> str:
    raw = new_refresh_token()
    db.add(
        RefreshToken(
            user_id=user_id,
            token_hash=hash_token(raw),
            expires_at=utcnow() + timedelta(days=get_settings().refresh_token_days),
        )
    )
    return raw


def _token_response(user: User, raw_refresh: str, response: Response) -> TokenOut:
    access, expires_in = create_access_token(user.id, role=user.role)
    _set_refresh_cookie(response, raw_refresh)
    return TokenOut(access_token=access, expires_in=expires_in, user=user)


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if db.scalar(select(User.id).where(func.lower(User.email) == email)):
        raise AppError(409, "EMAIL_EXISTS", "An account with this email already exists.")
    user = User(
        email=email,
        full_name=body.full_name,
        password_hash=hash_password(body.password),
        role="user",
        consent_at=utcnow(),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "EMAIL_EXISTS", "An account with this email already exists.")
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    s = get_settings()
    email = body.email.strip().lower()
    user = db.scalar(select(User).where(func.lower(User.email) == email).with_for_update())
    invalid = AppError(401, "INVALID_CREDENTIALS", "Invalid email or password.")

    if user is None:
        verify_password(body.password, DUMMY_HASH)
        raise invalid

    if user.is_suspended:
        raise AppError(403, "ACCOUNT_SUSPENDED", "This account has been suspended by an administrator.")

    now = utcnow()
    if user.locked_until is not None:
        if as_utc(user.locked_until) > now:
            raise AppError(423, "ACCOUNT_LOCKED", "Account locked after too many failed attempts. Try again later.")
        user.locked_until, user.failed_logins = None, 0

    if not verify_password(body.password, user.password_hash):
        user.failed_logins += 1
        if user.failed_logins >= s.max_failed_logins:
            user.locked_until = now + timedelta(minutes=s.lockout_minutes)
            db.commit()
            raise AppError(423, "ACCOUNT_LOCKED", "Account locked after too many failed attempts. Try again later.")
        db.commit()
        raise invalid

    if user.totp_enabled and user.totp_secret_enc:
        if not body.totp_code:
            raise AppError(401, "TOTP_REQUIRED", "Two-factor authentication code is required.")
        secret = decrypt_text(user.totp_secret_enc)
        if not verify_totp_code(secret, body.totp_code):
            raise AppError(401, "INVALID_TOTP", "Invalid two-factor authentication code.")

    user.failed_logins, user.locked_until = 0, None
    raw_refresh = _issue_refresh(db, user.id)
    db.commit()
    return _token_response(user, raw_refresh, response)


@router.post("/refresh", response_model=TokenOut)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    raw = request.cookies.get(COOKIE_NAME)
    if not raw:
        raise AppError(401, "INVALID_REFRESH_TOKEN", "Refresh token missing or invalid.")

    row = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw)).with_for_update())
    now = utcnow()

    if row is None:
        raise AppError(401, "INVALID_REFRESH_TOKEN", "Refresh token missing or invalid.")
    if row.revoked_at is not None:
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == row.user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        db.commit()
        _clear_refresh_cookie(response)
        raise AppError(401, "REFRESH_TOKEN_REUSED", "Refresh token was already used. Please log in again.")
    if as_utc(row.expires_at) <= now:
        _clear_refresh_cookie(response)
        raise AppError(401, "REFRESH_EXPIRED", "Refresh token has expired.")

    user = db.get(User, row.user_id)
    if user is None or user.is_suspended:
        _clear_refresh_cookie(response)
        raise AppError(401, "INVALID_REFRESH_TOKEN", "User no longer exists or is suspended.")

    row.revoked_at = now
    new_raw = _issue_refresh(db, user.id)
    db.commit()
    return _token_response(user, new_raw, response)


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    raw = request.cookies.get(COOKIE_NAME)
    if raw:
        db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.token_hash == hash_token(raw),
                RefreshToken.user_id == current_user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=utcnow())
        )
        db.commit()
    response = Response(status_code=204)
    _clear_refresh_cookie(response)
    return response


@router.post("/forgot-password")
def forgot_password(body: ForgotPasswordIn, db: Session = Depends(get_db)):
    """Initiate email password reset (FR-4). Always returns 200 to prevent email enumeration."""
    email = body.email.strip().lower()
    user = db.scalar(select(User).where(func.lower(User.email) == email))
    if user is not None and not user.is_suspended:
        raw_token = new_reset_token()
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=utcnow() + timedelta(minutes=30),
            )
        )
        db.commit()
        send_password_reset_email(user.email, raw_token)
    return {"message": "If an account with that email exists, a password reset link has been sent."}


@router.post("/reset-password")
def reset_password(body: ResetPasswordIn, db: Session = Depends(get_db)):
    now = utcnow()
    row = db.scalar(
        select(PasswordResetToken)
        .where(PasswordResetToken.token_hash == hash_token(body.token))
        .with_for_update()
    )
    if row is None or row.used_at is not None or as_utc(row.expires_at) <= now:
        raise AppError(400, "INVALID_RESET_TOKEN", "Password reset token is invalid or has expired.")

    user = db.get(User, row.user_id)
    if user is None:
        raise AppError(400, "INVALID_RESET_TOKEN", "Account not found.")

    user.password_hash = hash_password(body.new_password)
    user.failed_logins = 0
    user.locked_until = None
    row.used_at = now
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    db.commit()
    return {"message": "Password reset successfully. You can now sign in with your new password."}


@router.post("/2fa/setup", response_model=TotpSetupOut)
def setup_totp(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    secret = generate_totp_secret()
    current_user.totp_secret_enc = encrypt_text(secret)
    current_user.totp_enabled = False
    db.commit()
    return TotpSetupOut(secret=secret, otpauth_uri=get_totp_uri(current_user.email, secret))


@router.post("/2fa/verify")
def verify_and_enable_totp(
    body: TotpCodeIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.totp_secret_enc:
        raise AppError(400, "TOTP_NOT_INITIALIZED", "Start 2FA setup first.")
    secret = decrypt_text(current_user.totp_secret_enc)
    if not verify_totp_code(secret, body.code):
        raise AppError(400, "INVALID_TOTP", "Verification code is invalid.")
    current_user.totp_enabled = True
    db.commit()
    return {"totp_enabled": True}


@router.post("/2fa/disable")
def disable_totp(
    body: TotpCodeIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.totp_enabled and current_user.totp_secret_enc:
        secret = decrypt_text(current_user.totp_secret_enc)
        if not verify_totp_code(secret, body.code):
            raise AppError(400, "INVALID_TOTP", "Verification code is invalid.")
    current_user.totp_enabled = False
    current_user.totp_secret_enc = None
    db.commit()
    return {"totp_enabled": False}
