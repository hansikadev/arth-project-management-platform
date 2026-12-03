from fastapi import APIRouter, Request, status

from app.core.deps import CurrentUser, DbSession
from app.schemas.auth import LoginRequest, RegisterRequest, TokenData
from app.schemas.common import ApiResponse, UserOut, ok
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=ApiResponse[UserOut], status_code=status.HTTP_201_CREATED,
             summary="Register a new user")
def register(data: RegisterRequest, db: DbSession):
    user = auth_service.register(db, data)
    return ok(UserOut.model_validate(user), "Account created. You can now log in.")


@router.post("/login", response_model=ApiResponse[TokenData], summary="Log in and receive a JWT access token")
def login(data: LoginRequest, db: DbSession):
    user, token, expires_at = auth_service.login(db, data)
    return ok(TokenData(access_token=token, expires_at=expires_at, user=UserOut.model_validate(user)), "Logged in.")


@router.post("/logout", response_model=ApiResponse[None], summary="Revoke the current access token")
def logout(request: Request, user: CurrentUser, db: DbSession):
    auth_service.logout(db, request.state.token_payload)
    return ok(None, "Logged out.")


@router.get("/me", response_model=ApiResponse[UserOut], summary="Get the authenticated user")
def me(user: CurrentUser):
    return ok(UserOut.model_validate(user))
