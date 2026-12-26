from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import TokenError, decode_access_token
from app.db.session import get_db
from app.models.user import User

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the authenticated user from the Bearer access token."""
    unauthorized = AppError(401, "UNAUTHORIZED", "Missing, invalid, or expired access token.")
    if creds is None or creds.scheme.lower() != "bearer":
        raise unauthorized
    try:
        user_id = decode_access_token(creds.credentials)
    except TokenError:
        raise unauthorized
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized
    if user.is_suspended:
        raise AppError(403, "ACCOUNT_SUSPENDED", "This account has been suspended by an administrator.")
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Enforce admin role on every /api/v1/admin endpoint (NFR-29 -> 403 for normal users)."""
    if current_user.role != "admin":
        raise AppError(403, "FORBIDDEN", "Administrator privileges are required for this action.")
    return current_user
