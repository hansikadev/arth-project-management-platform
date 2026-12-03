import logging
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import RevokedToken, User
from app.schemas.auth import LoginRequest, RegisterRequest

logger = logging.getLogger("app.auth")

# Used to keep login timing similar whether or not the email exists.
_DUMMY_HASH = hash_password("timing-equaliser-0")


def register(db: Session, data: RegisterRequest) -> User:
    if db.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise ConflictError("An account with this email already exists.", code="email_taken")
    user = User(name=data.name, email=data.email, password_hash=hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info("Registered user id=%s", user.id)
    return user


def login(db: Session, data: LoginRequest) -> tuple[User, str, datetime]:
    user = db.scalar(select(User).where(User.email == data.email))
    if user is None:
        verify_password(data.password, _DUMMY_HASH)
        raise AuthenticationError("Invalid email or password.", code="invalid_credentials")
    if not verify_password(data.password, user.password_hash):
        raise AuthenticationError("Invalid email or password.", code="invalid_credentials")
    token, expires_at = create_access_token(user.id)
    logger.info("User id=%s logged in", user.id)
    return user, token, expires_at


def logout(db: Session, payload: dict) -> None:
    """Server-side invalidation: put the token's jti on the deny-list until it would expire."""
    jti = payload["jti"]
    expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    if db.get(RevokedToken, jti) is None:
        db.add(RevokedToken(jti=jti, expires_at=expires_at))
    # Housekeeping: drop deny-list entries for tokens that have expired anyway.
    db.execute(delete(RevokedToken).where(RevokedToken.expires_at < datetime.now(timezone.utc)))
    db.commit()


def is_token_revoked(db: Session, jti: str) -> bool:
    return db.get(RevokedToken, jti) is not None
