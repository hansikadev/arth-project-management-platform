"""Reusable FastAPI dependencies: database session and the authenticated user."""
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError
from app.core.security import decode_access_token
from app.database.connection import get_db
from app.models import User
from app.services import auth_service

bearer_scheme = HTTPBearer(auto_error=False, description="Paste the access_token returned by /api/auth/login")

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    request: Request,
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise AuthenticationError("Authentication required.", code="authentication_required")

    payload = decode_access_token(credentials.credentials)  # checks signature, expiry, issuer
    if auth_service.is_token_revoked(db, payload["jti"]):
        raise AuthenticationError("This session has been logged out. Please log in again.", code="token_revoked")

    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError) as exc:
        raise AuthenticationError("Invalid authentication token.", code="token_invalid") from exc

    user = db.get(User, user_id)
    if user is None:
        raise AuthenticationError("The account for this token no longer exists.", code="user_not_found")

    request.state.token_payload = payload
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
