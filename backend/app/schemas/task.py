from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.models.enums import TaskPriority, TaskStatus
from app.schemas.common import UserBrief


def _clean_title(value: str | None) -> str | None:
    if value is None:
        return None
    value = " ".join(value.split())
    if len(value) < 3:
        raise ValueError("Title must be at least 3 characters long")
    return value


def _clean_description(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


class TaskCreate(BaseModel):
    title: str = Field(..., max_length=200, examples=["Design the landing page"])
    description: str | None = Field(None, max_length=5000)
    assignee_id: int | None = Field(None, gt=0)
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: date | None = None

    _title = field_validator("title")(_clean_title)
    _desc = field_validator("description")(_clean_description)

    @field_validator("due_date")
    @classmethod
    def not_in_past(cls, value: date | None) -> date | None:
        if value is not None and value < date.today():
            raise ValueError("Due date cannot be in the past")
        return value


class TaskPatch(BaseModel):
    """Partial update: only fields present in the request body are changed."""

    title: str | None = Field(None, max_length=200)
    description: str | None = Field(None, max_length=5000)
    assignee_id: int | None = Field(None, gt=0)
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_date: date | None = None

    _title = field_validator("title")(_clean_title)
    _desc = field_validator("description")(_clean_description)

    @field_validator("priority", "status")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("Field cannot be null")
        return value


class TaskPut(BaseModel):
    """Full replacement of the editable task fields."""

    title: str = Field(..., max_length=200)
    description: str | None = Field(None, max_length=5000)
    assignee_id: int | None = Field(None, gt=0)
    priority: TaskPriority
    status: TaskStatus
    due_date: date | None = None

    _title = field_validator("title")(_clean_title)
    _desc = field_validator("description")(_clean_description)


class ProjectRef(BaseModel):
    id: int
    name: str


class TaskPermissions(BaseModel):
    can_update: bool
    can_delete: bool


class TaskOut(BaseModel):
    id: int
    key: str
    project: ProjectRef
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: date | None
    is_overdue: bool
    creator: UserBrief
    assignee: UserBrief | None
    created_at: datetime
    updated_at: datetime
    permissions: TaskPermissions
