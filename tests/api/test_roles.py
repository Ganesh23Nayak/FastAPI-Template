"""
Tests for the roles API endpoints.

Covers: list roles, get role by ID (with and without auth), users/me/roles.
All role read endpoints require any authenticated user.
"""
from fastapi import status


def _auth_headers(token: str):
    return {"Authorization": f"Bearer {token}"}


# ==================== List roles ====================


def test_roles_list_without_token(client):
    """GET /roles without token returns 401 or 403."""
    response = client.get("/api/v1/roles?skip=0&limit=10")
    assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)


def test_roles_list_with_token(client, admin_token):
    """GET /roles with valid token returns 200 and list of roles."""
    response = client.get(
        "/api/v1/roles?skip=0&limit=10",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "roles" in data
    assert "total" in data
    assert isinstance(data["roles"], list)
    assert data["total"] >= 0
    for role in data["roles"]:
        assert "id" in role
        assert "name" in role
        assert "permissions" in role


def test_roles_list_with_member_token(client, db_session):
    """GET /roles with a non-admin (Member) token still returns 200."""
    from app.models.user import User
    from app.models.user_role import UserRole
    from app.services.auth_service import get_password_hash
    from app.services.role_service import get_role_by_name

    user = User(
        email="memberroles@example.com",
        password=get_password_hash("memberpass"),
        provider="local",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    member_role = get_role_by_name(db_session, "Member")
    assert member_role is not None
    db_session.add(UserRole(user_id=user.id, role_id=member_role.id))
    db_session.flush()

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "memberroles@example.com", "password": "memberpass"},
    )
    assert login.status_code == status.HTTP_200_OK
    token = login.json()["access_token"]

    response = client.get(
        "/api/v1/roles?skip=0&limit=10",
        headers=_auth_headers(token),
    )
    assert response.status_code == status.HTTP_200_OK
    assert "roles" in response.json()


# ==================== Get role by ID ====================


def test_roles_get_by_id_success(client, admin_token, db_session):
    """GET /roles/{id} with valid id returns role."""
    from app.services.role_service import get_role_by_name

    admin_role = get_role_by_name(db_session, "Admin")
    assert admin_role is not None
    role_id = str(admin_role.id)
    response = client.get(
        f"/api/v1/roles/{role_id}",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == role_id
    assert data["name"] == "Admin"
    assert "permissions" in data


def test_roles_get_by_id_not_found(client, admin_token):
    """GET /roles/{id} with non-existent id returns 404."""
    response = client.get(
        "/api/v1/roles/00000000-0000-0000-0000-000000000000",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "not found" in response.json().get("detail", "").lower()


def test_roles_get_by_id_without_token(client, db_session):
    """GET /roles/{id} without token returns 401 or 403."""
    from app.services.role_service import get_role_by_name

    admin_role = get_role_by_name(db_session, "Admin")
    assert admin_role is not None
    role_id = str(admin_role.id)
    response = client.get(f"/api/v1/roles/{role_id}")
    assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)


# ==================== Users me roles ====================


def test_roles_users_me_roles_success(client, admin_token):
    """GET /roles/users/me/roles returns current user's roles."""
    response = client.get(
        "/api/v1/roles/users/me/roles",
        headers=_auth_headers(admin_token),
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "user_id" in data
    assert "roles" in data
    assert "total" in data
    role_names = [r["name"] for r in data["roles"]]
    assert "Admin" in role_names


def test_roles_users_me_roles_without_token(client):
    """GET /roles/users/me/roles without token returns 401 or 403."""
    response = client.get("/api/v1/roles/users/me/roles")
    assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)
