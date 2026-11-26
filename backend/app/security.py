"""Passwords and login sessions.

A login sets a signed, http-only cookie. Nothing readable by page scripts, nothing to store in the
browser. On AWS set COOKIE_SECURE=true so the cookie only travels over HTTPS.
"""
import datetime as dt

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_db
from .models import User

COOKIE = "mg_session"
_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def set_session(response: Response, user: User) -> None:
    s = get_settings()
    now = dt.datetime.now(dt.timezone.utc)
    token = jwt.encode({"sub": str(user.id), "iat": now, "exp": now + dt.timedelta(hours=s.session_hours)}, s.secret_key, algorithm="HS256")
    response.set_cookie(COOKIE, token, max_age=s.session_hours * 3600, httponly=True, secure=s.cookie_secure, samesite="lax", path="/")


def clear_session(response: Response) -> None:
    response.delete_cookie(COOKIE, path="/")


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Dependency for every protected endpoint."""
    unauthorised = HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in to continue.")
    token = request.cookies.get(COOKIE)
    if not token:
        raise unauthorised
    try:
        payload = jwt.decode(token, get_settings().secret_key, algorithms=["HS256"])
        user = db.get(User, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorised from None
    if not user or not user.is_active:
        raise unauthorised
    return user
