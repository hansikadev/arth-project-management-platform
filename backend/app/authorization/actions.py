import enum


class Action(str, enum.Enum):
    """Every protected operation in the system. Values are the keys used in policies.json."""

    PROJECT_VIEW = "project:view"
    PROJECT_UPDATE = "project:update"
    PROJECT_DELETE = "project:delete"
    PROJECT_ADD_MEMBER = "project:add_member"
    PROJECT_REMOVE_MEMBER = "project:remove_member"

    TASK_CREATE = "task:create"  # resource: the target Project
    TASK_VIEW = "task:view"
    TASK_UPDATE = "task:update"
    TASK_DELETE = "task:delete"
    TASK_COMPLETE = "task:complete"  # resource: the task's proposed (post-update) state
