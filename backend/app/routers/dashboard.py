from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.schemas.common import ApiResponse, ok
from app.schemas.dashboard import DashboardStats
from app.services import dashboard_service

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=ApiResponse[DashboardStats], summary="Statistics for your accessible projects")
def stats(user: CurrentUser, db: DbSession):
    return ok(dashboard_service.get_stats(db, user))
