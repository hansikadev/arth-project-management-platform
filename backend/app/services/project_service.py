import logging

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.authorization import Action, authorize, evaluate
from app.core.exceptions import NotFoundError
from app.models import Project, ProjectMember, Task, TaskStatus, User
from app.schemas.project import (
    MemberOut,
    ProjectCreate,
    ProjectDetail,
    ProjectOut,
    ProjectPermissions,
    ProjectUpdate,
    TaskSummary,
)
from app.services.serializers import project_out, user_brief

logger = logging.getLogger("app.projects")


def get_project_or_404(db: Session, project_id: int) -> Project:
    project = db.scalar(select(Project).options(joinedload(Project.owner)).where(Project.id == project_id))
    if project is None:
        raise NotFoundError("Project not found.", code="project_not_found")
    return project


def project_counts(db: Session, project_ids: list[int]) -> dict[int, dict]:
    """member/task/open-task counts for many projects in two queries."""
    if not project_ids:
        return {}
    result = {pid: {"member_count": 0, "task_count": 0, "open_task_count": 0} for pid in project_ids}
    for pid, n in db.execute(
        select(ProjectMember.project_id, func.count()).where(ProjectMember.project_id.in_(project_ids)).group_by(ProjectMember.project_id)
    ):
        result[pid]["member_count"] = n
    for pid, total, open_ in db.execute(
        select(Task.project_id, func.count(), func.count(case((Task.status != TaskStatus.COMPLETED, 1))))
        .where(Task.project_id.in_(project_ids))
        .group_by(Task.project_id)
    ):
        result[pid]["task_count"] = total
        result[pid]["open_task_count"] = open_
    return result


def accessible_projects_query(user: User):
    """Projects the user may see: exactly those with a membership row (policy: project:view)."""
    return select(Project).join(ProjectMember, ProjectMember.project_id == Project.id).where(ProjectMember.user_id == user.id)


def create_project(db: Session, user: User, data: ProjectCreate) -> ProjectOut:
    project = Project(name=data.name, description=data.description, owner_id=user.id)
    # The owner is stored as a regular member so every membership-based policy just works.
    project.members.append(ProjectMember(user_id=user.id))
    db.add(project)
    db.commit()
    project = get_project_or_404(db, project.id)
    logger.info("User id=%s created project id=%s", user.id, project.id)
    return project_out(project, user, project_counts(db, [project.id])[project.id])


def list_projects(db: Session, user: User, search: str | None = None) -> list[ProjectOut]:
    query = accessible_projects_query(user).options(joinedload(Project.owner)).order_by(Project.updated_at.desc())
    if search:
        term = f"%{search.strip()}%"
        query = query.where(or_(Project.name.ilike(term), Project.description.ilike(term)))
    projects = db.scalars(query).unique().all()
    counts = project_counts(db, [p.id for p in projects])
    return [project_out(p, user, counts[p.id]) for p in projects]


def project_detail(db: Session, user: User, project: Project) -> ProjectDetail:
    authorize(user, Action.PROJECT_VIEW, project)
    counts = project_counts(db, [project.id])[project.id]
    summary = TaskSummary()
    for status, n in db.execute(select(Task.status, func.count()).where(Task.project_id == project.id).group_by(Task.status)):
        setattr(summary, {"Todo": "todo", "In Progress": "in_progress", "Completed": "completed"}[status.value], n)
    base = project_out(project, user, counts)
    return ProjectDetail(
        **base.model_dump(),
        members=list_members(db, user, project, authorized=True),
        task_summary=summary,
        permissions=ProjectPermissions(
            can_update=evaluate(user, Action.PROJECT_UPDATE, project).allowed,
            can_delete=evaluate(user, Action.PROJECT_DELETE, project).allowed,
            can_manage_members=evaluate(user, Action.PROJECT_ADD_MEMBER, project).allowed,
            can_create_tasks=evaluate(user, Action.TASK_CREATE, project).allowed,
        ),
    )


def list_members(db: Session, user: User, project: Project, authorized: bool = False) -> list[MemberOut]:
    if not authorized:
        authorize(user, Action.PROJECT_VIEW, project)
    rows = db.scalars(
        select(ProjectMember).options(joinedload(ProjectMember.user)).where(ProjectMember.project_id == project.id)
        .order_by(ProjectMember.joined_at)
    ).all()
    return [MemberOut(user=user_brief(m.user), joined_at=m.joined_at, is_owner=m.user_id == project.owner_id) for m in rows]


def update_project(db: Session, user: User, project: Project, data: ProjectUpdate) -> ProjectOut:
    authorize(user, Action.PROJECT_UPDATE, project)
    project.name = data.name
    project.description = data.description
    db.commit()
    db.refresh(project)
    return project_out(project, user, project_counts(db, [project.id])[project.id])


def delete_project(db: Session, user: User, project: Project) -> None:
    authorize(user, Action.PROJECT_DELETE, project)
    # Memberships and tasks are removed with the project (ON DELETE CASCADE).
    db.delete(project)
    db.commit()
    logger.info("User id=%s deleted project id=%s", user.id, project.id)
