from datetime import date, timedelta


def test_create_task_defaults(team):
    task = team["member"].create_task(team["project"]["id"], title="  Ship   it  ")
    assert task["title"] == "Ship it" and task["status"] == "Todo" and task["priority"] == "Medium"
    assert task["key"] == f"ARTH-{task['id']}"


def test_create_task_validation(team):
    pid = team["project"]["id"]
    owner = team["owner"]
    assert owner.post(f"/api/projects/{pid}/tasks", {"title": ""}).status_code == 422
    assert owner.post(f"/api/projects/{pid}/tasks", {"title": "OK title", "priority": "Urgent"}).status_code == 422
    yesterday = str(date.today() - timedelta(days=1))
    assert owner.post(f"/api/projects/{pid}/tasks", {"title": "OK title", "due_date": yesterday}).status_code == 422


def test_assignee_must_be_project_member(team):
    r = team["owner"].post(f"/api/projects/{team['project']['id']}/tasks",
                           {"title": "Outsourced", "assignee_id": team["outsider"].id})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "assignee_not_member"


def test_put_replaces_fields(team):
    task = team["owner"].create_task(team["project"]["id"])
    r = team["owner"].put(f"/api/tasks/{task['id']}", {"title": "Replaced", "priority": "High", "status": "In Progress"})
    data = r.json()["data"]
    assert r.status_code == 200 and data["title"] == "Replaced" and data["description"] is None and data["priority"] == "High"


def test_status_transitions_between_columns(team):
    task = team["owner"].create_task(team["project"]["id"], assignee_id=team["owner"].id, due_date=str(date.today()))
    for status in ("In Progress", "Completed", "In Progress", "Todo"):
        r = team["owner"].patch(f"/api/tasks/{task['id']}", {"status": status})
        assert r.status_code == 200 and r.json()["data"]["status"] == status


def _seed(team):
    pid, owner = team["project"]["id"], team["owner"]
    owner.create_task(pid, title="Fix login bug", priority="High")
    owner.create_task(pid, title="Write onboarding docs", description="Mention the login flow", priority="Low")
    t = owner.create_task(pid, title="Refactor billing", priority="High", assignee_id=team["member"].id)
    owner.patch(f"/api/tasks/{t['id']}", {"status": "In Progress"})
    for i in range(9):
        owner.create_task(pid, title=f"Chore {i}", priority="Medium")
    return pid


def test_search_matches_title_and_description(team):
    _seed(team)
    items = team["owner"].get("/api/tasks", params={"search": "LOGIN"}).json()["data"]["items"]
    assert {t["title"] for t in items} == {"Fix login bug", "Write onboarding docs"}


def test_filter_by_status_and_priority(team):
    _seed(team)
    owner = team["owner"]
    assert [t["title"] for t in owner.get("/api/tasks", params={"status": "In Progress"}).json()["data"]["items"]] == ["Refactor billing"]
    assert owner.get("/api/tasks", params={"priority": "High"}).json()["data"]["total"] == 2
    assert owner.get("/api/tasks", params={"status": "Done"}).status_code == 422


def test_combined_filters(team):
    _seed(team)
    r = team["owner"].get("/api/tasks", params={"search": "login", "priority": "High", "status": "Todo"})
    assert [t["title"] for t in r.json()["data"]["items"]] == ["Fix login bug"]


def test_assignee_filter(team):
    _seed(team)
    mine = team["member"].get("/api/tasks", params={"assignee": "me"}).json()["data"]
    assert mine["total"] == 1 and mine["items"][0]["title"] == "Refactor billing"


def test_pagination(team):
    pid = _seed(team)
    page1 = team["owner"].get(f"/api/projects/{pid}/tasks", params={"page": 1, "limit": 5}).json()["data"]
    page3 = team["owner"].get(f"/api/projects/{pid}/tasks", params={"page": 3, "limit": 5}).json()["data"]
    assert (page1["total"], page1["total_pages"], len(page1["items"])) == (12, 3, 5)
    assert len(page3["items"]) == 2
    ids = {t["id"] for t in page1["items"]} & {t["id"] for t in page3["items"]}
    assert not ids
    assert team["owner"].get("/api/tasks", params={"page": 0}).status_code == 422
    assert team["owner"].get("/api/tasks", params={"limit": 0}).status_code == 422


def test_search_never_leaks_other_projects(team):
    _seed(team)
    team["outsider"].create_project("Secret").get("id")
    r = team["outsider"].get("/api/tasks", params={"search": "login"}).json()["data"]
    assert r["total"] == 0
    r = team["outsider"].get("/api/tasks", params={"project_id": team["project"]["id"]}).json()["data"]
    assert r["total"] == 0


def test_dashboard_stats_are_scoped_to_visible_projects(team):
    pid = team["project"]["id"]
    owner, member, outsider = team["owner"], team["member"], team["outsider"]
    t1 = owner.create_task(pid, assignee_id=member.id, due_date=str(date.today()))
    owner.create_task(pid)
    member.patch(f"/api/tasks/{t1['id']}", {"status": "Completed"})
    # an outsider project with tasks that must not be counted for member
    secret = outsider.create_project("Secret")
    outsider.create_task(secret["id"])

    stats = member.get("/api/dashboard/stats").json()["data"]
    assert stats["total_projects"] == 1 and stats["active_projects"] == 1
    assert (stats["total_tasks"], stats["completed_tasks"], stats["pending_tasks"]) == (2, 1, 1)
    assert stats["completion_rate"] == 50.0

    # completing everything makes the project inactive
    t2 = owner.get(f"/api/projects/{pid}/tasks").json()["data"]["items"]
    open_task = next(t for t in t2 if t["status"] != "Completed")
    owner.patch(f"/api/tasks/{open_task['id']}", {"status": "Completed", "assignee_id": owner.id, "due_date": str(date.today())})
    assert member.get("/api/dashboard/stats").json()["data"]["active_projects"] == 0


def test_error_envelope_is_consistent(team):
    r = team["owner"].get("/api/tasks/424242")
    assert r.status_code == 404
    assert r.json() == {"success": False, "message": "Task not found.", "error": {"code": "task_not_found"}}
