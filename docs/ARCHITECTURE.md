# Backend architecture overview

How the API is structured and where auth, roles, and permissions are enforced.

---

## Request flow

```
HTTP Request
    → Middleware (request ID, security headers, rate limit)
    → Router (api/v1/endpoints/*)
    → Dependencies (get_current_user, require_permission, require_role)
    → Endpoint handler
    → Services (auth_service, role_service, admin_service, …)
    → DB (Session, models)
    → Response (schemas)
```

- **Config** is loaded once from `app.core.config` (`Settings`). Prefer `from app.core.config import settings`.
- **Auth**: JWT is resolved in `dependencies.get_current_user` (Bearer token) using `auth_service.get_user_from_token_or_raise`. The auth router also exposes OAuth2 and Bearer resolvers for Swagger and `/me`/logout. Optional SSO (e.g. Microsoft) uses the same token flow after callback.
- **Permissions/roles** are enforced in endpoints via `Depends(require_permission("manage_roles"))`, `Depends(require_role("Admin"))`, etc., which use `role_service.has_permission` / `has_role`.

---

## Where things live

| Layer        | Location                    | Responsibility |
|-------------|-----------------------------|-----------------|
| **Routes**  | `app/api/v1/endpoints/`      | Auth, admin, roles, permissions; thin handlers that call services and return schemas. |
| **Dependencies** | `app/api/v1/dependencies.py` | `get_current_user` (Bearer → user), `require_permission`, `require_role`. No import from endpoints to avoid circular imports. |
| **Services**| `app/services/*`            | Business logic, CRUD, JWT validation, SSO; raise domain exceptions (e.g. `UserAlreadyExistsError`). |
| **DB**      | `app/db/`, `app/models/`     | Session, engine, ORM models. |
| **Config**  | `app/core/config.py`        | Single `Settings` instance; env validation. |
| **Exceptions** | `app/core/exceptions.py` | Domain exceptions; global handlers for validation and 5xx. |

---

## Auth and token resolution

- **Bearer token** (API and SSO): `dependencies.get_current_user` uses `auth_service.get_user_from_token_or_raise(db, token)`. Same helper is used by auth endpoint resolvers (OAuth2/Bearer) so 401 behavior and messages stay in one place.
- **SSO callback**: Logs full exception with `logger.exception(...)` before returning a generic 500 to the client.

---

## Roles and permissions

- **Permission constants** (e.g. `manage_roles`, `assign_roles`): `app.utils.permissions.Permission` and `get_permission_categories()`.
- **Role/permission mutations** (create/update/delete role or permission, assign permission to role): require **MANAGE_ROLES** via `Depends(require_permission("manage_roles"))`.
- **User–role assignment** (assign/remove role to/from user): require **ASSIGN_ROLES** via `Depends(require_permission("assign_roles"))`.
- **Admin router** (`/admin/*`): requires **Admin** role via `require_role("Admin")`; used for user CRUD, block/unblock, and role assignment by admins.

---

## Endpoint layout

- **Auth**: `auth.py` — register, login, token, logout, /me, optional SSO login/callback.
- **Admin**: `admin.py` (router) includes `admin_users.py` (user CRUD, block/unblock) and `admin_roles.py` (assign/remove roles). Admin role required.
- **Roles**: `roles.py` — role CRUD, role–permission and user–role assignment, `/users/me/roles`, `/users/me/permissions`, `/users/{id}/roles`. Includes sub-router for permissions.
- **Permissions**: `permissions.py` — permission CRUD and listing; mounted under the roles router so URLs stay `/api/v1/roles/permissions/...`.

---

## Not found and errors

- **Not found**: Resource-not-found cases (user, role, permission, assignment) return **404** consistently.
- **Domain errors**: Services raise domain exceptions (e.g. `UserAlreadyExistsError`); endpoints map them to HTTP (e.g. 400) instead of relying on string matching on generic `ValueError`.

For more detail on folder structure and where to add code, see [FOLDER_STRUCTURE.md](FOLDER_STRUCTURE.md).
