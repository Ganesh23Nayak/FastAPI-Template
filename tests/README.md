# Backend Tests

How to run and extend tests for the backend. **Follow the folder structure below** so tests stay organized and discoverable.

## Quick reference

- **Run all tests** (from project root): `pytest` or `pytest -v`
- **conftest.py** provides:
  - **`client`** — FastAPI `TestClient` with `get_db` overridden; each test uses a DB transaction that is rolled back (no persisted data).
  - **`db_session`** — SQLAlchemy session for the current test (same transaction as `client`); use for direct DB setup or assertions.
  - **`admin_token`** — Creates an admin user in the test session and returns a Bearer token for auth.
  - **Rate limit** — The rate limit store is cleared before each test (autouse fixture), so auth/API tests do not get 429.

## Folder structure

```
backend/
  tests/
    __init__.py
    conftest.py              # Shared fixtures (client, db_session, rate limit, get_db override)
    README.md                 # This file
    api/                      # API endpoint tests (mirrors app.api.v1.endpoints)
      __init__.py
      test_auth.py            # Auth: register, login, token, /me, logout
      test_admin.py           # Admin: user CRUD, block/unblock
      test_roles.py            # Roles, permissions, assignments
    core/                     # Core tests (config, middleware, exceptions)
      __init__.py
      test_config.py
    services/                 # Service layer tests
      __init__.py
      test_admin_service.py
      test_audit_service.py
  pytest.ini                  # testpaths = tests, asyncio_mode = auto
  requirements.txt
  requirements-test.txt      # If present
```

- **conftest.py** (root): Shared fixtures. Overrides `get_db` so each test runs in a transaction that is rolled back (no data persisted). Provides `client` (FastAPI `TestClient`) and `db_session`. Clears rate limit store before each test.
- **api/**: HTTP endpoint tests. Use the `client` fixture to call `/api/v1/...`. Mirror one test file per endpoint area when possible (e.g. `test_auth.py` → auth endpoints, `test_admin.py` → admin endpoints).
- **core/**: Tests for `app.core` (config, middleware, exceptions). No HTTP required unless testing middleware.
- **services/**: Tests for `app.services` (business logic, CRUD). Use `db_session` and/or `client` as needed.

## Prerequisites

1. **Python**: Same version as the rest of the project (e.g. 3.10+).
2. **Database**: A running PostgreSQL instance and a database (same as dev). Tests use the same `DATABASE_URL` from `.env` but roll back after each test so nothing is committed.
3. **Environment**: Copy `example.env` to `.env` in the backend directory and set at least:
   - `DB_*` (host, port, user, password, name)
   - `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`
   - Other required vars from `app.core.config.Settings` (e.g. OAuth if you run SSO tests).

## Install test dependencies

From the **backend** directory:

```bash
pip install -r requirements.txt
pip install -r requirements-test.txt
```

Or in one go (if requirements-test.txt exists):

```bash
pip install -r requirements.txt -r requirements-test.txt
```

## Run all tests

From the **backend** directory (so `app` and `tests` are on the path):

```bash
pytest
```

Verbose (show each test name):

```bash
pytest -v
```

With print/output:

```bash
pytest -v -s
```

## Run tests by folder

| What | Command |
|------|---------|
| All tests | `pytest` |
| API tests only | `pytest tests/api/` |
| Auth API tests only | `pytest tests/api/test_auth.py` |
| Core tests only | `pytest tests/core/` |
| Service tests only | `pytest tests/services/` |

Single test by name:

```bash
pytest tests/api/test_auth.py::test_login_success
```

## Run by keyword

```bash
pytest -k "login"
pytest -k "register or me"
```

## Useful options

| Option | Description |
|--------|-------------|
| `-v` | Verbose (one line per test) |
| `-s` | Show stdout/stderr |
| `-x` | Stop on first failure |
| `--tb=short` | Shorter tracebacks |
| `-q` | Quiet (less output) |
| `--no-header` | No header/summary (e.g. in CI) |

Examples:

```bash
pytest -v -x
pytest tests/api/test_auth.py -v --tb=short
pytest tests/api/ tests/services/ -v
```

## How tests work

- **DB**: Each test gets its own DB session; the transaction is rolled back when the test ends, so the database is not changed.
- **Client**: The `client` fixture overrides `get_db` with that test's session, so all requests in the test use the same transaction.
- **Rate limit**: The rate limit store is cleared before each test so auth/API tests do not get 429.
- **api/** tests: Call `/api/v1/auth/...`, `/api/v1/admin/...`, `/api/v1/roles/...`, etc., and assert status codes and JSON.

## Adding new tests

1. **Choose the folder**:
   - Endpoint (auth, admin, roles, audit) → `tests/api/test_<name>.py`
   - Config, middleware, exceptions → `tests/core/test_<name>.py`
   - Services (CRUD, business logic) → `tests/services/test_<name>.py`
2. **Create the file** with `test_*.py` naming so pytest discovers it.
3. **Use fixtures**: Ask for `client` (and optionally `db_session`) in the test function:

   ```python
   def test_something(client):
       response = client.post("/api/v1/auth/login", json={"email": "a@b.com", "password": "pass123"})
       assert response.status_code == 200
   ```

4. **Run**: `pytest tests/api/test_<name>.py -v` (or the right folder).

## Troubleshooting

- **Import errors**: Run pytest from the **backend** directory so `app` is importable.
- **Database connection**: Ensure PostgreSQL is running and `.env` has correct `DB_*`. Create tables first (see [Database setup](../docs/SETUP_DATABASE.md)).
- **401/403 in tests**: Auth tests that need a token should register/login in the same test (same `client`/session) and then use the returned token in `Authorization: Bearer <token>`.
