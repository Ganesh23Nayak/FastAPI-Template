"""
Pytest configuration and shared fixtures for NovoPlan backend tests.

- Overrides get_db so each test runs in a transaction that is rolled back (no persisted data).
- Provides client (TestClient) and db session for integration tests.
"""
import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fastapi.testclient import TestClient

# Load test env first if present (optional)
_env_file = os.path.join(os.path.dirname(__file__), "..", ".env")
if os.path.isfile(_env_file):
    from dotenv import load_dotenv
    load_dotenv(_env_file)

from app.main import app
from app.db import get_db
from app.db.session import Base
from app.core.config import settings
from app.core.middleware import clear_rate_limit_store


def _get_test_engine():
    """Use same DB as dev; tests use transaction rollback so data is not persisted."""
    return create_engine(
        settings.DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
    )


_test_engine = _get_test_engine()
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_test_engine)


def _get_test_db():
    """Generator that yields a DB session. Used to override get_db in the app."""
    connection = _test_engine.connect()
    transaction = connection.begin()
    session = TestSessionLocal(bind=connection)
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture(autouse=True)
def _clear_rate_limit():
    """Clear rate limit store before each test so auth tests do not get 429."""
    clear_rate_limit_store()
    yield


@pytest.fixture(scope="session")
def ensure_roles_exist():
    """Ensure default roles (Member, Admin) and permissions exist so auth/role tests pass."""
    from app.db.session import SessionLocal
    from app.scripts.create_admin_user import create_all_permissions, create_default_roles

    session = SessionLocal()
    try:
        permissions_map = create_all_permissions(session)
        create_default_roles(session, permissions_map)
        session.commit()
    finally:
        session.close()


@pytest.fixture(scope="function")
def db_session(ensure_roles_exist):
    """Provide a DB session for the current test. Transaction is rolled back after the test."""
    connection = _test_engine.connect()
    transaction = connection.begin()
    session = TestSessionLocal(bind=connection)
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture(scope="function")
def client(db_session):
    """TestClient with get_db overridden to use the test session (rollback after each test)."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass  # rollback handled by db_session fixture

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture(scope="function")
def admin_token(client, db_session):
    """
    Create an admin user in the test DB session and return Bearer token.
    Uses same session as client so login sees the user (no commit).
    """
    from app.models.user import User
    from app.models.user_role import UserRole
    from app.services.auth_service import get_password_hash
    from app.services.role_service import get_role_by_name

    email = "admin@test.com"
    password = "adminpass123"
    user = User(
        email=email,
        password=get_password_hash(password),
        provider="local",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()
    admin_role = get_role_by_name(db_session, "Admin")
    if not admin_role:
        raise RuntimeError("Admin role not found - ensure create_admin_user was run or ensure_roles_exist fixture ran")
    ur = UserRole(user_id=user.id, role_id=admin_role.id)
    db_session.add(ur)
    db_session.flush()

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    return login.json()["access_token"]
