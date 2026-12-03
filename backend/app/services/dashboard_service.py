from datetime import date

from sqlalchemy import case, distinct, func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Project, ProjectMember, Task, TaskPriority, TaskStatus, User
from app.schemas.dashboard import DashboardStats
from app.services.project_service import accessible_projects_query, project_counts
from app.services.serializers import project_out, task_out
from app.services.task_service import TASK_LOAD_OPTIONS, visible_tasks_query


def get_stats(db: Session, user: User) -> DashboardStats:
    """All figures are scoped to projects the user is a member of (project visibility policy).

    Definitions:
      * Active project  = an accessible project with at least one task that is not Completed.
      * Pending task    = a task whose status is not Completed (Todo + In Progress).
    """
    member_projects = select(ProjectMember.project_id).where(ProjectMember.user_id == user.id).scalar_subquery()

    total_projects = db.scalar(select(func.count()).select_from(accessible_projects_query(user).subquery())) or 0
    owned_projects = db.scalar(select(func.count()).select_from(Project).where(Project.owner_id == user.id)) or 0
    active_projects = db.scalar(
        select(func.count(distinct(Task.project_id))).where(
            Task.project_id.in_(member_projects), Task.status != TaskStatus.COMPLETED
        )
    ) or 0

    is_open = Task.status != TaskStatus.COMPLETED
    row = db.execute(
        select(
            func.count(),
            func.count(case((Task.status == TaskStatus.COMPLETED, 1))),
            func.count(case((Task.status == TaskStatus.TODO, 1))),
            func.count(case((Task.status == TaskStatus.IN_PROGRESS, 1))),
            func.count(case((is_open & (Task.assignee_id == user.id), 1))),
            func.count(case((is_open & (Task.due_date < date.today()), 1))),
        ).where(Task.project_id.in_(member_projects))
    ).one()
    total, completed, todo, in_progress, my_open, overdue = row

    by_priority = {p.value: 0 for p in TaskPriority}
    for priority, n in db.execute(
        select(Task.priority, func.count()).where(Task.project_id.in_(member_projects), is_open).group_by(Task.priority)
    ):
        by_priority[priority.value] = n

    recent_projects = db.scalars(
        accessible_projects_query(user).options(joinedload(Project.owner)).order_by(Project.updated_at.desc()).limit(5)
    ).unique().all()
    counts = project_counts(db, [p.id for p in recent_projects])
    recent_tasks = db.scalars(
        visible_tasks_query(user).options(*TASK_LOAD_OPTIONS).order_by(Task.updated_at.desc(), Task.id.desc()).limit(6)
    ).unique().all()

    return DashboardStats(
        total_projects=total_projects,
        active_projects=active_projects,
        owned_projects=owned_projects,
        total_tasks=total,
        completed_tasks=completed,
        pending_tasks=total - completed,
        todo_tasks=todo,
        in_progress_tasks=in_progress,
        my_open_tasks=my_open,
        overdue_tasks=overdue,
        completion_rate=round(completed / total * 100, 1) if total else 0.0,
        tasks_by_priority=by_priority,
        recent_projects=[project_out(p, user, counts[p.id]) for p in recent_projects],
        recent_tasks=[task_out(t, user) for t in recent_tasks],
    )
