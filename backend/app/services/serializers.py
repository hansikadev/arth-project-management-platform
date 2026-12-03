"""Turn ORM objects into response schemas, attaching PBAC-derived permissions."""
from datetime import date

from app.authorization import Action, evaluate
from app.models import Project, Task, TaskStatus, User
from app.schemas.common import UserBrief
from app.schemas.project import ProjectOut
from app.schemas.task import ProjectRef, TaskOut, TaskPermissions


def user_brief(user: User | None) -> UserBrief | None:
    return UserBrief.model_validate(user) if user is not None else None


def task_out(task: Task, viewer: User) -> TaskOut:
    return TaskOut(
        id=task.id,
        key=f"ARTH-{task.id}",
        project=ProjectRef(id=task.project.id, name=task.project.name),
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        due_date=task.due_date,
        is_overdue=bool(task.due_date and task.due_date < date.today() and task.status != TaskStatus.COMPLETED),
        creator=user_brief(task.creator),
        assignee=user_brief(task.assignee),
        created_at=task.created_at,
        updated_at=task.updated_at,
        permissions=TaskPermissions(
            can_update=evaluate(viewer, Action.TASK_UPDATE, task).allowed,
            can_delete=evaluate(viewer, Action.TASK_DELETE, task).allowed,
        ),
    )


def project_out(project: Project, viewer: User, counts: dict | None = None) -> ProjectOut:
    counts = counts or {}
    return ProjectOut(
        id=project.id,
        name=project.name,
        description=project.description,
        owner=user_brief(project.owner),
        member_count=counts.get("member_count", 0),
        task_count=counts.get("task_count", 0),
        open_task_count=counts.get("open_task_count", 0),
        is_owner=project.owner_id == viewer.id,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )
