"""Project-level attribute conditions (membership, ownership, membership management).

Mandatory policies built from these (see policies.json):
  1. Project visibility   -> project:view    = is_project_member
  2. Project update       -> project:update  = is_project_owner
  3. Project delete       -> project:delete  = is_project_owner
  4. Task creation        -> task:create     = is_project_member
"""
from app.authorization.conditions import condition
from app.authorization.context import PolicyContext, is_member


@condition("is_project_member", "You are not a member of this project.")
def is_project_member(ctx: PolicyContext) -> bool:
    return is_member(ctx.session, ctx.user.id, ctx.project.id)


@condition("is_project_owner", "Only the project owner can perform this action.")
def is_project_owner(ctx: PolicyContext) -> bool:
    return ctx.project.owner_id == ctx.user.id


@condition("target_is_not_owner", "The project owner cannot be removed from their own project.")
def target_is_not_owner(ctx: PolicyContext) -> bool:
    return ctx.extra.get("target_user_id") != ctx.project.owner_id


@condition("target_is_self", "You can only remove yourself from a project you do not own.")
def target_is_self(ctx: PolicyContext) -> bool:
    return ctx.extra.get("target_user_id") == ctx.user.id
