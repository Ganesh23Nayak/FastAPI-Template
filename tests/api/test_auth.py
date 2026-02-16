"""
Tests for the auth API endpoints.

Covers: register, login, token (OAuth2 form), /me, logout, and error cases.
"""
from fastapi import status


# ==================== Registration ====================

def test_register_success(client):
    """Register a new user with valid email and password."""
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "newuser@example.com", "password": "securepass123"},
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert "id" in data
    assert "name" in data
    assert "created_at" in data
    assert "updated_at" in data
    assert "password" not in data


def test_register_with_name(client):
    """Register with name stores and returns it."""
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "nameduser@example.com", "password": "securepass123", "name": "John Doe"},
    )
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == "nameduser@example.com"
    assert data["name"] == "John Doe"
    assert "id" in data


def test_register_duplicate_email(client):
    """Register with an email that already exists returns 400."""
    client.post(
        "/api/v1/auth/register",
        json={"email": "dup@example.com", "password": "pass123"},
    )
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "dup@example.com", "password": "otherpass"},
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "already registered" in response.json().get("detail", "").lower()


def test_register_invalid_email(client):
    """Register with invalid email returns 422."""
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": "pass123"},
    )
    # 422 Unprocessable Content (validation error)
    assert response.status_code == 422


def test_register_short_password(client):
    """Register with password shorter than 6 characters returns 422."""
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.com", "password": "12345"},
    )
    assert response.status_code == 422


# ==================== Login (JSON) ====================

def test_login_success(client):
    """Login with correct credentials returns access token."""
    client.post(
        "/api/v1/auth/register",
        json={"email": "loginuser@example.com", "password": "mypassword"},
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "loginuser@example.com", "password": "mypassword"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data
    assert data.get("token_type") == "bearer"


def test_login_wrong_password(client):
    """Login with wrong password returns 401."""
    client.post(
        "/api/v1/auth/register",
        json={"email": "wrongpass@example.com", "password": "correct"},
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "wrongpass@example.com", "password": "wrong"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert "incorrect" in response.json().get("detail", "").lower()


def test_login_nonexistent_email(client):
    """Login with non-existent email returns 401."""
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "any"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_login_blocked_user_returns_401(client, admin_token):
    """Login with correct password but blocked user returns 401 (same as wrong password)."""
    create = client.post(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"email": "blocked@example.com", "password": "pass123"},
    )
    assert create.status_code == status.HTTP_201_CREATED
    user_id = create.json()["id"]
    client.post(
        f"/api/v1/admin/users/{user_id}/block",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "blocked@example.com", "password": "pass123"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ==================== Token (OAuth2 form) ====================

def test_token_success(client):
    """OAuth2 token endpoint with form data returns access token."""
    client.post(
        "/api/v1/auth/register",
        json={"email": "tokenuser@example.com", "password": "formpass"},
    )
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "tokenuser@example.com", "password": "formpass"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data
    assert data.get("token_type") == "bearer"


def test_token_wrong_credentials(client):
    """OAuth2 token with wrong credentials returns 401."""
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "unknown@example.com", "password": "wrong"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ==================== /me (current user) ====================

def test_me_success(client):
    """GET /me with valid Bearer token returns user info."""
    client.post(
        "/api/v1/auth/register",
        json={"email": "meuser@example.com", "password": "pass123"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "meuser@example.com", "password": "pass123"},
    )
    token = login.json()["access_token"]
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["email"] == "meuser@example.com"
    assert "id" in data
    assert "name" in data
    assert data.get("provider") == "local"
    assert "created_at" in data


def test_me_without_token(client):
    """GET /me without Authorization header returns 401 or 403."""
    response = client.get("/api/v1/auth/me")
    assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)


def test_me_invalid_token(client):
    """GET /me with invalid token returns 401."""
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ==================== Logout ====================

def test_logout_success(client):
    """POST /logout with valid token returns 200."""
    client.post(
        "/api/v1/auth/register",
        json={"email": "logoutuser@example.com", "password": "pass123"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "logoutuser@example.com", "password": "pass123"},
    )
    token = login.json()["access_token"]
    response = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == status.HTTP_200_OK
    assert "logged out" in response.json().get("message", "").lower()


def test_logout_without_token(client):
    """POST /logout without token returns 401 or 403."""
    response = client.post("/api/v1/auth/logout")
    assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)


# ==================== Flow: register -> login -> me ====================

def test_full_auth_flow(client):
    """Register, login, then call /me with the token."""
    # Register
    r1 = client.post(
        "/api/v1/auth/register",
        json={"email": "flow@example.com", "password": "flowpass"},
    )
    assert r1.status_code == status.HTTP_201_CREATED
    # Login
    r2 = client.post(
        "/api/v1/auth/login",
        json={"email": "flow@example.com", "password": "flowpass"},
    )
    assert r2.status_code == status.HTTP_200_OK
    token = r2.json()["access_token"]
    # Me
    r3 = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r3.status_code == status.HTTP_200_OK
    assert r3.json()["email"] == "flow@example.com"
