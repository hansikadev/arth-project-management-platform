"""The evaluation context handed to every policy condition, plus shared lookups."""
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, object_session

from app.models import Project, ProjectMember, User

MEMBERSHIP_CACHE_KEY = "pbac_membership_cache"


@dataclass
class PolicyContext:
    user: User
    action: str
    resource: Any
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def project(self) -> Project:
        """The project a resource belongs to (the resource itself, or task.project)."""
        if isinstance(self.resource, Project):
            return self.resource
        return self.resource.project

    @property
    def session(self) -> Session | None:
        return object_session(self.user) or object_session(self.project)


def is_member(session: Session | None, user_id: int, project_id: int) -> bool:
    """Membership lookup, memoised for the lifetime of the DB session (one request)."""
    if session is None:
        return False
    cache: dict = session.info.setdefault(MEMBERSHIP_CACHE_KEY, {})
    key = (user_id, project_id)
    if key not in cache:
        cache[key] = session.scalar(
            select(ProjectMember.id).where(ProjectMember.user_id == user_id, ProjectMember.project_id == project_id)
        ) is not None
    return cache[key]


def invalidate_membership_cache(session: Session, project_id: int | None = None) -> None:
    cache: dict = session.info.get(MEMBERSHIP_CACHE_KEY, {})
    for key in [k for k in cache if project_id is None or k[1] == project_id]:
        cache.pop(key, None)
