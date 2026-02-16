# Scripts

One-off and admin scripts. Run from the **backend** directory so `app` is on the path.

## Available scripts

| Command | Description |
|---------|-------------|
| `python -m app.db.init_db` | Create all tables (users, roles, permissions, etc.) |
| `python -m app.scripts.create_admin_user` | Create default roles (Admin, Member), permissions, and first admin user (prompts: email, optional name, password) |
| `python -m app.scripts.drop_all_tables` | Drop all tables (interactive; use `--yes` to skip prompt). **Dev only.** |

## Examples

**Create tables:**
```bash
cd backend
python -m app.db.init_db
```

**Create admin user (after tables exist):**
```bash
cd backend
python -m app.scripts.create_admin_user
```

**Drop all tables (dangerous):**
```bash
cd backend
python -m app.scripts.drop_all_tables
# or without prompt:
python -m app.scripts.drop_all_tables --yes
```

See [docs/CREATE_ADMIN_USER.md](../../docs/CREATE_ADMIN_USER.md) for detailed admin user creation steps.
