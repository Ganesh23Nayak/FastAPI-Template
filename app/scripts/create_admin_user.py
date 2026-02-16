"""
Script to create an initial admin user with all permissions

Usage:
    python -m app.scripts.create_admin_user
    
    Or from project root:
    python -m backend.app.scripts.create_admin_user
"""
import sys
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).parent.parent.parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.models.user import User
from app.models.role import Role
from app.models.permission import Permission
from app.models.role_permission import RolePermission
from app.models.user_role import UserRole
from app.services.auth_service import create_user, get_user_by_email, get_password_hash
from app.services.role_service.crud import (
    create_role,
    get_role_by_name,
    create_permission,
    get_permission_by_name,
    assign_permission_to_role,
    assign_role_to_user,
    role_has_permission,
)
from app.utils.permissions import Permission as PermissionEnum, get_all_permissions
from app.schemas.auth import SignupRequest
from typing import Dict


def create_all_permissions(db: Session) -> dict:
    """Create all permissions from Permission enum if they don't exist"""
    print("Creating permissions...")
    permissions_map = {}
    permission_categories = {
        "Basic Operations": ["read", "write", "delete"],
        "Administration": ["manage_roles", "assign_roles", "manage_users"],
    }
    
    # Reverse lookup: permission name -> category
    name_to_category = {}
    for category, perms in permission_categories.items():
        for perm in perms:
            name_to_category[perm] = category
    
    for perm_enum in PermissionEnum:
        perm_name = perm_enum.value
        existing = get_permission_by_name(db, perm_name)
        
        if not existing:
            category = name_to_category.get(perm_name, "General")
            permission = create_permission(
                db=db,
                name=perm_name,
                description=f"Permission to {perm_name.replace('_', ' ')}",
                category=category
            )
            permissions_map[perm_name] = permission
            print(f"  ✓ Created permission: {perm_name}")
        else:
            permissions_map[perm_name] = existing
            print(f"  - Permission already exists: {perm_name}")
    
    return permissions_map


def create_default_roles(db: Session, permissions_map: dict) -> Dict[str, Role]:
    """Create default roles: Admin and Member"""
    print("\nCreating default roles...")
    roles = {}
    
    # Admin Role - read, write, delete, manage_roles, manage_users
    admin_role = get_role_by_name(db, "Admin")
    if not admin_role:
        admin_role = create_role(
            db=db,
            name="Admin",
            description="Administrator role with read, write, delete, and management permissions",
            is_system_role=True
        )
        print(f"  ✓ Created Admin role: {admin_role.id}")
    else:
        print(f"  - Admin role already exists: {admin_role.id}")
        admin_role.is_system_role = True
        db.commit()
    
    # Assign permissions to Admin: read, write, delete, manage_roles, assign_roles, manage_users
    admin_permissions = ["read", "write", "delete", "manage_roles", "assign_roles", "manage_users"]
    print("  Assigning permissions to Admin role (read, write, delete, manage_roles, assign_roles, manage_users)...")
    assigned_count = 0
    for perm_name in admin_permissions:
        if perm_name in permissions_map:
            if not role_has_permission(db, admin_role.id, permissions_map[perm_name].id):
                result = assign_permission_to_role(db, admin_role.id, permissions_map[perm_name].id)
                if result:
                    assigned_count += 1
    if assigned_count > 0:
        print(f"  ✓ Assigned {assigned_count} permissions to Admin role")
    else:
        print(f"  - All permissions already assigned to Admin role")
    roles["Admin"] = admin_role
    
    # Member Role - read, write only
    member_role = get_role_by_name(db, "Member")
    if not member_role:
        member_role = create_role(
            db=db,
            name="Member",
            description="Member role with read and write permissions",
            is_system_role=True
        )
        print(f"  ✓ Created Member role: {member_role.id}")
    else:
        print(f"  - Member role already exists: {member_role.id}")
        member_role.is_system_role = True
        db.commit()
    
    # Assign permissions to Member: read, write
    member_permissions = ["read", "write"]
    print("  Assigning permissions to Member role (read, write)...")
    assigned_count = 0
    for perm_name in member_permissions:
        if perm_name in permissions_map:
            if not role_has_permission(db, member_role.id, permissions_map[perm_name].id):
                result = assign_permission_to_role(db, member_role.id, permissions_map[perm_name].id)
                if result:
                    assigned_count += 1
    if assigned_count > 0:
        print(f"  ✓ Assigned {assigned_count} permissions to Member role")
    else:
        print(f"  - All permissions already assigned to Member role")
    roles["Member"] = member_role
    
    return roles


def create_admin_user(db: Session, admin_role: Role, email: str, password: str, name: str | None = None) -> User:
    """Create admin user and assign Admin role. Optionally set full name."""
    print(f"\nCreating admin user: {email}")
    
    existing_user = get_user_by_email(db, email)
    
    if existing_user:
        print(f"  - User already exists: {existing_user.id}")
        if name and not existing_user.name:
            existing_user.name = name
            db.commit()
            db.refresh(existing_user)
        user = existing_user
    else:
        signup_data = SignupRequest(email=email, password=password, name=name or None)
        user = create_user(db, signup_data)
        print(f"  ✓ Created user: {user.id}")
    
    # Assign Admin role to user
    from app.services.role_service.crud.user_role_crud import user_has_role
    if not user_has_role(db, user.id, admin_role.id):
        result = assign_role_to_user(db, user.id, admin_role.id, assigned_by=None)
        if result:
            print(f"  ✓ Assigned Admin role to user")
    else:
        print(f"  - User already has Admin role")
    
    return user


def main():
    """Main function to create admin user"""
    print("=" * 60)
    print("Creating Initial Admin User")
    print("=" * 60)
    
    # Get email and password from user or use defaults
    import getpass
    
    print("\nEnter admin user details:")
    email = input("Email (default: admin@example.com): ").strip() or "admin@example.com"
    name = input("Full name (optional, press Enter to skip): ").strip() or None
    password = getpass.getpass("Password (min 6 characters): ").strip()
    
    if not password:
        print("Error: Password is required")
        return
    
    if len(password) < 6:
        print("Error: Password must be at least 6 characters")
        return
    
    db: Session = SessionLocal()
    
    try:
        # Step 1: Create all permissions
        permissions_map = create_all_permissions(db)
        
        # Step 2: Create default roles (Admin and Member)
        roles = create_default_roles(db, permissions_map)
        admin_role = roles["Admin"]
        
        # Step 3: Create admin user and assign Admin role
        admin_user = create_admin_user(db, admin_role, email, password, name=name)
        
        print("\n" + "=" * 60)
        print("✅ SUCCESS!")
        print("=" * 60)
        print(f"Admin user created:")
        if admin_user.name:
            print(f"  Name: {admin_user.name}")
        print(f"  Email: {admin_user.email}")
        print(f"  User ID: {admin_user.id}")
        print(f"  Role: Admin")
        print(f"\nDefault roles created:")
        print(f"  - Admin: read, write, delete, manage_roles, manage_users")
        print(f"  - Member: read, write")
        print(f"\nYou can now login with this user and manage roles/permissions.")
        print("You can add more permissions later as needed.")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    main()
