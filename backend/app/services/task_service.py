import logging
import math
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.authorization import Action, authorize
from app.authorization.context import is_member
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models import Project, ProjectMember, Task, TaskPriority, TaskStatus, User
from app.schemas.common import Page
from app.schemas.task import TaskCreate, TaskOut
from app.services.serializers import task_out

logger = logging.getLogger("app.tasks")

TASK_LOAD_OPTIONS = (joinedload(Task.project), joinedload(Task.creator), joinedload(Task.assignee))

SORTS = {
    "newest": (Task.created_at.desc(),),
    "oldest": (Task.created_at.asc(),),
    "updated": (Task.updated_at.desc(),),
    "due_date": (Task.due_date.asc().nulls_last(), Task.created_at.desc()),
    "priority": (
        case((Task.priority == TaskPriority.HIGH, 0), (Task.priority == TaskPriority.MEDIUM, 1), else_=2),
        Task.created_at.desc(),
    ),
    "title": (Task.title.asc(),),
}


@dataclass
class TaskFilters:
    search: str | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    project_id: int | None = None
    assignee: str | None = None  # "me", "unassigned" or a user id
    page: int = 1
    limit: int = 10
    sort: str = "newest"


@dataclass
class TaskState:
    """The state a task *would* have after an update; used to evaluate the completion policy
    before anything is written."""

    id: int
    project: Project
    created_by: int
    title: str | None
    description: str | None
    assignee_id: int | None
    priority: TaskPriority | None
    status: TaskStatus
    due_date: date | None


def get_task_or_404(db: Session, task_id: int) -> Task:
    task = db.scalar(select(Task).options(*TASK_LOAD_OPTIONS).where(Task.id == task_id))
    if task is None:
        raise NotFoundError("Task not found.", code="task_not_found")
    return task


def _ensure_assignee_is_member(db: Session, project: Project, assignee_id: int | None) -> None:
    if assignee_id is None:
        return
    if db.get(User, assignee_id) is None:
        raise NotFoundError("The selected assignee does not exist.", code="assignee_not_found")
    if not is_member(db, assignee_id, project.id):
        raise BusinessRuleError("Tasks can only be assigned to members of the project.", code="assignee_not_member")


def create_task(db: Session, user: User, project: Project, data: TaskCreate) -> TaskOut:
    authorize(user, Action.TASK_CREATE, project)
    _ensure_assignee_is_member(db, project, data.assignee_id)
    task = Task(
        project_id=project.id,
        title=data.title,
        description=data.description,
        assignee_id=data.assignee_id,
        priority=data.priority,
        status=TaskStatus.TODO,  # every task starts in Todo
        due_date=data.due_date,
        created_by=user.id,
    )
    db.add(task)
    project.updated_at = datetime.now(timezone.utc)  # surfaces the project in 'recent projects'
    db.commit()
    logger.info("User id=%s created task id=%s in project id=%s", user.id, task.id, project.id)
    return task_out(get_task_or_404(db, task.id), user)


def get_task(db: Session, user: User, task: Task) -> TaskOut:
    authorize(user, Action.TASK_VIEW, task)
    return task_out(task, user)


def update_task(db: Session, user: User, task: Task, changes: dict[str, Any]) -> TaskOut:
    authorize(user, Action.TASK_UPDATE, task)

    if "title" in changes and changes["title"] is None:
        raise BusinessRuleError("Title cannot be empty.", code="validation_error")
    if "assignee_id" in changes and changes["assignee_id"] != task.assignee_id:
        _ensure_assignee_is_member(db, task.project, changes["assignee_id"])
    if "due_date" in changes and changes["due_date"] != task.due_date:
        if changes["due_date"] is not None and changes["due_date"] < date.today():
            raise BusinessRuleError("Due date cannot be in the past.", code="validation_error")

    proposed = TaskState(
        id=task.id, project=task.project, created_by=task.created_by,
        **{f: changes.get(f, getattr(task, f)) for f in ("title", "description", "assignee_id", "priority", "status", "due_date")},
    )
    # Completion policy: evaluated on the resulting state whenever a task is (or stays) Completed,
    # so e.g. clearing the assignee of a completed task is rejected too.
    if proposed.status == TaskStatus.COMPLETED:
        authorize(user, Action.TASK_COMPLETE, proposed)

    old_status = task.status
    for field, value in changes.items():
        setattr(task, field, value)
    db.commit()
    if old_status != task.status:
        logger.info("Task id=%s moved %s -> %s by user id=%s", task.id, old_status.value, task.status.value, user.id)
    db.expire(task)
    return task_out(get_task_or_404(db, task.id), user)


def delete_task(db: Session, user: User, task: Task) -> None:
    authorize(user, Action.TASK_DELETE, task)
    db.delete(task)
    db.commit()
    logger.info("User id=%s deleted task id=%s", user.id, task.id)


def visible_tasks_query(user: User):
    """Tasks in projects the user is a member of — search/filters can never widen this."""
    return select(Task).join(
        ProjectMember, (ProjectMember.project_id == Task.project_id) & (ProjectMember.user_id == user.id)
    )


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_tasks(db: Session, user: User, f: TaskFilters) -> Page[TaskOut]:
    query = visible_tasks_query(user)
    if f.search and f.search.strip():
        term = f"%{_escape_like(f.search.strip())}%"
        query = query.where(or_(Task.title.ilike(term, escape="\\"), Task.description.ilike(term, escape="\\")))
    if f.status:
        query = query.where(Task.status == f.status)
    if f.priority:
        query = query.where(Task.priority == f.priority)
    if f.project_id:
        query = query.where(Task.project_id == f.project_id)
    if f.assignee == "me":
        query = query.where(Task.assignee_id == user.id)
    elif f.assignee == "unassigned":
        query = query.where(Task.assignee_id.is_(None))
    elif f.assignee:
        try:
            query = query.where(Task.assignee_id == int(f.assignee))
        except ValueError as exc:
            raise BusinessRuleError("assignee must be 'me', 'unassigned' or a user id.", code="validation_error") from exc

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(
        query.options(*TASK_LOAD_OPTIONS).order_by(*SORTS.get(f.sort, SORTS["newest"]), Task.id.desc())
        .offset((f.page - 1) * f.limit).limit(f.limit)
    ).unique().all()
    return Page[TaskOut](
        items=[task_out(t, user) for t in rows],
        page=f.page,
        limit=f.limit,
        total=total,
        total_pages=max(1, math.ceil(total / f.limit)) if total else 0,
    )
