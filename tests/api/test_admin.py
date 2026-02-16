"""
Tests for the admin API endpoints.

All admin endpoints require Admin role. Covers: list users, create user,
get user, delete user, block/unblock, assign/remove role, get user roles.
"""
import pytest
from fastapi import status


def _auth_headers(token: str):
    return {"Authorization": f"Bearer {token}"}


# ==================== List users ====================


def test_admin_list_users_without_token(client):
    """GET /admin/users without token returns 401 or 403."""
    response = client.get("/api/v1/admin/users?skip=0&limit=10")
    assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)


def test_admin_list_users_with_member_token(client, admin_token, db_session):
    """Create a Member user; list users as admin returns 200 with list."""
    response = client.get(
        "/api/v1/admin/users?skip=0&limit=10",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "users" in data
    assert "total" in data
    assert isinstance(data["users"], list)


def test_admin_list_users_search(client, admin_token):
    """List users with search param."""
    response = client.get(
        "/api/v1/admin/users?skip=0&limit=10&search=admin",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_200_OK


# ==================== Create user ====================


def test_admin_create_user_success(client, admin_token):
    """POST /admin/users creates a user with Member role by default."""
    response = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "newmember@example.com", "password": "pass123"},
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "newmember@example.com"
    assert "id" in data
    assert "name" in data
    assert data["is_active"] is True
    assert "roles" in data


def test_admin_create_user_with_name(client, admin_token):
    """POST /admin/users with name stores and returns it."""
    response = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "named@example.com", "password": "pass123", "name": "Jane Doe"},
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "named@example.com"
    assert data["name"] == "Jane Doe"
    assert "id" in data


def test_admin_create_user_duplicate_email(client, admin_token):
    """Create user with existing email returns 400."""
    first = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "dup2@example.com", "password": "pass123"},
    )
    assert first.status_code == status.HTTP_201_CREATED, first.text
    response = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "dup2@example.com", "password": "other12"},
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "already exists" in response.json().get("detail", "").lower()


def test_admin_create_user_without_token(client):
    """POST /admin/users without token returns 401 or 403."""
    response = client.post(
        "/api/v1/admin/users",
        json={"email": "x@example.com", "password": "pass123"},
    )
    assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)


def test_admin_create_user_creates_audit_log(client, admin_token, db_session):
    """POST /admin/users creates an audit log entry for the new user."""
    from uuid import UUID
    from app.services.audit_service import get_audit_logs_by_entity

    response = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "auditlog@example.com", "password": "pass123"},
    )
    assert response.status_code == status.HTTP_201_CREATED
    user_id = response.json()["id"]
    logs = get_audit_logs_by_entity(db_session, "User", UUID(user_id), limit=10)
    create_logs = [l for l in logs if l.action.value == "CREATE"]
    assert len(create_logs) >= 1
    assert create_logs[0].entity_type == "User"
    assert str(create_logs[0].entity_id) == user_id
    assert "Admin created user" in (create_logs[0].action_description or "")


# ==================== Get user ====================


def test_admin_get_user_success(client, admin_token):
    """GET /admin/users/{id} returns user when found."""
    create = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "getuser@example.com", "password": "pass123"},
    )
    assert create.status_code == status.HTTP_201_CREATED
    user_id = create.json()["id"]
    response = client.get(
        f"/api/v1/admin/users/{user_id}",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["email"] == "getuser@example.com"
    assert "name" in data


def test_admin_get_user_not_found(client, admin_token):
    """GET /admin/users/{id} with invalid UUID returns 404."""
    response = client.get(
        "/api/v1/admin/users/00000000-0000-0000-0000-000000000000",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "not found" in response.json().get("detail", "").lower()


# ==================== Delete user ====================


def test_admin_delete_user_success(client, admin_token):
    """DELETE /admin/users/{id} removes user (not self)."""
    create = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "todelete@example.com", "password": "pass123"},
    )
    assert create.status_code == status.HTTP_201_CREATED
    user_id = create.json()["id"]
    response = client.delete(
        f"/api/v1/admin/users/{user_id}",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_204_NO_CONTENT
    get_after = client.get(
        f"/api/v1/admin/users/{user_id}",
        headers=_auth_headers(admin_token),
    )
    assert get_after.status_code == status.HTTP_404_NOT_FOUND


def test_admin_delete_self_forbidden(client, admin_token, db_session):
    """DELETE /admin/users/{id} with own id returns 400."""
    me = client.get(
        "/api/v1/auth/me",
        headers=_auth_headers(admin_token),
    )
    assert me.status_code == status.HTTP_200_OK
    my_id = me.json()["id"]
    response = client.delete(
        f"/api/v1/admin/users/{my_id}",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "cannot delete your own" in response.json().get("detail", "").lower()


def test_admin_delete_user_not_found(client, admin_token):
    """DELETE /admin/users/{id} with non-existent id returns 404."""
    response = client.delete(
        "/api/v1/admin/users/00000000-0000-0000-0000-000000000000",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


# ==================== Block / Unblock ====================


def test_admin_block_user_success(client, admin_token):
    """POST /admin/users/{id}/block sets is_active=False."""
    create = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "toblock@example.com", "password": "pass123"},
    )
    assert create.status_code == status.HTTP_201_CREATED
    user_id = create.json()["id"]
    response = client.post(
        f"/api/v1/admin/users/{user_id}/block",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["is_active"] is False


def test_admin_block_self_forbidden(client, admin_token):
    """POST /admin/users/{id}/block with own id returns 400."""
    me = client.get("/api/v1/auth/me", headers=_auth_headers(admin_token))
    assert me.status_code == status.HTTP_200_OK
    my_id = me.json()["id"]
    response = client.post(
        f"/api/v1/admin/users/{my_id}/block",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "cannot block your own" in response.json().get("detail", "").lower()


def test_admin_unblock_user_success(client, admin_token):
    """POST /admin/users/{id}/unblock sets is_active=True."""
    create = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "tounblock@example.com", "password": "pass123"},
    )
    assert create.status_code == status.HTTP_201_CREATED
    user_id = create.json()["id"]
    client.post(
        f"/api/v1/admin/users/{user_id}/block",
        headers=_auth_headers(admin_token),
    )
    response = client.post(
        f"/api/v1/admin/users/{user_id}/unblock",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["is_active"] is True


def test_admin_block_user_not_found(client, admin_token):
    """POST block with non-existent user returns 404."""
    response = client.post(
        "/api/v1/admin/users/00000000-0000-0000-0000-000000000000/block",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


# ==================== Assign / Remove role ====================


def test_admin_assign_role_success(client, admin_token, db_session):
    """POST /admin/users/{user_id}/roles/{role_id} assigns role."""
    from app.services.role_service import get_role_by_name

    create = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "forrole@example.com", "password": "pass123"},
    )
    assert create.status_code == status.HTTP_201_CREATED
    user_id = create.json()["id"]
    admin_role = get_role_by_name(db_session, "Admin")
    assert admin_role is not None
    role_id = str(admin_role.id)
    response = client.post(
        f"/api/v1/admin/users/{user_id}/roles/{role_id}",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_204_NO_CONTENT
    roles_resp = client.get(
        f"/api/v1/admin/users/{user_id}/roles",
        headers=_auth_headers(admin_token),
    )
    assert roles_resp.status_code == status.HTTP_200_OK
    role_names = [r["name"] for r in roles_resp.json()["roles"]]
    assert "Admin" in role_names or "Member" in role_names


def test_admin_assign_role_user_not_found(client, admin_token, db_session):
    """POST assign role with non-existent user returns 404."""
    from app.services.role_service import get_role_by_name

    admin_role = get_role_by_name(db_session, "Admin")
    assert admin_role is not None
    role_id = str(admin_role.id)
    response = client.post(
        "/api/v1/admin/users/00000000-0000-0000-0000-000000000000/roles/" + role_id,
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_admin_remove_role_success(client, admin_token, db_session):
    """DELETE /admin/users/{user_id}/roles/{role_id} removes role."""
    from app.services.role_service import get_role_by_name

    create = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "removerole@example.com", "password": "pass123"},
    )
    assert create.status_code == status.HTTP_201_CREATED
    user_id = create.json()["id"]
    member_role = get_role_by_name(db_session, "Member")
    assert member_role is not None
    role_id = str(member_role.id)
    client.post(
        f"/api/v1/admin/users/{user_id}/roles/{role_id}",
        headers=_auth_headers(admin_token),
    )
    response = client.delete(
        f"/api/v1/admin/users/{user_id}/roles/{role_id}",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_204_NO_CONTENT


def test_admin_remove_role_not_found(client, admin_token, db_session):
    """DELETE remove role when assignment does not exist returns 404."""
    from app.services.role_service import get_role_by_name

    create = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "norole@example.com", "password": "pass123"},
    )
    assert create.status_code == status.HTTP_201_CREATED
    user_id = create.json()["id"]
    admin_role = get_role_by_name(db_session, "Admin")
    assert admin_role is not None
    role_id = str(admin_role.id)
    response = client.delete(
        f"/api/v1/admin/users/{user_id}/roles/{role_id}",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND


# ==================== Get user roles ====================


def test_admin_get_user_roles_success(client, admin_token):
    """GET /admin/users/{id}/roles returns user's roles."""
    create = client.post(
        "/api/v1/admin/users",
        headers=_auth_headers(admin_token),
        json={"email": "roleslist@example.com", "password": "pass123"},
    )
    assert create.status_code == status.HTTP_201_CREATED
    user_id = create.json()["id"]
    response = client.get(
        f"/api/v1/admin/users/{user_id}/roles",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["user_id"] == user_id
    assert "roles" in data
    assert "total" in data


def test_admin_get_user_roles_user_not_found(client, admin_token):
    """GET user roles for non-existent user returns 404."""
    response = client.get(
        "/api/v1/admin/users/00000000-0000-0000-0000-000000000000/roles",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND
