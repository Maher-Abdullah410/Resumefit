"""Password hashing (bcrypt), JWT access tokens, opaque refresh/reset tokens, and TOTP 2FA."""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
import pyotp

from app.core.config import get_settings


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(dt: datetime) -> datetime:
    """Treat naive datetimes as UTC so comparisons never raise."""
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


# ---------- passwords ----------
def hash_password(plain: str) -> str:
    rounds = get_settings().bcrypt_rounds
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=rounds)).decode("ascii")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("ascii"))
    except ValueError:
        return False


# A real bcrypt hash of a random value. Login verifies against it when the email is unknown,
# so response time does not reveal whether an account exists.
DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


# ---------- access tokens (JWT) ----------
class TokenError(Exception):
    pass


def create_access_token(user_id: uuid.UUID, role: str = "user") -> tuple[str, int]:
    s = get_settings()
    now = utcnow()
    expires = now + timedelta(minutes=s.access_token_minutes)
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int(expires.timestamp()),
    }
    return jwt.encode(payload, s.jwt_secret, algorithm=s.jwt_algorithm), s.access_token_minutes * 60


def decode_access_token(token: str) -> uuid.UUID:
    s = get_settings()
    try:
        payload = jwt.decode(
            token,
            s.jwt_secret,
            algorithms=[s.jwt_algorithm],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenError("invalid or expired token") from exc
    if payload.get("type") != "access":
        raise TokenError("wrong token type")
    try:
        return uuid.UUID(payload["sub"])
    except ValueError as exc:
        raise TokenError("bad subject") from exc


# ---------- opaque tokens (refresh & password reset, stored hashed) ----------
def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def new_reset_token() -> str:
    return secrets.token_urlsafe(36)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# ---------- TOTP 2FA ----------
def generate_totp_secret() -> str:
    return pyotp.random_base32()


def get_totp_uri(email: str, secret: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name="ResumeFit")


def verify_totp_code(secret: str, code: str) -> bool:
    cleaned = (code or "").strip().replace(" ", "")
    if not cleaned.isdigit() or len(cleaned) != 6:
        return False
    return pyotp.TOTP(secret).verify(cleaned, valid_window=1)
