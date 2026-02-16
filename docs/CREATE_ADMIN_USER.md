# Creating the initial admin user

How to create the first admin user with the Admin role and required permissions.

## Method 1: Using the Script (Recommended)

### Step 1: Run the Script

From the backend directory:

```bash
cd backend
python -m app.scripts.create_admin_user
```

Or from project root:

```bash
python -m backend.app.scripts.create_admin_user
```

### Step 2: Enter Details

The script will prompt you for:
- **Email**: Admin user email (default: `admin@example.com`)
- **Password**: Admin user password (minimum 6 characters)

### What the script does

1. Creates all permissions from the permission catalog in the database (if missing).
2. Creates the "Admin" role (marked as system role; cannot be deleted).
3. Assigns the configured permissions to the Admin role (e.g. read, write, delete, manage_roles, manage_users).
4. Creates the admin user with the email/password you provide (or uses existing user).
5. Assigns the Admin role to the user.

### Example Output

```
============================================================
Creating Initial Admin User
============================================================

Enter admin user details:
Email (default: admin@example.com): admin@example.com
Password (min 6 characters): ********

Creating permissions...
  ✓ Created permission: read
  ✓ Created permission: write
  ...

Creating default roles...
  ✓ Created Admin role: <uuid>
  Assigning permissions to Admin role...
  ✓ Assigned permissions to Admin role

Creating admin user: admin@example.com
  ✓ Created user: <uuid>
  ✓ Assigned Admin role to user

============================================================
✅ SUCCESS!
============================================================
Admin user created:
  Email: admin@example.com
  User ID: <uuid>
  Role: Admin

You can now login with this user and manage roles/permissions.
============================================================
```

---

## Method 2: Manual Creation via API

### Step 1: Create User via Registration Endpoint

```bash
POST http://localhost:8000/api/v1/auth/register
Content-Type: application/json

{
  "email": "admin@example.com",
  "password": "your_secure_password"
}
```

### Step 2: Login to Get Token

```bash
POST http://localhost:8000/api/v1/auth/login
Content-Type: application/json

{
  "email": "admin@example.com",
  "password": "your_secure_password"
}
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### Step 3: Create All Permissions

First, ensure all permissions exist. You can use the script for this, or create them manually via API.

### Step 4: Create Admin Role

```bash
POST http://localhost:8000/api/v1/roles
Authorization: Bearer <your_token>
Content-Type: application/json

{
  "name": "Admin",
  "description": "Administrator role with all permissions",
  "permission_ids": [<list of all permission IDs>]
}
```

### Step 5: Assign Admin Role to User

```bash
POST http://localhost:8000/api/v1/roles/<admin_role_id>/assign
Authorization: Bearer <your_token>
Content-Type: application/json

{
  "user_id": "<your_user_id>"
}
```

---

## Method 3: Direct Database Script (Advanced)

If you need to create the admin user directly in the database:

```python
from app.db.session import SessionLocal
from app.models.user import User
from app.services.auth_service import get_password_hash
from app.services.role_service import get_role_by_name, assign_role_to_user

db = SessionLocal()

# Create user
admin_user = User(
    email="admin@example.com",
    password=get_password_hash("your_password"),
    provider="local"
)
db.add(admin_user)
db.commit()

# Get Admin role
admin_role = get_role_by_name(db, "Admin")

# Assign role
assign_role_to_user(db, admin_user.id, admin_role.id)

db.close()
```

---

## Verification

After creating the admin user, verify it works:

### 1. Login

```bash
POST http://localhost:8000/api/v1/auth/login
{
  "email": "admin@example.com",
  "password": "your_password"
}
```

### 2. Check User Roles

```bash
GET http://localhost:8000/api/v1/roles/users/me/roles
Authorization: Bearer <token>
```

Should return Admin role.

### 3. Check User Permissions

```bash
GET http://localhost:8000/api/v1/roles/users/me/permissions
Authorization: Bearer <token>
```

Should return all permissions.

---

## Troubleshooting

### Error: "Permission not found"
- Run the script again - it will create missing permissions
- Or manually create permissions via API

### Error: "Role not found"
- The script should create the Admin role automatically
- Check if the role exists: `GET /api/v1/roles`

### Error: "User already exists"
- The script will use the existing user
- Or create a new user with different email

### Error: "Cannot delete system role"
- This is expected - Admin role is protected
- You cannot delete system roles

---

## Next steps

After creating the admin user:

1. Log in with admin credentials.
2. Create additional roles as needed and assign permissions.
3. Assign roles to other users via the admin or roles API.
4. Protect endpoints using `require_permission` or `require_role` in dependencies.

---

## Notes

- The Admin role is marked as `is_system_role=True` and cannot be deleted.
- The Admin role is assigned the permissions defined in the script (e.g. read, write, delete, manage_roles, manage_users).
- You can create additional admin users by assigning them the Admin role.
- The script is idempotent; you can run it multiple times safely.
