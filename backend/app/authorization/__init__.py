"""Centralised Policy-Based Access Control (PBAC).

Usage from any service:

    from app.authorization import Action, authorize
    authorize(user, Action.PROJECT_UPDATE, project)

Rules are declared in ``policies.json``; the attribute conditions they reference
live in ``project_policies.py`` and ``task_policies.py``.
"""
from app.authorization.actions import Action
from app.authorization.authorization_errors import PermissionDenied, PolicyViolation
from app.authorization.policy_engine import Decision, authorize, evaluate, permissions, policy_engine

__all__ = ["Action", "authorize", "evaluate", "permissions", "policy_engine", "Decision", "PermissionDenied", "PolicyViolation"]
