from app.core.exceptions import AuthorizationError, BusinessRuleError


class PermissionDenied(AuthorizationError):
    """HTTP 403: the policy denies this user the action on this resource."""

    code = "permission_denied"


class PolicyViolation(BusinessRuleError):
    """HTTP 422: the user may act, but the resource is not in a state that allows it
    (used by the task completion policy so the UI can show *what* is missing)."""

    code = "policy_violation"
