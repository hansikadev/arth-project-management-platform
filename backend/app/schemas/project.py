from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.schemas.common import UserBrief


def _clean_project_name(value: str) -> str:
    value = " ".join(value.split())
    if len(value) < 3:
        raise ValueError("Project name must be at least 3 characters long")
    return value


def _clean_description(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


class ProjectCreate(BaseModel):
    name: str = Field(..., max_length=120, examples=["Website Relaunch"])
    description: str | None = Field(None, max_length=2000, examples=["Rebuild the marketing site"])

    _name = field_validator("name")(_clean_project_name)
    _desc = field_validator("description")(_clean_description)


class ProjectUpdate(ProjectCreate):
    pass


class ProjectPermissions(BaseModel):
    can_update: bool
    can_delete: bool
    can_manage_members: bool
    can_create_tasks: bool


class TaskSummary(BaseModel):
    todo: int = 0
    in_progress: int = 0
    completed: int = 0


class ProjectOut(BaseModel):
    id: int
    name: str
    description: str | None
    owner: UserBrief
    member_count: int
    task_count: int
    open_task_count: int
    is_owner: bool
    created_at: datetime
    updated_at: datetime


class MemberOut(BaseModel):
    user: UserBrief
    joined_at: datetime
    is_owner: bool


class ProjectDetail(ProjectOut):
    members: list[MemberOut]
    task_summary: TaskSummary
    permissions: ProjectPermissions


class MemberAdd(BaseModel):
    email: EmailStr | None = Field(None, examples=["teammate@example.com"])
    user_id: int | None = Field(None, gt=0)

    @model_validator(mode="after")
    def one_identifier(self):
        if not self.email and not self.user_id:
            raise ValueError("Provide the email or user_id of the user to add")
        if self.email:
            self.email = self.email.lower()
        return self


class MemberRemoved(BaseModel):
    user_id: int
    unassigned_task_count: int
