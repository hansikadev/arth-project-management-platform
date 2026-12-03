from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.authorization import Action, authorize
from app.core.deps import CurrentUser, DbSession
from app.models import TaskPriority, TaskStatus
from app.schemas.common import ApiResponse, Page, ok
from app.schemas.project import MemberAdd, MemberOut, MemberRemoved, ProjectCreate, ProjectDetail, ProjectOut, ProjectUpdate
from app.schemas.task import TaskCreate, TaskOut
from app.services import membership_service, project_service, task_service
from app.services.task_service import TaskFilters

router = APIRouter(prefix="/api/projects", tags=["Projects"])


@router.post("", response_model=ApiResponse[ProjectOut], status_code=status.HTTP_201_CREATED, summary="Create a project")
def create_project(data: ProjectCreate, user: CurrentUser, db: DbSession):
    return ok(project_service.create_project(db, user, data), "Project created.")


@router.get("", response_model=ApiResponse[list[ProjectOut]], summary="List projects you are a member of")
def list_projects(user: CurrentUser, db: DbSession, search: str | None = Query(None, max_length=100)):
    return ok(project_service.list_projects(db, user, search))


@router.get("/{project_id}", response_model=ApiResponse[ProjectDetail], summary="Get a project (members only)")
def get_project(project_id: int, user: CurrentUser, db: DbSession):
    project = project_service.get_project_or_404(db, project_id)
    return ok(project_service.project_detail(db, user, project))


@router.put("/{project_id}", response_model=ApiResponse[ProjectOut], summary="Update a project (owner only)")
def update_project(project_id: int, data: ProjectUpdate, user: CurrentUser, db: DbSession):
    project = project_service.get_project_or_404(db, project_id)
    return ok(project_service.update_project(db, user, project, data), "Project updated.")


@router.delete("/{project_id}", response_model=ApiResponse[None], summary="Delete a project (owner only)")
def delete_project(project_id: int, user: CurrentUser, db: DbSession):
    project = project_service.get_project_or_404(db, project_id)
    project_service.delete_project(db, user, project)
    return ok(None, "Project deleted.")


# ---- Membership -------------------------------------------------------------------------
@router.get("/{project_id}/members", response_model=ApiResponse[list[MemberOut]], summary="List project members")
def list_members(project_id: int, user: CurrentUser, db: DbSession):
    project = project_service.get_project_or_404(db, project_id)
    return ok(project_service.list_members(db, user, project))


@router.post("/{project_id}/members", response_model=ApiResponse[MemberOut], status_code=status.HTTP_201_CREATED,
             summary="Add a registered user to the project (owner only)")
def add_member(project_id: int, data: MemberAdd, user: CurrentUser, db: DbSession):
    project = project_service.get_project_or_404(db, project_id)
    return ok(membership_service.add_member(db, user, project, data), "Member added.")


@router.delete("/{project_id}/members/{user_id}", response_model=ApiResponse[MemberRemoved],
               summary="Remove a member (owner), or leave the project (yourself)")
def remove_member(project_id: int, user_id: int, user: CurrentUser, db: DbSession):
    project = project_service.get_project_or_404(db, project_id)
    return ok(membership_service.remove_member(db, user, project, user_id), "Member removed.")


# ---- Tasks within a project ---------------------------------------------------------------
@router.post("/{project_id}/tasks", response_model=ApiResponse[TaskOut], status_code=status.HTTP_201_CREATED,
             summary="Create a task in the project (members only)")
def create_task(project_id: int, data: TaskCreate, user: CurrentUser, db: DbSession):
    project = project_service.get_project_or_404(db, project_id)
    return ok(task_service.create_task(db, user, project, data), "Task created.")


@router.get("/{project_id}/tasks", response_model=ApiResponse[Page[TaskOut]],
            summary="List the project's tasks with search, filters and pagination")
def list_project_tasks(
    project_id: int,
    user: CurrentUser,
    db: DbSession,
    search: Annotated[str | None, Query(max_length=100)] = None,
    status_: Annotated[TaskStatus | None, Query(alias="status")] = None,
    priority: TaskPriority | None = None,
    assignee: str | None = Query(None, description="'me', 'unassigned' or a user id"),
    sort: str = Query("newest", pattern="^(newest|oldest|updated|due_date|priority|title)$"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
):
    project = project_service.get_project_or_404(db, project_id)
    authorize(user, Action.PROJECT_VIEW, project)
    filters = TaskFilters(search=search, status=status_, priority=priority, project_id=project.id,
                          assignee=assignee, page=page, limit=limit, sort=sort)
    return ok(task_service.list_tasks(db, user, filters))
