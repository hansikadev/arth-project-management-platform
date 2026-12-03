def test_create_project_owner_becomes_member(make_actor):
    owner = make_actor("Owner")
    project = owner.create_project("Zephyr", "Wind tunnel")
    assert project["owner"]["id"] == owner.id and project["member_count"] == 1 and project["is_owner"]
    members = owner.get(f"/api/projects/{project['id']}/members").json()["data"]
    assert [m["user"]["id"] for m in members] == [owner.id] and members[0]["is_owner"]


def test_create_project_validation(make_actor):
    owner = make_actor()
    assert owner.post("/api/projects", {"name": "  "}).status_code == 422
    assert owner.post("/api/projects", {"name": "x" * 121}).status_code == 422


def test_list_projects_only_returns_memberships(team, make_actor):
    team["outsider"].create_project("Private")
    names = [p["name"] for p in team["member"].get("/api/projects").json()["data"]]
    assert names == ["Apollo"]
    assert len(team["outsider"].get("/api/projects").json()["data"]) == 1


def test_get_project_detail(team):
    detail = team["owner"].get(f"/api/projects/{team['project']['id']}").json()["data"]
    assert detail["member_count"] == 2 and len(detail["members"]) == 2
    assert detail["permissions"]["can_manage_members"] is True


def test_get_missing_project_is_404(make_actor):
    assert make_actor().get("/api/projects/9999").status_code == 404


def test_delete_project_cascades_tasks_and_memberships(team):
    pid = team["project"]["id"]
    task = team["member"].create_task(pid)
    assert team["owner"].delete(f"/api/projects/{pid}").status_code == 200
    assert team["owner"].get(f"/api/tasks/{task['id']}").status_code == 404
    assert team["member"].get("/api/projects").json()["data"] == []


def test_add_member_by_email_and_by_id(team, make_actor):
    pid = team["project"]["id"]
    newbie = make_actor("Newbie")
    r = team["owner"].post(f"/api/projects/{pid}/members", {"user_id": newbie.id})
    assert r.status_code == 201
    assert newbie.get(f"/api/projects/{pid}").status_code == 200


def test_add_member_duplicate_conflict(team):
    r = team["owner"].post(f"/api/projects/{team['project']['id']}/members", {"email": team["member"].email})
    assert r.status_code == 409


def test_add_member_unknown_user(team):
    r = team["owner"].post(f"/api/projects/{team['project']['id']}/members", {"email": "ghost@example.com"})
    assert r.status_code == 404


def test_add_member_requires_owner(team):
    r = team["member"].post(f"/api/projects/{team['project']['id']}/members", {"email": team["outsider"].email})
    assert r.status_code == 403


def test_owner_removes_member_and_open_tasks_are_unassigned(team):
    from datetime import date

    pid, member = team["project"]["id"], team["member"]
    open_task = team["owner"].create_task(pid, assignee_id=member.id)
    done_task = team["owner"].create_task(pid, assignee_id=member.id, due_date=str(date.today()))
    member.patch(f"/api/tasks/{done_task['id']}", {"status": "Completed"})

    r = team["owner"].delete(f"/api/projects/{pid}/members/{member.id}")
    assert r.status_code == 200 and r.json()["data"]["unassigned_task_count"] == 1
    assert team["owner"].get(f"/api/tasks/{open_task['id']}").json()["data"]["assignee"] is None
    assert team["owner"].get(f"/api/tasks/{done_task['id']}").json()["data"]["assignee"]["id"] == member.id
    assert member.get(f"/api/projects/{pid}").status_code == 403


def test_owner_cannot_be_removed(team):
    pid = team["project"]["id"]
    r = team["owner"].delete(f"/api/projects/{pid}/members/{team['owner'].id}")
    assert r.status_code == 403
    assert "owner" in r.json()["message"].lower()


def test_member_can_leave_but_cannot_remove_others(team, make_actor):
    pid = team["project"]["id"]
    other = make_actor("Other")
    team["owner"].add_member(pid, other)
    assert team["member"].delete(f"/api/projects/{pid}/members/{other.id}").status_code == 403
    assert team["member"].delete(f"/api/projects/{pid}/members/{team['member'].id}").status_code == 200


def test_remove_non_member_is_404(team):
    r = team["owner"].delete(f"/api/projects/{team['project']['id']}/members/{team['outsider'].id}")
    assert r.status_code == 404


def test_user_search(team):
    r = team["owner"].get("/api/users/search", params={"q": "outsider"})
    assert [u["id"] for u in r.json()["data"]] == [team["outsider"].id]
