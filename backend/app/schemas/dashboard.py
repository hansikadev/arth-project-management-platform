from pydantic import BaseModel

from app.schemas.project import ProjectOut
from app.schemas.task import TaskOut


class DashboardStats(BaseModel):
    total_projects: int
    active_projects: int
    owned_projects: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    todo_tasks: int
    in_progress_tasks: int
    my_open_tasks: int
    overdue_tasks: int
    completion_rate: float
    tasks_by_priority: dict[str, int]
    recent_projects: list[ProjectOut]
    recent_tasks: list[TaskOut]
