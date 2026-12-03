from fastapi import APIRouter, Query
from sqlalchemy import or_, select

from app.core.deps import CurrentUser, DbSession
from app.models import User
from app.schemas.common import ApiResponse, UserBrief, ok

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("/search", response_model=ApiResponse[list[UserBrief]],
            summary="Find registered users by name or email (for adding project members)")
def search_users(user: CurrentUser, db: DbSession, q: str = Query(..., min_length=2, max_length=100)):
    term = f"%{q.strip()}%"
    users = db.scalars(
        select(User).where(or_(User.email.ilike(term), User.name.ilike(term))).order_by(User.name).limit(8)
    ).all()
    return ok([UserBrief.model_validate(u) for u in users])
