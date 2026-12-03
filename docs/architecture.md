# Architecture notes

The [README](../README.md) covers the architecture, schema and PBAC design in full. This file holds the request-flow diagrams.

## Containers

```
browser ──► frontend (nginx :80)
              ├── /            → static React bundle (SPA fallback to index.html)
              └── /api, /docs  → backend:8000 (Docker service name)
                                  backend (uvicorn) ──► db:5432 (postgres, volume pgdata)
                                  entrypoint: alembic upgrade head → [seed] → uvicorn
```

## Authorization flow (PATCH /api/tasks/{id} with status=Completed)

```
Router (tasks.py)
  ├─ get_current_user ─ decode JWT (sig/exp/iss) → jti not revoked → load User      ✗ 401
  ├─ task_service.get_task_or_404                                                    ✗ 404
  └─ task_service.update_task
        ├─ authorize(user, "task:update", task)
        │     policies.json: all[ is_project_member, any[is_task_creator, is_task_assignee] ]   ✗ 403
        ├─ validate assignee ∈ project members, due date not in the past             ✗ 422
        ├─ proposed = TaskState(current ⊕ changes)
        ├─ if proposed.status == Completed:
        │     authorize(user, "task:complete", proposed)
        │     all(collect)[ task_has_assignee, task_has_required_fields ]            ✗ 422 + reasons
        └─ apply changes → commit → serialize with per-viewer permissions            ✓ 200
```

## Frontend data flow

```
Page ── useApi(loader) ──► service (projectService/taskService…) ──► axios instance
  ▲                                                                   │ request: Authorization: Bearer <token>
  │                                                                   │ response 401 (authed) → clear session,
  └── state {data, loading, error, reload}                            ▼   dispatch "arth:session-expired"
                                                       AuthContext → navigate("/login", notice)
```

The UI decides what to render from `permissions` flags in API responses (computed by the same PBAC engine). The backend makes every decision, and the UI shows a toast or inline message whenever a request is denied.
