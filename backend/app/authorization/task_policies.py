"""Task-level attribute conditions (creator, assignee, status, completeness).

Mandatory policies built from these (see policies.json):
  5. Task update      -> task:update   = member AND (creator OR assignee)
  6. Task delete      -> task:delete   = project owner AND status == Todo
  7. Task completion  -> task:complete = has assignee AND required information present
"""
from app.authorization.conditions import condition
from app.authorization.context import PolicyContext
from app.models.enums import TaskStatus

# What "all required task information" means for completion (documented in the README).
REQUIRED_FOR_COMPLETION = {
    "title": "a title",
    "description": "a description",
    "priority": "a priority",
    "due_date": "a due date",
}


def _is_blank(value) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def missing_required_fields(task) -> list[str]:
    return [field for field in REQUIRED_FOR_COMPLETION if _is_blank(getattr(task, field, None))]


@condition("is_task_creator", "Only the task creator can perform this action.")
def is_task_creator(ctx: PolicyContext) -> bool:
    return ctx.resource.created_by == ctx.user.id


@condition("is_task_assignee", "Only the task assignee can perform this action.")
def is_task_assignee(ctx: PolicyContext) -> bool:
    return ctx.resource.assignee_id is not None and ctx.resource.assignee_id == ctx.user.id


@condition("task_is_todo", "Only tasks in the Todo column can be deleted.")
def task_is_todo(ctx: PolicyContext) -> bool:
    return ctx.resource.status == TaskStatus.TODO


@condition("task_has_assignee", "A task must have an assignee before it can be marked Completed.")
def task_has_assignee(ctx: PolicyContext) -> bool:
    return ctx.resource.assignee_id is not None


def _missing_message(ctx: PolicyContext) -> str:
    missing = [REQUIRED_FOR_COMPLETION[f] for f in missing_required_fields(ctx.resource)]
    return "A task needs " + ", ".join(missing) + " before it can be marked Completed."


@condition("task_has_required_fields", _missing_message)
def task_has_required_fields(ctx: PolicyContext) -> bool:
    return not missing_required_fields(ctx.resource)
