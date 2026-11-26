"""Sign in, sign out, who am I, change password."""
import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import User
from ..security import clear_session, current_user, hash_password, set_session, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    email: str
    password: str


class PasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=10, max_length=200)


def user_out(u: User) -> dict:
    return dict(id=u.id, email=u.email, display_name=u.display_name, member_id=u.member_id)


@router.post("/login")
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.email == body.email.strip().lower())).scalar_one_or_none()
    # the same message whether the email or the password is wrong, so the form does not reveal who has an account
    if not user or not user.is_active or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "That email and password do not match.")
    user.last_login_at = dt.datetime.now(dt.timezone.utc)
    db.commit()
    set_session(response, user)
    return user_out(user)


@router.post("/logout")
def logout(response: Response):
    clear_session(response)
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return user_out(user)


@router.post("/password")
def change_password(body: PasswordIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(400, "The current password is not right.")
    db.get(User, user.id).password_hash = hash_password(body.new_password)
    db.commit()
    return {"ok": True}
