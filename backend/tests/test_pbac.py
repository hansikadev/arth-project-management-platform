"""PBAC: one test per row of the assignment's authorization scenario table (allow AND deny),
exercised end-to-end through the API, plus unit tests of the policy engine itself."""
import json
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from app.authorization import Action, policy_engine
from app.authorization.policy_engine import PolicyEngine
from app.models import TaskPriority, TaskStatus


# --- Project policies ---------------------------------------------------------------------
def test_project_member_views_project_allow(team):
    r = team["member"].get(f"/api/projects/{team['project']['id']}")
    assert r.status_code == 200


def test_non_member_views_project_deny(team):
    r = team["outsider"].get(f"/api/projects/{team['project']['id']}")
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "permission_denied"


def test_project_owner_updates_project_allow(team):
    r = team["owner"].put(f"/api/projects/{team['project']['id']}", {"name": "Apollo 11", "description": "Landing"})
    assert r.status_code == 200 and r.json()["data"]["name"] == "Apollo 11"


def test_project_member_updates_project_deny(team):
    r = team["member"].put(f"/api/projects/{team['project']['id']}", {"name": "Hijacked"})
    assert r.status_code == 403


def test_project_owner_deletes_project_allow(team):
    assert team["owner"].delete(f"/api/projects/{team['project']['id']}").status_code == 200


def test_non_owner_deletes_project_deny(team):
    assert team["member"].delete(f"/api/projects/{team['project']['id']}").status_code == 403
    assert team["outsider"].delete(f"/api/projects/{team['project']['id']}").status_code == 403


# --- Task creation --------------------------------------------------------------------------
def test_project_member_creates_task_allow(team):
    task = team["member"].create_task(team["project"]["id"])
    assert task["status"] == "Todo" and task["creator"]["id"] == team["member"].id


def test_non_member_creates_task_deny(team):
    r = team["outsider"].post(f"/api/projects/{team['project']['id']}/tasks", {"title": "Sneaky task"})
    assert r.status_code == 403


# --- Task update ----------------------------------------------------------------------------
def test_task_creator_updates_task_allow(team):
    task = team["member"].create_task(team["project"]["id"])
    r = team["member"].patch(f"/api/tasks/{task['id']}", {"title": "Updated by creator"})
    assert r.status_code == 200


def test_task_assignee_updates_task_allow(team, make_actor):
    pid = team["project"]["id"]
    task = team["owner"].create_task(pid, assignee_id=team["member"].id)
    r = team["member"].patch(f"/api/tasks/{task['id']}", {"status": "In Progress"})
    assert r.status_code == 200 and r.json()["data"]["status"] == "In Progress"


def test_unrelated_user_updates_task_deny(team, make_actor):
    pid = team["project"]["id"]
    bystander = make_actor("Bystander")
    team["owner"].add_member(pid, bystander)
    task = team["member"].create_task(pid)
    # A fellow member who neither created nor is assigned the task:
    assert bystander.patch(f"/api/tasks/{task['id']}", {"title": "Nope"}).status_code == 403
    # Even the project owner is not the creator/assignee here:
    assert team["owner"].patch(f"/api/tasks/{task['id']}", {"title": "Nope"}).status_code == 403
    # And a non-member is denied too:
    assert team["outsider"].patch(f"/api/tasks/{task['id']}", {"title": "Nope"}).status_code == 403


# --- Task delete ----------------------------------------------------------------------------
def test_project_owner_deletes_todo_task_allow(team):
    task = team["member"].create_task(team["project"]["id"])
    assert team["owner"].delete(f"/api/tasks/{task['id']}").status_code == 200
    assert team["owner"].get(f"/api/tasks/{task['id']}").status_code == 404


def test_project_owner_deletes_in_progress_task_deny(team):
    task = team["owner"].create_task(team["project"]["id"])
    team["owner"].patch(f"/api/tasks/{task['id']}", {"status": "In Progress"})
    r = team["owner"].delete(f"/api/tasks/{task['id']}")
    assert r.status_code == 403
    assert "Todo" in r.json()["message"]


def test_project_owner_deletes_completed_task_deny(team):
    task = team["owner"].create_task(team["project"]["id"], assignee_id=team["owner"].id,
                                     due_date=str(date.today() + timedelta(days=3)))
    assert team["owner"].patch(f"/api/tasks/{task['id']}", {"status": "Completed"}).status_code == 200
    assert team["owner"].delete(f"/api/tasks/{task['id']}").status_code == 403


def test_non_owner_deletes_todo_task_deny(team):
    task = team["member"].create_task(team["project"]["id"])
    # even the task's own creator cannot delete it unless they own the project
    assert team["member"].delete(f"/api/tasks/{task['id']}").status_code == 403


# --- Task completion --------------------------------------------------------------------------
def test_task_completed_without_assignee_deny(team):
    task = team["owner"].create_task(team["project"]["id"], due_date=str(date.today()))
    r = team["owner"].patch(f"/api/tasks/{task['id']}", {"status": "Completed"})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "policy_violation"
    assert "assignee" in r.json()["message"]


def test_completion_reports_every_missing_requirement(team):
    task = team["owner"].create_task(team["project"]["id"], description=None)
    r = team["owner"].patch(f"/api/tasks/{task['id']}", {"status": "Completed"})
    reasons = r.json()["error"]["details"]["reasons"]
    assert r.status_code == 422 and len(reasons) == 2
    assert "assignee" in reasons[0] and "description" in reasons[1] and "due date" in reasons[1]


def test_task_completed_with_incomplete_required_fields_deny(team):
    task = team["owner"].create_task(team["project"]["id"], description=None, assignee_id=team["member"].id)
    r = team["member"].patch(f"/api/tasks/{task['id']}", {"status": "Completed"})
    assert r.status_code == 422
    assert "description" in r.json()["message"] and "due date" in r.json()["message"]


def test_task_completed_when_requirements_met_allow(team):
    task = team["owner"].create_task(team["project"]["id"], assignee_id=team["member"].id,
                                     due_date=str(date.today() + timedelta(days=1)))
    r = team["member"].patch(f"/api/tasks/{task['id']}", {"status": "Completed"})
    assert r.status_code == 200 and r.json()["data"]["status"] == "Completed"


def test_completion_can_be_satisfied_in_the_same_request(team):
    task = team["owner"].create_task(team["project"]["id"], description=None)
    r = team["owner"].patch(f"/api/tasks/{task['id']}", {
        "status": "Completed", "assignee_id": team["member"].id,
        "description": "Now complete", "due_date": str(date.today()),
    })
    assert r.status_code == 200


def test_cannot_unassign_a_completed_task(team):
    task = team["owner"].create_task(team["project"]["id"], assignee_id=team["owner"].id, due_date=str(date.today()))
    team["owner"].patch(f"/api/tasks/{task['id']}", {"status": "Completed"})
    r = team["owner"].patch(f"/api/tasks/{task['id']}", {"assignee_id": None})
    assert r.status_code == 422


# --- Visibility of tasks ---------------------------------------------------------------------
def test_non_member_cannot_view_task(team):
    task = team["owner"].create_task(team["project"]["id"])
    assert team["outsider"].get(f"/api/tasks/{task['id']}").status_code == 403
    assert team["outsider"].get(f"/api/projects/{team['project']['id']}/tasks").status_code == 403


def test_permissions_flags_reflect_policies(team):
    task = team["member"].create_task(team["project"]["id"])
    member_view = team["member"].get(f"/api/tasks/{task['id']}").json()["data"]["permissions"]
    owner_view = team["owner"].get(f"/api/tasks/{task['id']}").json()["data"]["permissions"]
    assert member_view == {"can_update": True, "can_delete": False}
    assert owner_view == {"can_update": False, "can_delete": True}
    member_project = team["member"].get(f"/api/projects/{team['project']['id']}").json()["data"]["permissions"]
    assert member_project == {"can_update": False, "can_delete": False, "can_manage_members": False, "can_create_tasks": True}


# --- Engine unit tests --------------------------------------------------------------------------
def _task(**kw):
    base = dict(id=1, created_by=1, assignee_id=2, status=TaskStatus.TODO, title="T", description="D",
                priority=TaskPriority.LOW, due_date=date.today(), project=SimpleNamespace(id=1, owner_id=1))
    return SimpleNamespace(**{**base, **kw})


def test_engine_unknown_action_is_denied():
    decision = policy_engine.evaluate(SimpleNamespace(id=1), "project:teleport", _task())
    assert decision.allowed is False


def test_engine_delete_requires_owner_and_todo():
    owner, other = SimpleNamespace(id=1), SimpleNamespace(id=9)
    assert policy_engine.evaluate(owner, Action.TASK_DELETE, _task()).allowed
    assert not policy_engine.evaluate(owner, Action.TASK_DELETE, _task(status=TaskStatus.IN_PROGRESS)).allowed
    assert not policy_engine.evaluate(other, Action.TASK_DELETE, _task()).allowed


@pytest.mark.parametrize("override, expected_word", [
    ({"assignee_id": None}, "assignee"),
    ({"description": "   "}, "description"),
    ({"due_date": None}, "due date"),
])
def test_engine_completion_reasons(override, expected_word):
    decision = policy_engine.evaluate(SimpleNamespace(id=1), Action.TASK_COMPLETE, _task(**override))
    assert not decision.allowed and expected_word in decision.message


def test_engine_rejects_policy_file_with_unknown_condition(tmp_path):
    bad = tmp_path / "policies.json"
    bad.write_text(json.dumps({"policies": {"project:view": {"rule": {"all": ["is_wizard"]}}}}))
    with pytest.raises(ValueError, match="unknown condition"):
        PolicyEngine(bad)
