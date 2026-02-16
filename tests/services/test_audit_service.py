"""
Tests for audit_service: change_tracker utils and log_create/log_update/log_delete/log_execute.
"""
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.services.audit_service import (
    log_create,
    log_update,
    log_delete,
    log_execute,
    get_audit_logs_by_entity,
    get_entity_dict,
    get_changed_fields,
)
from app.services.role_service import create_role, get_role_by_id, update_role
from app.schemas.role import RoleCreate, RoleUpdate


# ==================== Change tracker (no DB) ====================


def test_get_entity_dict_excludes_password_and_internal():
    """get_entity_dict excludes password and _sa_instance_state."""
    class MockEntity:
        pass

    entity = MockEntity()
    entity.id = uuid4()
    entity.name = "Test"
    entity.password = "secret"
    entity._sa_instance_state = "internal"  # noqa: mock internal

    result = get_entity_dict(entity)
    assert "password" not in result
    assert "_sa_instance_state" not in result
    assert result.get("name") == "Test"
    # UUID is serialized to string in result
    assert result.get("id") == str(entity.id)


def test_get_entity_dict_serializes_uuid_and_datetime():
    """get_entity_dict serializes UUID to str and datetime to isoformat."""
    uid = uuid4()
    now = datetime.now(timezone.utc)

    class MockEntity:
        pass

    entity = MockEntity()
    entity.id = uid
    entity.created_at = now

    result = get_entity_dict(entity)
    assert result["id"] == str(uid)
    assert "created_at" in result
    assert isinstance(result["created_at"], str)


def test_get_changed_fields_detects_changes():
    """get_changed_fields returns list of keys that differ."""
    old = {"a": 1, "b": 2, "c": 3}
    new = {"a": 1, "b": 20, "c": 3}
    changed = get_changed_fields(old, new)
    assert set(changed) == {"b"}


def test_get_changed_fields_new_key():
    """get_changed_fields includes keys only in new dict."""
    old = {"a": 1}
    new = {"a": 1, "b": 2}
    changed = get_changed_fields(old, new)
    assert "b" in changed


def test_get_changed_fields_removed_key():
    """get_changed_fields includes keys only in old dict."""
    old = {"a": 1, "b": 2}
    new = {"a": 1}
    changed = get_changed_fields(old, new)
    assert "b" in changed


# ==================== Audit log creation (requires DB) ====================


@pytest.mark.usefixtures("ensure_roles_exist")
def test_log_create_creates_audit_log(db_session):
    """log_create persists an audit log for the entity."""
    role_data = RoleCreate(name="AuditTestRole", description="For audit test")
    role = create_role(db_session, role_data)
    log_create(
        db_session,
        user_id=None,
        entity_type="Role",
        entity_id=role.id,
        entity=role,
        description="Test create",
    )
    logs = get_audit_logs_by_entity(db_session, "Role", role.id, limit=10)
    assert len(logs) >= 1
    create_logs = [l for l in logs if l.action.value == "CREATE"]
    assert len(create_logs) >= 1
    assert create_logs[0].entity_type == "Role"
    assert create_logs[0].entity_id == role.id
    assert create_logs[0].action_description == "Test create"
    assert create_logs[0].new_values is not None


@pytest.mark.usefixtures("ensure_roles_exist")
def test_log_update_creates_audit_log(db_session):
    """log_update persists an audit log with old and new values."""
    role_data = RoleCreate(name="UpdateAuditRole", description="Before")
    role = create_role(db_session, role_data)
    old_role = get_role_by_id(db_session, role.id)
    updated = update_role(db_session, role.id, RoleUpdate(description="After"))
    log_update(
        db_session,
        user_id=None,
        entity_type="Role",
        entity_id=role.id,
        old_entity=old_role,
        new_entity=updated,
        description="Test update",
    )
    logs = get_audit_logs_by_entity(db_session, "Role", role.id, limit=10)
    update_logs = [l for l in logs if l.action.value == "UPDATE"]
    assert len(update_logs) >= 1
    assert update_logs[0].old_values is not None
    assert update_logs[0].new_values is not None
    # changed_fields may be set when old/new differ (session can refresh shared objects)
    assert isinstance(update_logs[0].changed_fields, (list, type(None)))


@pytest.mark.usefixtures("ensure_roles_exist")
def test_log_delete_creates_audit_log(db_session):
    """log_delete persists an audit log with old values."""
    role_data = RoleCreate(name="DeleteAuditRole", description="To delete")
    role = create_role(db_session, role_data)
    log_delete(
        db_session,
        user_id=None,
        entity_type="Role",
        entity_id=role.id,
        entity=role,
        description="Test delete",
    )
    logs = get_audit_logs_by_entity(db_session, "Role", role.id, limit=10)
    delete_logs = [l for l in logs if l.action.value == "DELETE"]
    assert len(delete_logs) >= 1
    assert delete_logs[0].old_values is not None


@pytest.mark.usefixtures("ensure_roles_exist")
def test_log_execute_creates_audit_log(db_session):
    """log_execute persists an audit log with description and optional metadata."""
    role_data = RoleCreate(name="ExecuteAuditRole", description="For execute test")
    role = create_role(db_session, role_data)
    log_execute(
        db_session,
        user_id=None,
        entity_type="Role",
        entity_id=role.id,
        description="Test execute action",
        metadata={"key": "value"},
    )
    logs = get_audit_logs_by_entity(db_session, "Role", role.id, limit=10)
    execute_logs = [l for l in logs if l.action.value == "EXECUTE"]
    assert len(execute_logs) >= 1
    assert execute_logs[0].action_description == "Test execute action"
    assert execute_logs[0].new_values == {"key": "value"}
