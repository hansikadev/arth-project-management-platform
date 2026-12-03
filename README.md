# ARTH — Project Management Platform

A lightweight Jira/Trello-style project management platform built for the ARTH Python Full Stack Developer assignment.
Users register, create projects, invite teammates, and track tasks on a Kanban board. Every protected action goes through a **centralized Policy-Based Access Control (PBAC)** engine.

![Dashboard](docs/screenshots/dashboard.png)

| Board (drag & drop) | Task detail with completion policy |
| --- | --- |
| ![Board](docs/screenshots/board.png) | ![Task](docs/screenshots/task-policy.png) |

---

## Contents
1. [Features](#1-features)
2. [Technology stack](#2-technology-stack)
3. [Quick start with Docker](#3-quick-start-with-docker)
4. [Local development setup](#4-local-development-setup)
5. [Architecture](#5-architecture)
6. [Database schema](#6-database-schema)
7. [Authentication](#7-authentication)
8. [PBAC: how authorization works](#8-pbac-how-authorization-works)
9. [API reference](#9-api-reference)
10. [Environment variables](#10-environment-variables)
11. [Testing](#11-testing)
12. [Assumptions and trade-offs](#12-assumptions-and-trade-offs)

---

## 1. Features

| Area | What's included |
| --- | --- |
| **Authentication** | Register, login, logout with **server-side token revocation**, `/me`, bcrypt hashing, JWT with `sub/iat/exp/jti/iss` claims |
| **Projects** | Create, list (only your memberships), view, update and delete (owner only), with member and task counts |
| **Membership** | The owner adds members by email (with typeahead search) and removes them; a member can leave; the owner can never be removed |
| **Tasks** | Create, view, update (PUT and PATCH) and delete; assignment restricted to project members; priority, status and due date |
| **Search & filters** | Search title/description, filter by status, priority, project and assignee (`me` / `unassigned` / id), sorting, and pagination. All filters combine. |
| **PBAC** | One `authorize(user, action, resource)` entry point with declarative rules in `policies.json` and all 7 mandatory policies (plus membership rules) |
| **Dashboard** | Total/active/owned projects, total/completed/pending/overdue tasks, completion rate, open work by priority, recent projects and tasks |
| **Frontend** | React + React Router + Axios: Kanban board with drag & drop, list view, task detail with a "ready to complete?" checklist, loading/empty/error states, responsive layout |
| **Engineering** | Alembic migrations, consistent response envelope, centralized exception handling, request logging with request IDs, Docker Compose, 73 API/unit tests |
| **Bonus** | Configurable PBAC policies (JSON), activity-ordered "recent" feeds, demo data seed, Postman collection |

## 2. Technology stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3.12, **FastAPI**, Uvicorn |
| Database | **PostgreSQL 16** |
| ORM / migrations | **SQLAlchemy 2.0** (typed `Mapped` models), **Alembic** |
| Validation | Pydantic v2, `email-validator` |
| Auth | **JWT** (PyJWT, HS256), **bcrypt** |
| Frontend | **React 18**, Vite 6, React Router 6, **Axios**, hand-written CSS (no UI framework) |
| Testing | **Pytest**, FastAPI `TestClient` against a real PostgreSQL test database |
| Containers | **Docker**, **Docker Compose**, nginx (serves the SPA and proxies `/api`) |

## 3. Quick start with Docker

Requires Docker Desktop (or Docker Engine with the Compose plugin).

```bash
git clone <repo-url> arth-project-management-platform
cd arth-project-management-platform
cp .env.example .env          # then set POSTGRES_PASSWORD and SECRET_KEY
docker compose up --build
```

| Service | URL |
| --- | --- |
| Frontend | http://localhost:3000 |
| API | http://localhost:8000/api |
| Swagger UI | http://localhost:8000/docs (also proxied at http://localhost:3000/docs) |
| ReDoc | http://localhost:8000/redoc |
| PostgreSQL | `localhost:5433` (mapped to 5433 to avoid clashing with a local Postgres) |

What happens on startup:
1. `db` starts and passes a `pg_isready` health check.
2. `backend` waits for a healthy DB, runs **`alembic upgrade head`**, optionally seeds demo data, then starts Uvicorn. It reports healthy through `/api/health`, which also checks DB connectivity.
3. `frontend` (nginx) starts after the backend is healthy.

Data lives in the named volume `pgdata`, so `docker compose down` followed by `up` keeps it. Run `docker compose down -v` to wipe it.

**Demo accounts** (created when `SEED_DEMO_DATA=true`, the default). All use the password `Demo12345`:

| User | Role in demo data |
| --- | --- |
| `ada@demo.arth` | Owns *Website Relaunch*; member of *Billing API v2* |
| `grace@demo.arth` | Owns *Billing API v2*; member of *Website Relaunch* |
| `alan@demo.arth` | Member of *Website Relaunch* only, so *Billing API v2* returns 403 |

> If a host port is taken, override it in `.env`, for example `FRONTEND_PORT=3001`. If you change the frontend port, also add it to `CORS_ALLOWED_ORIGINS`.

## 4. Local development setup

Prerequisites: Python 3.12, Node 20+, PostgreSQL 14+.

```bash
# 1. Database (example role/databases)
psql -d postgres -c "CREATE ROLE arth WITH LOGIN PASSWORD 'change-me' CREATEDB;"
createdb -O arth arth_pm
createdb -O arth arth_pm_test          # used only by the test suite

# 2. Backend
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                   # edit DATABASE_URL / SECRET_KEY
alembic upgrade head                   # create the schema
python -m app.seed                     # optional demo data
uvicorn app.main:app --reload          # http://localhost:8000

# 3. Frontend (new terminal)
cd frontend
cp .env.example .env
npm install
npm run dev                            # http://localhost:5173 (proxies /api to :8000)
```

## 5. Architecture

```
┌──────────────────────────┐   /api/*  ┌────────────────────────────────────────────────────┐   SQL   ┌────────────┐
│ React SPA (Vite / nginx) │ ────────► │ FastAPI                                            │ ──────► │ PostgreSQL │
│ pages → services (Axios) │  JWT      │ routers → services → authorization (PBAC) → models │         │  (Alembic) │
│ AuthContext, ToastContext│ ◄──────── │ core: config, security, deps, exceptions, logging  │ ◄────── │            │
└──────────────────────────┘ envelope  └────────────────────────────────────────────────────┘         └────────────┘
```

### Backend (`backend/app`)

| Directory | Responsibility |
| --- | --- |
| `core/` | Settings (`pydantic-settings`), bcrypt/JWT helpers, the `get_current_user` dependency, the exception hierarchy and handlers, logging |
| `database/` | Declarative base with naming conventions, timestamp mixin, engine, per-request session dependency |
| `models/` | `User`, `Project`, `ProjectMember`, `Task`, `RevokedToken`, and the status/priority enums |
| `schemas/` | Pydantic request/response models plus the generic `ApiResponse[T]` and `Page[T]` |
| `routers/` | Thin HTTP layer: parse input, load the resource, call a service, wrap the result |
| `services/` | Business logic; every protected operation calls `authorize(...)` here |
| `authorization/` | The PBAC engine, the policy file and the attribute conditions (see §8) |
| `seed.py` | Idempotent demo data |

**Router vs. service.** Routers know HTTP (paths, query params, status codes). Services know the domain (who may do what, what changes together in one transaction). This keeps authorization out of the controllers, as the assignment requires.

**Request lifecycle** (for example `PATCH /api/tasks/7`):
1. `get_current_user` verifies the JWT and checks the deny-list.
2. The router loads the task, which raises a 404 if it's missing.
3. `task_service.update_task` calls `authorize(user, TASK_UPDATE, task)`, validates the assignee and due date, builds the *proposed* state, and if the result is `Completed` calls `authorize(user, TASK_COMPLETE, proposed)`.
4. The changes are committed and the serializer attaches per-viewer `permissions`.

**Responses.** Every success returns `{"success": true, "message": "...", "data": ...}` and every error returns `{"success": false, "message": "...", "error": {"code": "...", "details": ...}}`. Handlers in `core/exceptions.py` map app errors, validation errors, integrity errors (409), other DB errors and unexpected exceptions to safe messages. Stack traces are logged, never returned.

**Logging.** Every request is logged with method, path, status, duration and an `X-Request-ID`, which is also returned as a header. PBAC denials are logged with user, action, resource and reason.

### Frontend (`frontend/src`)

| Directory | Responsibility |
| --- | --- |
| `services/` | Axios instance (attaches the bearer token; a 401 on an authenticated call fires a `session-expired` event) and one service per resource |
| `context/` | `AuthContext` (session, login/logout, auto-expiry timer) and `ToastContext` |
| `hooks/` | `useApi` (load/reload with loading and error state, ignores stale responses) and `useDebounce` |
| `layouts/` | App shell (sidebar, mobile top bar) and the auth split-screen layout |
| `pages/` | Login, Register, Dashboard, Projects, Project Details (Board / List / Members), Task Details, My Tasks |
| `components/` | Kanban board, task card, task table, filters, forms, member panel, modal/confirm, badges, pagination, donut chart |
| `utils/` | Session storage, error extraction, formatting, validators |

The UI decides which controls to show from the backend's `permissions` flags (for example `can_delete` on a task). The backend stays the source of truth: if a control is shown wrongly, the API still returns 403 and the UI shows the message.

## 6. Database schema

```
users ───────< projects (owner_id)
  │               │
  │               ├────< project_members >──── users     UNIQUE(project_id, user_id)
  │               │
  │               └────< tasks
  ├───────< tasks.created_by
  └───────< tasks.assignee_id (nullable)
revoked_tokens (jti PK, expires_at): JWT deny-list for logout
```

| Table | Key columns | Constraints and indexes |
| --- | --- | --- |
| `users` | `id`, `name`, `email`, `password_hash`, timestamps | unique index on `email` (stored lower-case) |
| `projects` | `id`, `name`, `description`, `owner_id`, timestamps | FK `owner_id → users` (RESTRICT), index on `owner_id` |
| `project_members` | `id`, `project_id`, `user_id`, `joined_at` | FKs with `ON DELETE CASCADE`, **unique (`project_id`, `user_id`)**, indexes on both FKs |
| `tasks` | `id`, `project_id`, `title`, `description`, `created_by`, `assignee_id`, `priority`, `status`, `due_date`, timestamps | `project_id` CASCADE, `assignee_id` SET NULL, `created_by` RESTRICT; PostgreSQL enums `task_status` and `task_priority`; indexes on `project_id`, `status`, `priority`, `assignee_id`, `created_by` |
| `revoked_tokens` | `jti`, `expires_at`, `revoked_at` | index on `expires_at` for cleanup |

The schema is created only by Alembic (`backend/alembic/versions`). The migration has a hand-reviewed `downgrade()` that also drops the enum types. Constraint names follow a naming convention, so migrations are deterministic.

## 7. Authentication

- **Register**: validates the name, email format (normalised to lower case) and password strength (8–72 characters, at least one letter and one number), rejects duplicate emails with **409**, and stores a **bcrypt** hash. The hash is never returned.
- **Login**: returns `access_token`, `expires_at` and the user. Wrong email and wrong password give the same 401, and a dummy hash check keeps the timing similar.
- **JWT**: HS256, claims `sub` (user id), `iat`, `exp`, `jti`, `iss` and `type`, and no sensitive data. Validation checks the signature, expiry, issuer and required claims, then the deny-list, then that the user exists. The three cases return distinct codes: `token_expired`, `token_invalid` and `token_revoked`.
- **Logout**: short-lived access tokens (60 minutes by default) **plus server-side revocation**. `POST /api/auth/logout` stores the token's `jti` in `revoked_tokens` until it would have expired; expired entries are cleaned up on each logout. The frontend also clears its stored session.
- **Token storage (trade-off)**: the SPA keeps the token in `localStorage` so a refresh doesn't log you out. That is open to XSS in a way an HttpOnly cookie is not. Short token lifetime, revocation, no `dangerouslySetInnerHTML` and React's escaping limit the risk. A production build would move to an HttpOnly, Secure, SameSite cookie with a refresh-token rotation flow.

## 8. PBAC: how authorization works

**Why PBAC, not RBAC.** Access here depends on the *relationship between a user and a specific resource*: membership of *this* project, ownership of *this* project, creating or being assigned *this* task, and the task's *status* and *completeness*. Global roles ("Admin", "Manager") can't express "the owner may delete this task only while it is Todo". So decisions are made by **policies over attributes** of the user, the action and the resource. The codebase contains no role column or role check.

### One entry point

```python
from app.authorization import Action, authorize

authorize(user, Action.PROJECT_UPDATE, project)                          # raises if denied
authorize(user, Action.PROJECT_REMOVE_MEMBER, project, target_user_id=5) # extra context
evaluate(user, Action.TASK_DELETE, task).allowed                         # non-raising check
```

Every service calls these functions, and no router or service compares owner IDs or checks membership itself.

### How rules are organized

```
authorization/
├── actions.py               # Action enum: project:view, task:update, ...
├── policies.json            # the rules (declarative, editable without code changes)
├── policy_engine.py         # loads + validates policies.json; authorize/evaluate/permissions
├── conditions.py            # registry of named predicates + their denial messages
├── project_policies.py      # is_project_member, is_project_owner, target_is_self, target_is_not_owner
├── task_policies.py         # is_task_creator, is_task_assignee, task_is_todo, task_has_assignee, task_has_required_fields
├── context.py               # PolicyContext + per-request memoised membership lookup
└── authorization_errors.py  # PermissionDenied (403), PolicyViolation (422)
```

A policy is a tree of conditions:

```json
"task:update": {
  "description": "A task can be updated by its creator or its assignee (who must still be a project member).",
  "rule": { "all": ["is_project_member",
                    { "any": ["is_task_creator", "is_task_assignee"],
                      "message": "Only the task's creator or assignee can update it." }] }
}
```

`all` / `any` / `not` nodes combine named conditions, and each condition carries the message returned when it causes a denial. On startup the engine **validates** the file: an unknown action, an unknown condition or a malformed node stops the app. An action with no policy is **denied by default**.

### The seven mandatory policies

| # | Policy | Action | Rule | On deny |
| --- | --- | --- | --- | --- |
| 1 | Project visibility | `project:view` | `is_project_member` | 403 |
| 2 | Project update | `project:update` | `is_project_owner` | 403 |
| 3 | Project delete | `project:delete` | `is_project_owner` | 403 |
| 4 | Task creation | `task:create` (resource = project) | `is_project_member` | 403 |
| 5 | Task update | `task:update` | `is_project_member` AND (`is_task_creator` OR `is_task_assignee`) | 403 |
| 6 | Task delete | `task:delete` | `is_project_owner` AND `task_is_todo` | 403 |
| 7 | Task completion | `task:complete` (resource = proposed state) | `task_has_assignee` AND `task_has_required_fields` (reports every failure) | **422** with `details.reasons` |

Additional rules use the same engine: `task:view` (member), `project:add_member` (owner), and `project:remove_member` (member AND target is not the owner AND (owner OR removing yourself)).

**Visibility in lists.** List, search, filter and dashboard queries are scoped by joining `project_members` on the current user, so search and filters can only narrow the visible set and never widen it. Tests check that a keyword search can't reveal another project's tasks.

**Completion is checked on the resulting state.** When an update would leave a task `Completed`, the engine evaluates a `TaskState` snapshot that merges the current task with the requested changes. You can therefore set the assignee, description, due date *and* `Completed` in one request, and you **cannot** clear the assignee of an already-completed task.

**Unauthorized requests**: a missing or invalid token gets **401**; a policy denial gets **403** `permission_denied` with the reason; a missing resource gets **404** (checked before authorization); a completion-policy failure gets **422** `policy_violation` listing what is missing.

**Permissions for the UI.** Project detail and task responses include a `permissions` object (`can_update`, `can_delete`, `can_manage_members`, `can_create_tasks`) computed by the same engine, so the frontend never duplicates authorization logic.

## 9. API reference

Interactive docs: **Swagger UI at `/docs`**, ReDoc at `/redoc`. The spec is also committed at [`docs/openapi.json`](docs/openapi.json). There is a ready-to-run **Postman collection** at [`docs/ARTH-PM.postman_collection.json`](docs/ARTH-PM.postman_collection.json): its Login request stores the token automatically.

| Method | Endpoint | Purpose | Policy |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | Register | public |
| POST | `/api/auth/login` | Log in, get a JWT | public |
| POST | `/api/auth/logout` | Revoke the current token | authenticated |
| GET | `/api/auth/me` | Current user | authenticated |
| GET | `/api/users/search?q=` | Find users to invite | authenticated |
| POST | `/api/projects` | Create a project (creator becomes owner and member) | authenticated |
| GET | `/api/projects?search=` | List projects you're a member of | membership-scoped |
| GET | `/api/projects/{id}` | Project + members + task summary + permissions | `project:view` |
| PUT | `/api/projects/{id}` | Update | `project:update` |
| DELETE | `/api/projects/{id}` | Delete (cascades members and tasks) | `project:delete` |
| GET | `/api/projects/{id}/members` | List members | `project:view` |
| POST | `/api/projects/{id}/members` | Add by `email` or `user_id` | `project:add_member` |
| DELETE | `/api/projects/{id}/members/{user_id}` | Remove a member or leave | `project:remove_member` |
| POST | `/api/projects/{id}/tasks` | Create a task | `task:create` |
| GET | `/api/projects/{id}/tasks` | The project's tasks (filters + pagination) | `project:view` |
| GET | `/api/tasks` | Search / filter / paginate across your projects | membership-scoped |
| GET | `/api/tasks/{id}` | Get a task | `task:view` |
| PUT | `/api/tasks/{id}` | Replace editable fields | `task:update` (+ `task:complete`) |
| PATCH | `/api/tasks/{id}` | Partial update | `task:update` (+ `task:complete`) |
| DELETE | `/api/tasks/{id}` | Delete | `task:delete` |
| GET | `/api/dashboard/stats` | Dashboard statistics | membership-scoped |
| GET | `/api/health` | Liveness + DB check | public |

**Task list query parameters** (all combinable): `search`, `status` (`Todo` \| `In Progress` \| `Completed`), `priority` (`Low` \| `Medium` \| `High`), `project_id`, `assignee` (`me` \| `unassigned` \| user id), `sort` (`newest` \| `oldest` \| `updated` \| `due_date` \| `priority` \| `title`), `page` (≥1) and `limit` (1–100). The response `data` is `{items, page, limit, total, total_pages}`.

Example: `GET /api/tasks?search=login&priority=High&status=Todo&page=1&limit=10`

## 10. Environment variables

**Backend** (`backend/.env`, or the Compose `environment` block):

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `DATABASE_URL` | yes | local dev URL | SQLAlchemy URL; `postgresql://` is upgraded to the psycopg 3 driver |
| `SECRET_KEY` | **yes (in prod)** | dev placeholder | JWT signing key; use a long random string |
| `JWT_ALGORITHM` | no | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | no | `60` | Access-token lifetime |
| `BCRYPT_ROUNDS` | no | `12` | bcrypt cost (tests use 4 for speed) |
| `CORS_ALLOWED_ORIGINS` | no | `http://localhost:5173,http://localhost:3000` | Comma-separated browser origins |
| `ENVIRONMENT` | no | `development` | Shown by `/api/health` |
| `LOG_LEVEL` | no | `INFO` | Python log level |
| `TEST_DATABASE_URL` | tests | `…/arth_pm_test` | Disposable DB used by pytest |
| `SEED_DEMO_DATA` | Docker | `true` | Run `python -m app.seed` on container start |

**Docker Compose** (root `.env`): `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `SECRET_KEY`, `FRONTEND_PORT` (3000), `BACKEND_PORT` (8000), `DB_PORT` (5433), plus the backend variables above.

**Frontend** (`frontend/.env`): `VITE_API_BASE_URL` (default `/api`; it is public, so never put secrets here) and `VITE_PROXY_TARGET` (dev server only).

`.env` files are git-ignored. Only the `.env.example` templates are committed.

## 11. Testing

```bash
cd backend
source .venv/bin/activate
pytest                 # 73 tests, about 6 s; needs the arth_pm_test database (TEST_DATABASE_URL)
```

The tests run against **real PostgreSQL**, not SQLite, so enums, cascades, unique constraints and `ILIKE` behave exactly as in production. The schema is created once per session and tables are truncated after each test.

| File | Covers |
| --- | --- |
| `test_auth.py` | Register (success, duplicate, invalid email, missing fields, weak password, hashing); login success and failure; missing, invalid, tampered and **expired** JWT; `/me`; **logout revocation** |
| `test_pbac.py` | Every row of the assignment's PBAC table, allow **and** deny, through the API; completion edge cases (fixed in the same request, can't un-assign a completed task, every reason reported); permission flags; engine unit tests (default deny, delete rule, completion reasons, rejecting an invalid policy file) |
| `test_projects.py` | Create/list/detail/404, cascade delete, add member (email, id, duplicate 409, unknown 404, non-owner 403), remove member (task unassignment, owner protection, leaving), user search |
| `test_tasks.py` | Defaults and validation, assignee-must-be-member, PUT, status transitions, search, status/priority/assignee filters, **combined filters**, pagination, **search cannot leak other projects**, dashboard scoping and definitions, error envelope |

**End-to-end check (performed manually with a scripted browser):** registration with client-side validation; failed login; the completion-policy message on a task; a drag-and-drop status change permitted for the assignee and blocked (not draggable) for others; creating a task from the modal; a non-owner seeing no Edit/Delete; a non-member getting the "not a member" page; and global search. This was run against both the Vite dev server and the Docker build.

## 12. Assumptions and trade-offs

| Question | Decision |
| --- | --- |
| Are owners members? | **Yes.** Creating a project also creates the owner's membership in the same transaction, so every membership-based policy works without special cases. |
| Who manages membership? | Only the **owner** adds or removes members. A member may **remove themselves** (leave). The owner can never be removed, which keeps every project with an owner. |
| Must assignees be members? | **Yes.** Assigning a non-member returns 422 `assignee_not_member`. |
| Who may update a task? | Its **creator or assignee**, who must still be a project member. Being the project owner alone is **not** enough, per the spec ("do not assume every member can update every task"). |
| Required information for completion | **Assignee**, plus a non-blank **title**, **description**, **priority** and **due date**. The description and due date are optional at creation but required to complete, which gives the completion policy real meaning. |
| Status transitions | Any column to any column (Todo ↔ In Progress ↔ Completed), subject to the update and completion policies. Re-opening a completed task is allowed. |
| Deleting a project | **Cascades** to memberships and tasks (`ON DELETE CASCADE`, plus an ORM cascade). The UI confirms the deletion and shows what will be removed. |
| Removing a member | Their **Todo / In Progress tasks in that project become unassigned**, so no open work is owned by a non-member. **Completed tasks keep their assignee** as history. The API returns `unassigned_task_count`. Tasks they *created* remain. |
| Logout / JWT invalidation | Short-lived tokens plus a `revoked_tokens` deny-list keyed by `jti` (see §7). |
| Due dates | Stored as a calendar **date**. A due date can't be set in the past; existing past dates are kept on unrelated edits and flagged as **overdue**. |
| Dashboard definitions | **Active project** = an accessible project with at least one task that isn't Completed. **Pending task** = status is not Completed. **Overdue** = pending with a due date before today. All figures count only projects you are a member of. |
| 403 vs 404 for non-members | Existing projects return **403**, matching the assignment's allow/deny table. A missing project returns 404. |
| IDs | Integer primary keys, for simplicity and readable keys (`ARTH-12`, `P-003`). |
| Frontend framework | No UI kit: a small hand-written design system, to keep the bundle small (about 92 kB gzipped JS) and give the app its own look. |

---

Repository layout:

```
arth-project-management-platform/
├── backend/   app/{core,database,models,schemas,routers,services,authorization}, alembic/, tests/, Dockerfile
├── frontend/  src/{components,pages,layouts,services,context,hooks,utils,styles}, Dockerfile, nginx.conf
├── docs/      architecture.md, openapi.json, ARTH-PM.postman_collection.json, screenshots/
├── docker-compose.yml
└── .env.example
```
