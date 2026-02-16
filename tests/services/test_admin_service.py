"""Tests for admin_service (add_user and UserAlreadyExistsError)."""
import pytest
from uuid import uuid4

from app.core.exceptions import UserAlreadyExistsError
from app.services.admin_service import add_user
from app.services.role_service import get_role_by_name


def test_add_user_raises_user_already_exists(db_session):
    """add_user raises UserAlreadyExistsError when email already exists."""
    member_role = get_role_by_name(db_session, "Member")
    if not member_role:
        pytest.skip("Member role not found (run create_admin_user)")

    email = "duplicate@test.com"
    add_user(
        db_session,
        email=email,
        password="pass123",
        name="First",
        role_ids=[member_role.id],
    )
    db_session.commit()

    with pytest.raises(UserAlreadyExistsError) as exc_info:
        add_user(
            db_session,
            email=email,
            password="other456",
            name="Second",
            role_ids=[member_role.id],
        )
    assert exc_info.value.email == email
    assert "already exists" in str(exc_info.value).lower()
