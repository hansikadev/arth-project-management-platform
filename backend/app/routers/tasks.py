from typing import Annotated

from fastapi import APIRouter, Query

from app.core.deps import CurrentUser, DbSession
from app.models import TaskPriority, TaskStatus
from app.schemas.common import ApiResponse, Page, ok
from app.schemas.task import TaskOut, TaskPatch, TaskPut
from app.services import task_service
from app.services.task_service import TaskFilters

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])


@router.get("", response_model=ApiResponse[Page[TaskOut]],
            summary="Search, filter and paginate tasks across all your projects")
def list_tasks(
    user: CurrentUser,
    db: DbSession,
    search: Annotated[str | None, Query(max_length=100, description="Matches title or description")] = None,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    project_id: int | None = Query(None, ge=1),
    assignee: str | None = Query(None, description="'me', 'unassigned' or a user id"),
    sort: str = Query("newest", pattern="^(newest|oldest|updated|due_date|priority|title)$"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
):
    filters = TaskFilters(search=search, status=status, priority=priority, project_id=project_id,
                          assignee=assignee, page=page, limit=limit, sort=sort)
    return ok(task_service.list_tasks(db, user, filters))


@router.get("/{task_id}", response_model=ApiResponse[TaskOut], summary="Get a task")
def get_task(task_id: int, user: CurrentUser, db: DbSession):
    task = task_service.get_task_or_404(db, task_id)
    return ok(task_service.get_task(db, user, task))


@router.put("/{task_id}", response_model=ApiResponse[TaskOut], summary="Replace a task's editable fields (creator or assignee)")
def replace_task(task_id: int, data: TaskPut, user: CurrentUser, db: DbSession):
    task = task_service.get_task_or_404(db, task_id)
    return ok(task_service.update_task(db, user, task, data.model_dump()), "Task updated.")


@router.patch("/{task_id}", response_model=ApiResponse[TaskOut], summary="Partially update a task (creator or assignee)")
def patch_task(task_id: int, data: TaskPatch, user: CurrentUser, db: DbSession):
    task = task_service.get_task_or_404(db, task_id)
    return ok(task_service.update_task(db, user, task, data.model_dump(exclude_unset=True)), "Task updated.")


@router.delete("/{task_id}", response_model=ApiResponse[None],
               summary="Delete a task (project owner, Todo tasks only)")
def delete_task(task_id: int, user: CurrentUser, db: DbSession):
    task = task_service.get_task_or_404(db, task_id)
    task_service.delete_task(db, user, task)
    return ok(None, "Task deleted.")
