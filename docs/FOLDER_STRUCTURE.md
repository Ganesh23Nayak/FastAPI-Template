# Folder structure walkthrough

Guide: **what lives where**, **what to code where**, and **where to find things** in the backend.

---

## Table of contents

- [High-level layout](#high-level-layout)
- [app/ — Application root](#app--application-root)
- [app/api/ — HTTP API layer](#appapi--http-api-layer)
- [app/core/ — Config, exceptions, middleware](#appcore--config-exceptions-middleware)
- [app/db/ — Database](#appdb--database)
- [app/models/ — SQLAlchemy models (tables)](#appmodels--sqlalchemy-models-tables)
- [app/schemas/ — Pydantic request/response schemas](#appschemas--pydantic-requestresponse-schemas)
- [app/services/ — Business logic and integrations](#appservices--business-logic-and-integrations)
- [app/scripts/ — One-off and admin scripts](#appscripts--one-off-and-admin-scripts)
- [app/utils/ — Shared helpers](#apputils--shared-helpers)
- [tests/ — Pytest tests](#tests--pytest-tests)
- [docs/ — Documentation](#docs--documentation)
- [Root files (backend/)](#root-files-backend)
- [Where do I…?](#where-do-i)
- [Summary](#summary)

---

## High-level layout

```
backend/
├── app/                    # Application code (all your main code lives here)
│   ├── main.py             # FastAPI app entry, middleware, routers
│   ├── api/                # HTTP API layer (routes, dependencies)
│   ├── core/               # Config, exceptions, middleware
│   ├── db/                 # Database engine, session, health
│   ├── models/             # SQLAlchemy ORM models (tables)
│   ├── schemas/            # Pydantic request/response schemas
│   ├── services/           # Business logic, CRUD, storage, data I/O
│   ├── scripts/            # One-off scripts (create admin, drop tables)
│   └── utils/              # Shared helpers (e.g. permissions)
├── tests/                  # Pytest tests (mirrors app structure)
├── docs/                   # Setup and how-to docs (this file lives here)
├── requirements.txt
├── requirements-test.txt
├── pytest.ini
├── Dockerfile
├── buildspec.yml
├── example.env
└── README.md
```

---

## app/ — Application root

- **`main.py`**  
  - Creates the FastAPI app, adds CORS, GZip, rate limit, security headers, request-ID middleware.
  - Registers the v1 API router and global exception handlers.
  - Defines `/`, `/health`, `/health/ready`.
  - **Add here**: new top-level routers if you introduce another API version (e.g. v2); new middleware if needed.

- **`__init__.py`**  
  - Package marker. Usually empty or re-exports for convenience.

---

## app/api/ — HTTP API layer

Everything that touches “HTTP request/response” lives under `api/`: routes, dependency injection for auth and permissions.

```
app/api/
├── __init__.py
└── v1/
    ├── __init__.py         # Builds api_router, includes endpoint routers
    ├── dependencies.py     # get_current_user, require_permission, require_role, etc.
    └── endpoints/          # One module per “resource” or area (auth, admin, roles, audit)
        ├── __init__.py
        ├── auth.py         # Login, register, token, /me, optional SSO callback
        ├── admin.py        # Router: includes admin_users, admin_roles
        ├── admin_users.py  # User CRUD, block/unblock
        ├── admin_roles.py  # Admin role assignment to users
        ├── permissions.py  # Permission CRUD and listing (mounted under /roles)
        ├── roles.py        # Roles, role-permission and user-role assignment, /users/me/roles
        └── audit.py        # Audit log endpoints
```

- **`api/v1/__init__.py`**  
  - Defines `api_router` and includes routers from `endpoints` (e.g. `auth`).  
  - **Add a new API area**: create `endpoints/foo.py`, then in `__init__.py` do `api_router.include_router(foo.router, prefix="/api/v1")` (or the prefix you use).

- **`api/v1/dependencies.py`**  
  - **Use this for**: `get_current_user`, `require_permission("permission_name")`, `require_any_permission([...])`, `require_all_permissions([...])`, `require_role("RoleName")`.  
  - **Add here**: new dependency factories (e.g. optional user, tenant resolution) used across endpoints.

- **`api/v1/endpoints/`**  
  - **auth.py** — Registration, login, JWT, `/me`, logout, optional OAuth callback (e.g. Microsoft).  
  - **admin.py** — Router that includes admin_users and admin_roles (Admin-only user CRUD, block/unblock, assign/remove roles).  
  - **admin_users.py** — User CRUD, block/unblock.  
  - **admin_roles.py** — Admin endpoints for role assignment to users.  
  - **permissions.py** — Permission CRUD and listing; mounted under the roles router (`/api/v1/roles/permissions/...`).  
  - **roles.py** — Role CRUD, role-permission and user-role assignment, `/users/me/roles`, `/users/me/permissions`.  
  - **audit.py** — Reading/querying audit logs (GET by entity, user, date range). Audit **writes** are done via `audit_service` from other endpoints (e.g. log_create, log_update in admin, roles, auth).  
  - **Add here**: one file per “resource” or domain (e.g. `projects.py`, `datasets.py`). Each file defines a FastAPI `APIRouter` and route handlers; use `dependencies.py` for auth/permission.

**Rule of thumb**: **Routes and HTTP wiring in `api/`**; **business logic and DB access in `services/`**.

---

## app/core/ — Config, exceptions, middleware

```
app/core/
├── __init__.py
├── config.py       # Pydantic Settings (env), DATABASE_URL, CORS, auth, storage, etc.
├── exceptions.py   # Global exception handlers (validation, generic)
└── middleware.py   # RequestID, SecurityHeaders, RateLimit
```

- **config.py**  
  - Single `Settings` class (from `pydantic_settings`). Loads from `.env`.  
  - **Add here**: new env vars and any derived settings (e.g. URLs, list parsing). Keep validation in `Settings` (e.g. `model_validator`).

- **exceptions.py**  
  - Handlers for `RequestValidationError` and generic `Exception`.  
  - **Add here**: new exception types and handlers if you want consistent error JSON for new cases.

- **middleware.py**  
  - Request ID, security headers, rate limiting.  
  - **Add here**: new global middleware (e.g. logging, tenant context).

---

## app/db/ — Database

```
app/db/
├── __init__.py       # Exports get_db, get_cached_db_health, etc.
├── session.py        # Engine, SessionLocal, Base, get_db, health check
├── init_db.py        # Create tables / init logic if present
└── user_queries.py   # Shared user lookups (e.g. get_user_by_email); no service deps
```

- **session.py**  
  - SQLAlchemy `engine`, `SessionLocal`, `Base`, `get_db()` generator, `check_db_connection()`, `get_cached_db_health()`.  
  - **Add here**: session scoping or engine options; avoid putting business logic here.

- **init_db.py**  
  - Typically creates tables (e.g. `Base.metadata.create_all(bind=engine)`).  
  - **Use for**: DB bootstrap; migrations are often handled separately (e.g. Alembic).

- **user_queries.py** (optional)  
  - Shared, dependency-free queries used by multiple services (e.g. auth, admin, scripts) to avoid circular imports. Only `Session` and models; no service imports.

---

## app/models/ — SQLAlchemy models (tables)

```
app/models/
├── __init__.py         # Imports and re-exports all models (for Alembic/import side effects)
├── user.py
├── role.py
├── permission.py
├── role_permission.py
├── user_role.py
├── audit_log.py
├── project.py
├── dataset.py
├── scenario.py
├── scenario_result.py
├── ...
```

- Each file defines one or more **SQLAlchemy declarative models** (tables and relationships).
- **`__init__.py`** imports everything so that:
  - Relationships resolve correctly.
  - Alembic (if used) can discover all models.
- **Add a new table**: create `app/models/entity.py`, define your model(s), then import and re-export in `app/models/__init__.py` (optional try/except if the model is optional).

**Rule of thumb**: **Only table definitions and ORM relationships in `models/`**; no business logic, no HTTP.

---

## app/schemas/ — Pydantic request/response schemas

```
app/schemas/
├── __init__.py     # Re-exports all schema classes
├── auth.py         # LoginRequest, LoginResponse, SignupRequest, SignupResponse
├── permission.py
├── role.py
├── audit.py
├── project.py
├── dataset.py
├── scenario.py
├── scenario_result.py
├── snowflake.py
└── ...
```

- **Purpose**: Validate request bodies and query params; shape JSON responses; keep API contract in one place.
- **Add here**: new `*Create`, `*Update`, `*Response`, `*ListResponse` etc. for new endpoints. One module per domain is a good pattern (e.g. `project.py` for project-related DTOs).

**Rule of thumb**: **All request/response DTOs in `schemas/`**; endpoints and services import from here.

---

## app/services/ — Business logic and integrations

This is where **business logic**, **CRUD**, **file storage**, and **data I/O** live. API endpoints should be thin and delegate here.

```
app/services/
├── __init__.py
├── main.py                 # Empty or service wiring if needed
├── admin_service/          # Admin user management (add, list, delete, block, assign roles)
│   ├── __init__.py
│   ├── admin_service.py    # add_user (orchestration)
│   └── crud/
│       └── user_crud.py     # get_user_by_id, list_users, delete_user, block_user, unblock_user
├── auth_service/           # Registration, login, JWT, password hashing
│   ├── auth_service.py
│   └── microsoft_sso.py
├── role_service/           # Roles, permissions, user-role assignment
│   ├── __init__.py         # Thin re-export from role_service.py
│   ├── role_service.py     # Orchestration and validation (permission/role CRUD, assignment)
│   ├── response_helpers.py # role_to_response, roles_to_response (API DTOs)
│   ├── crud/               # permission_crud, role_crud, role_permission_crud, user_role_crud
│   └── utils/
│       └── permission_checker.py   # has_permission, has_role, etc.
├── audit_service/          # Audit log creation and querying
│   ├── crud/
│   │   └── audit_log_crud.py
│   └── utils/
│       └── change_tracker.py
├── dataset_service/
│   └── crud/
│       └── dataset_crud.py
├── file_storage/           # Abstraction over local / S3 / GCP
│   ├── storage_interface.py
│   ├── storage_factory.py
│   ├── local_storage.py
│   ├── s3_storage.py
│   ├── gcp_storage.py
│   └── file_upload_service.py
├── csv_service/            # Read/write CSV (e.g. pandas)
│   ├── read.py
│   └── write.py
└── parquet_service/
    ├── read.py
    └── write.py
```

- **admin_service** — Admin-only user management: add user, list/get/delete user, block/unblock, assign/remove roles. Uses `crud/` for DB ops and `admin_service.py` for add_user orchestration. Used by `api/v1/endpoints/admin_users.py` and `admin_roles.py`.
- **auth_service** — User creation, password hashing, JWT creation/validation, optional OAuth token exchange and user info (e.g. Microsoft). Used by `api/v1/endpoints/auth.py`.
- **role_service** — Orchestration in `role_service.py` (validation + CRUD); `crud/` for DB ops; `utils/` for permission checking; `response_helpers.py` for API DTOs. Used by `dependencies.py` (`has_permission`, `has_role`, etc.) and roles/admin endpoints.
- **audit_service** — Writing and reading audit logs; change tracking utilities.
- **dataset_service** — Dataset CRUD (DB and possibly storage). **Requires** `project_service` (e.g. `ensure_project_owned_by_user`) and `snowflake_service` (e.g. `SnowflakeConfig`, `fetch_table_data`); add those service packages when implementing dataset/project features.
- **file_storage** — Implementations of a storage interface (local, S3, GCP) and an upload service (size/type checks, etc.).
- **csv_service / parquet_service** — Read/write CSV and Parquet; used by features that consume or produce these formats.

**Add here**:
- New **domain logic**: add a new package under `services/`, e.g. `services/project_service/` with `crud/` and optional `utils/`.
- New **integrations** (e.g. another storage backend): implement the interface in `file_storage/` and wire it in the factory.
- New **file formats**: add e.g. `services/excel_service/` with `read.py`/`write.py` and call them from the relevant endpoints or services.

**Rule of thumb**: **Heavy logic, DB access, and external systems in `services/`**; **API layer only parses input, calls services, returns schemas**.

---

## app/scripts/ — One-off and admin scripts

```
app/scripts/
├── __init__.py
├── README.md               # Script usage summary
├── create_admin_user.py    # Create an admin user (see CREATE_ADMIN_USER.md)
└── drop_all_tables.py      # Drop all tables (dangerous; dev only)
```

- **Add here**: CLI or one-off scripts (e.g. seed data, backfill, migrate something). Run with `python -m app.scripts.script_name` from `backend/` or via your preferred runner.

---

## app/utils/ — Shared helpers

```
app/utils/
├── __init__.py
└── permissions.py   # Permission constants or helpers used across app
```

- **Add here**: shared, non-service-specific code (constants, formatting, permission name lists). Keep it small and stable.

---

## tests/ — Pytest tests

```
tests/
├── __init__.py
├── conftest.py          # Fixtures: client, db_session, get_db override, rate limit reset
├── README.md            # How to run and add tests
├── api/                 # Endpoint tests (mirror app.api.v1.endpoints)
│   ├── test_auth.py
│   └── ...
├── core/                # Config, middleware, exceptions
└── services/            # Service-layer tests (auth_service, role_service, etc.)
```

- **conftest.py** — Provides FastAPI `TestClient`, DB session with rollback, and overrides `get_db` so tests don’t persist data.
- **api/** — One test module per endpoint module (e.g. `test_auth.py` for `auth` endpoints). Use `client` to hit `/api/v1/...`.
- **core/** — Tests for `app.core` (config, middleware, exceptions).
- **services/** — Tests for `app.services` (CRUD, business logic); use `db_session` and/or `client` as needed.

**Add tests**: same layout as `app/` — new endpoint → `tests/api/test_<name>.py`; new service → `tests/services/test_<name>.py`. See [tests/README.md](../tests/README.md).

---

## docs/ — Documentation

- **SETUP_DATABASE.md** — Create DB, configure `.env`, create tables.
- **CREATE_ADMIN_USER.md** — How to create an admin user via script.
- **FOLDER_STRUCTURE.md** — This file; folder walkthrough.
- **ARCHITECTURE.md** — Request flow, auth/dependencies/services, where roles and permissions are enforced.

**Add here**: new setup or operational guides (e.g. deployment, env vars, SSO setup).

---

## Root files (backend/)

| File | Purpose |
|------|--------|
| `requirements.txt` | Production/runtime dependencies. |
| `requirements-test.txt` | Test dependencies (pytest, httpx, etc.). |
| `pytest.ini` | Pytest config (test paths, asyncio mode). |
| `example.env` | Template for `.env`; copy to `.env` and fill in. |
| `Dockerfile` | Image build for running the API. |
| `buildspec.yml` / `buildspec.env.example` | CI/build (e.g. AWS CodeBuild). |
| `.cursor/rules/` | Optional Cursor IDE rules. |

---

## Where do I…?

| Goal | Where to go |
|------|-------------|
| **Add a new HTTP endpoint** | `app/api/v1/endpoints/` — create or extend a router (e.g. `projects.py`), then include it in `app/api/v1/__init__.py`. |
| **Add a new table** | `app/models/` — new file + model class; import in `app/models/__init__.py`. |
| **Add request/response shapes** | `app/schemas/` — new or existing module (e.g. `project.py`), define Pydantic models. |
| **Add business logic or CRUD** | `app/services/` — new package (e.g. `project_service/`) with crud and optional utils. |
| **Protect an endpoint by permission/role** | In the endpoint, use `Depends(require_permission("name"))` or `Depends(require_role("Admin"))` from `app/api/v1/dependencies.py`. |
| **Add a new env variable** | `app/core/config.py` — add attribute to `Settings` and use in code. |
| **Add global middleware** | `app/core/middleware.py` — implement middleware; add in `app/main.py`. |
| **Add a new storage backend** | `app/services/file_storage/` — implement the storage interface, register in factory; set `STORAGE_TYPE` in env. |
| **Run the API** | From `backend/`: `uvicorn app.main:app --reload`. |
| **Run tests** | From `backend/`: `pytest` (see [tests/README.md](../tests/README.md)). |
| **Create DB and tables** | See [SETUP_DATABASE.md](SETUP_DATABASE.md). |
| **Create an admin user** | See [CREATE_ADMIN_USER.md](CREATE_ADMIN_USER.md). |

---

## Summary

Routes and dependencies live in **`app/api/`**; tables in **`app/models/`**; DTOs in **`app/schemas/`**; business logic and integrations in **`app/services/`**; config and cross-cutting concerns in **`app/core/`** and **`app/db/`**. Use this map to know where to add or find code when you open the repo.
