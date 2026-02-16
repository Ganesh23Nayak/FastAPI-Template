# Database setup

How to set up and manage the PostgreSQL database for the backend.

## Prerequisites

- **PostgreSQL** installed and running (e.g. 12+).
- **Python** environment with backend dependencies installed (`pip install -r requirements.txt`).

## 1. Create the database

Create an empty database for the app. The name must match `DB_NAME` in your `.env` (e.g. `myapp_db`, `backend_db`, or any name you prefer).

**Using psql:**

```bash
psql -U postgres -h localhost -p 5432
CREATE DATABASE myapp_db;
\q
```

**Using Windows (psql in PATH):**

```powershell
psql -U postgres -h localhost -p 5432 -c "CREATE DATABASE myapp_db;"
```

Use any database name you like; set the same value as `DB_NAME` in `.env`.

## 2. Configure environment

Copy the example env file and set database and auth variables:

```bash
cd backend
copy example.env .env
```

Edit `.env` and set at least:

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL host | `localhost` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `DB_USER` | Database user | `postgres` |
| `DB_PASSWORD` | Database password | your password |
| `DB_NAME` | Database name (must match the DB you created) | `myapp_db` |
| `SECRET_KEY` | JWT secret (use a long random string in production) | (see example.env) |
| `ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiry | `30` |

Other variables (e.g. OAuth, `FRONTEND_URL`) may be required depending on features; see `example.env` and `app.core.config.Settings`.

## 3. Create tables (init_db)

From the **backend** directory, run the init script to create all tables:

**Windows (PowerShell or CMD):**

```bash
cd backend
python app\db\init_db.py
```

**Linux/macOS or from backend with forward slashes:**

```bash
cd backend
python app/db/init_db.py
```

**Using module syntax (from backend):**

```bash
cd backend
python -m app.db.init_db
```

Expected output:

```
Database tables created successfully!
```

This script creates tables for users, roles, permissions, projects, datasets, audit logs, and any other models registered with SQLAlchemy `Base`. All models must be imported in `init_db.py` for their tables to be created.

## 4. (Optional) Create admin user

After tables exist, create the first admin user (with Admin role and all permissions):

```bash
cd backend
python -m app.scripts.create_admin_user
```

Follow the prompts for email and password. See [CREATE_ADMIN_USER.md](CREATE_ADMIN_USER.md) for details and API-based alternatives.

## 5. Verify connection

Start the API and check readiness (includes DB check):

```bash
cd backend
uvicorn app.main:app --reload
```

Then open:

- **Health:** http://localhost:8000/health/ready  
  Should show `"database": "connected"`.
- **Docs:** http://localhost:8000/docs  

## Quick reference – all DB-related commands

| Task | Command (run from `backend/`) |
|------|-------------------------------|
| Create tables | `python app\db\init_db.py` (Windows) or `python app/db/init_db.py` (Linux/macOS) |
| Create tables (module) | `python -m app.db.init_db` |
| Create admin user | `python -m app.scripts.create_admin_user` |
| Drop all tables (interactive) | `python -m app.scripts.drop_all_tables` |
| Drop all tables (no prompt) | `python -m app.scripts.drop_all_tables --yes` |

**Warning:** `drop_all_tables` permanently deletes all data. Use only in dev or when you intend to reset the database.

## Resetting the database (dev only)

1. Drop all tables:
   ```bash
   cd backend
   python -m app.scripts.drop_all_tables --yes
   ```
2. Recreate tables:
   ```bash
   python app\db\init_db.py
   ```
3. Optionally create admin again:
   ```bash
   python -m app.scripts.create_admin_user
   ```

## Troubleshooting

- **“relation does not exist”**: Run `python app\db\init_db.py` (or `python app/db/init_db.py`) to create tables.
- **Connection refused**: Ensure PostgreSQL is running and `DB_HOST`/`DB_PORT` in `.env` are correct.
- **Authentication failed**: Check `DB_USER` and `DB_PASSWORD` in `.env`.
- **Database does not exist**: Create it (see step 1) and set `DB_NAME` in `.env`.
