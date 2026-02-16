# Backend

FastAPI backend: authentication (email/password + optional SSO), role-based permissions, audit logging, and optional data services (e.g. datasets, file storage, CSV/Parquet). PostgreSQL is the primary database.

**New to the repo?** See **[docs/FOLDER_STRUCTURE.md](docs/FOLDER_STRUCTURE.md)** for a detailed folder structure walkthrough: what lives where, what to code where, and where to find things.

---

## Quick start

1. **Enter backend and install**
   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   # source .venv/bin/activate   # Linux/macOS
   pip install -r requirements.txt
   ```

2. **Environment**  
   Copy `example.env` to `.env` and set at least: `PROJECT_NAME`, `VERSION`, `DB_*`, `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`. Add OAuth vars if using SSO. See [docs/SETUP_DATABASE.md](docs/SETUP_DATABASE.md) for creating the database and tables.

3. **Run**
   ```bash
   uvicorn app.main:app --reload
   ```
   - API: `http://localhost:8000`  
   - Docs: `http://localhost:8000/docs`

---

## Tech stack

- **Python** 3.10+, **FastAPI**, **SQLAlchemy**, **Pydantic**
- **PostgreSQL**, JWT + bcrypt, optional OAuth2 (e.g. Microsoft SSO)
- Optional: pandas, CSV/Parquet, file storage (local/S3/GCP) — configure via env

---

## Project docs

| Doc | Description |
|-----|-------------|
| [docs/FOLDER_STRUCTURE.md](docs/FOLDER_STRUCTURE.md) | **Folder structure walkthrough** — what to code where, where to find code |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Request flow, auth, roles, and permissions |
| [docs/SETUP_DATABASE.md](docs/SETUP_DATABASE.md) | Create PostgreSQL database and tables |
| [docs/CREATE_ADMIN_USER.md](docs/CREATE_ADMIN_USER.md) | Create an admin user via script |
| [tests/README.md](tests/README.md) | How to run and add tests |
