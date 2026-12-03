"""The single entry point for every authorization decision: authorize(user, action, resource).

The engine loads declarative rules from policies.json. A rule is a tree of:
    "condition_name"                      -> a registered predicate
    {"all": [rule, ...], "message"?: str} -> every child must pass
                                             (add "collect": true to report every failure, not just the first)
    {"any": [rule, ...], "message"?: str} -> at least one child must pass
    {"not": rule, "message": str}         -> child must fail
Anything without a policy is denied (default deny).
"""
import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Importing these modules registers their conditions.
from app.authorization import project_policies, task_policies  # noqa: F401
from app.authorization.actions import Action
from app.authorization.authorization_errors import PermissionDenied, PolicyViolation
from app.authorization.conditions import CONDITIONS
from app.authorization.context import PolicyContext

logger = logging.getLogger("app.pbac")

DEFAULT_POLICY_FILE = Path(__file__).with_name("policies.json")


@dataclass
class Decision:
    allowed: bool
    action: str
    reasons: list[str] = field(default_factory=list)
    on_deny: str = "permission_denied"

    @property
    def message(self) -> str:
        return self.reasons[0] if self.reasons else "You are not allowed to perform this action."

    def __bool__(self) -> bool:
        return self.allowed


class PolicyEngine:
    def __init__(self, policy_file: Path = DEFAULT_POLICY_FILE):
        config = json.loads(Path(policy_file).read_text())
        self.default_effect = config.get("default_effect", "deny")
        self.policies: dict[str, dict] = config["policies"]
        self._validate()

    # -- configuration -----------------------------------------------------------------
    def _validate(self) -> None:
        """Fail fast at startup if policies.json references an unknown condition or action."""
        known_actions = {a.value for a in Action}
        for action, policy in self.policies.items():
            if action not in known_actions:
                raise ValueError(f"policies.json defines unknown action '{action}'")
            self._validate_node(policy["rule"], action)
        missing = known_actions - self.policies.keys()
        if missing:
            logger.warning("No PBAC policy for actions %s; they will be denied", sorted(missing))

    def _validate_node(self, node: Any, action: str) -> None:
        if isinstance(node, str):
            if node not in CONDITIONS:
                raise ValueError(f"Policy '{action}' references unknown condition '{node}'")
        elif isinstance(node, dict) and ("all" in node or "any" in node):
            for child in node.get("all", node.get("any")):
                self._validate_node(child, action)
        elif isinstance(node, dict) and "not" in node:
            self._validate_node(node["not"], action)
        else:
            raise ValueError(f"Policy '{action}' has an invalid rule node: {node!r}")

    # -- evaluation --------------------------------------------------------------------
    def _eval(self, node: Any, ctx: PolicyContext) -> tuple[bool, list[str]]:
        if isinstance(node, str):
            cond = CONDITIONS[node]
            ok = bool(cond.check(ctx))
            return ok, [] if ok else [cond.failure_message(ctx)]
        if "all" in node:
            failures: list[str] = []
            for child in node["all"]:
                ok, reasons = self._eval(child, ctx)
                if not ok:
                    if not node.get("collect"):  # default: short-circuit on the first failure
                        return False, [node["message"]] if "message" in node else reasons
                    failures.extend(reasons)
            if failures:
                return False, [node["message"]] if "message" in node else failures
            return True, []
        if "any" in node:
            collected: list[str] = []
            for child in node["any"]:
                ok, reasons = self._eval(child, ctx)
                if ok:
                    return True, []
                collected.extend(reasons)
            return False, [node["message"]] if "message" in node else collected
        ok, _ = self._eval(node["not"], ctx)
        return (not ok), ([] if not ok else [node["message"]])

    def evaluate(self, user, action: Action | str, resource: Any, **extra: Any) -> Decision:
        action_key = action.value if isinstance(action, Action) else action
        policy = self.policies.get(action_key)
        if policy is None:
            return Decision(False, action_key, ["No policy allows this action."])
        ctx = PolicyContext(user=user, action=action_key, resource=resource, extra=extra)
        allowed, reasons = self._eval(policy["rule"], ctx)
        return Decision(allowed, action_key, reasons, policy.get("on_deny", "permission_denied"))

    def authorize(self, user, action: Action | str, resource: Any, **extra: Any) -> Decision:
        decision = self.evaluate(user, action, resource, **extra)
        if decision.allowed:
            return decision
        logger.info(
            "PBAC deny user=%s action=%s resource=%s#%s reason=%s",
            getattr(user, "id", None), decision.action, type(resource).__name__,
            getattr(resource, "id", "-"), decision.message,
        )
        if decision.on_deny == "policy_violation":
            raise PolicyViolation(decision.message, details={"reasons": decision.reasons})
        raise PermissionDenied(decision.message)

    def permissions(self, user, resource: Any, actions: list[Action]) -> dict[str, bool]:
        """Allow/deny map the frontend uses to decide which controls to show."""
        return {a.value: self.evaluate(user, a, resource).allowed for a in actions}


policy_engine = PolicyEngine()
evaluate = policy_engine.evaluate
authorize = policy_engine.authorize
permissions = policy_engine.permissions
