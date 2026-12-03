import logging

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.authorization import Action, authorize
from app.authorization.context import invalidate_membership_cache
from app.core.exceptions import ConflictError, NotFoundError
from app.models import Project, ProjectMember, Task, TaskStatus, User
from app.schemas.project import MemberAdd, MemberOut, MemberRemoved
from app.services.serializers import user_brief

logger = logging.getLogger("app.members")


def add_member(db: Session, user: User, project: Project, data: MemberAdd) -> MemberOut:
    authorize(user, Action.PROJECT_ADD_MEMBER, project)
    if data.email:
        target = db.scalar(select(User).where(User.email == data.email))
    else:
        target = db.get(User, data.user_id)
    if target is None:
        raise NotFoundError("No registered user matches that email or id.", code="user_not_found")
    exists = db.scalar(select(ProjectMember.id).where(ProjectMember.project_id == project.id, ProjectMember.user_id == target.id))
    if exists is not None:
        raise ConflictError(f"{target.name} is already a member of this project.", code="already_member")
    member = ProjectMember(project_id=project.id, user_id=target.id)
    db.add(member)
    db.commit()
    db.refresh(member)
    invalidate_membership_cache(db, project.id)
    logger.info("User id=%s added user id=%s to project id=%s", user.id, target.id, project.id)
    return MemberOut(user=user_brief(target), joined_at=member.joined_at, is_owner=False)


def remove_member(db: Session, user: User, project: Project, target_user_id: int) -> MemberRemoved:
    authorize(user, Action.PROJECT_REMOVE_MEMBER, project, target_user_id=target_user_id)
    membership = db.scalar(
        select(ProjectMember).where(ProjectMember.project_id == project.id, ProjectMember.user_id == target_user_id)
    )
    if membership is None:
        raise NotFoundError("That user is not a member of this project.", code="member_not_found")

    # Keep data consistent: a non-member cannot be responsible for open work in the project,
    # so their Todo / In Progress tasks return to the unassigned pool. Completed tasks keep
    # their assignee as a historical record.
    result = db.execute(
        update(Task)
        .where(Task.project_id == project.id, Task.assignee_id == target_user_id, Task.status != TaskStatus.COMPLETED)
        .values(assignee_id=None)
    )
    db.delete(membership)
    db.commit()
    invalidate_membership_cache(db, project.id)
    logger.info("User id=%s removed user id=%s from project id=%s (%s tasks unassigned)",
                user.id, target_user_id, project.id, result.rowcount)
    return MemberRemoved(user_id=target_user_id, unassigned_task_count=result.rowcount or 0)
