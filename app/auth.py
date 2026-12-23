import os
import secrets
import time
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .schemas import Login, Token

key = os.environ["JWT_SECRET"]
password = os.environ["API_PASSWORD"]
if len(key) < 32 or not password:
    raise RuntimeError("Set JWT_SECRET (32+ characters) and API_PASSWORD")


def unauthorized():
    return HTTPException(
        401, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"}
    )


def issue(login: Login):
    if login.username != "admin" or not secrets.compare_digest(
        login.password.get_secret_value().encode(), password.encode()
    ):
        raise unauthorized()
    return Token(
        access_token=jwt.encode(
            {"sub": "admin", "exp": int(time.time()) + 3600}, key, algorithm="HS256"
        )
    )


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        HTTPBearer(auto_error=False)
    ),
):
    if not credentials:
        raise unauthorized()
    try:
        return jwt.decode(
            credentials.credentials,
            key,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )["sub"]
    except (jwt.InvalidTokenError, TypeError):
        raise unauthorized()
