import hashlib
from fastapi import APIRouter, Depends, Response
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import AppError
from app.core.security import hash_password, utcnow, verify_password
from app.db.session import get_db
from app.models.billing import Payment, Subscription
from app.models.user import User
from app.schemas.auth import ChangePasswordIn, DeleteAccountIn, UpdateProfileIn, UserOut

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def read_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserOut)
def update_me(
    body: UpdateProfileIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.full_name = body.full_name.strip()
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/me/change-password")
def change_password(
    body: ChangePasswordIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(body.current_password, current_user.password_hash):
        raise AppError(400, "INVALID_PASSWORD", "Current password is incorrect.")
    current_user.password_hash = hash_password(body.new_password)
    db.commit()
    return {"message": "Password updated successfully."}


@router.delete("/me", status_code=204)
def delete_my_account(
    body: DeleteAccountIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-23 & FR-40: Verify password, cancel subscriptions, anonymize legal payment records, delete all user data."""
    if not verify_password(body.password, current_user.password_hash):
        raise AppError(400, "INVALID_PASSWORD", "Password confirmation failed.")

    now = utcnow()
    # Cancel active subscriptions and anonymize payment records (FR-40)
    db.execute(
        update(Subscription)
        .where(Subscription.user_id == current_user.id, Subscription.status.in_(("active", "past_due")))
        .values(status="canceled", cancel_at_period_end=False, canceled_at=now)
    )
    anon_ref = hashlib.sha256(str(current_user.id).encode("utf-8")).hexdigest()[:24]
    db.execute(
        update(Payment)
        .where(Payment.user_id == current_user.id)
        .values(user_id=None, anonymized_user_ref=anon_ref, proof_file_enc=None)
    )

    # Cascade delete user (removes tokens, photos, resumes, sections, job_descriptions, analyses, rewrites, usage)
    db.execute(delete(User).where(User.id == current_user.id))
    db.commit()
    response.delete_cookie("refresh_token", path="/api/v1/auth")
    return Response(status_code=204)
