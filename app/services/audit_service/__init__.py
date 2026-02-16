"""
Audit Service Module

Provides audit logging functionality to track all changes to entities.
"""
from typing import Optional, Dict, Any, List
from uuid import UUID
from sqlalchemy.orm import Session
from fastapi import Request

from app.services.audit_service.crud.audit_log_crud import create_audit_log
from app.models.audit_log import ActionType, AuditLog
from app.services.audit_service.utils.change_tracker import get_entity_dict, get_changed_fields


def _get_ip_address(request: Optional[Request]) -> Optional[str]:
    """Extract IP address from request"""
    if not request:
        return None
    # Check for forwarded IP (when behind proxy)
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def _get_user_agent(request: Optional[Request]) -> Optional[str]:
    """Extract user agent from request"""
    if not request:
        return None
    return request.headers.get("User-Agent")


def _get_request_path(request: Optional[Request]) -> Optional[str]:
    """Extract request path from request"""
    if not request:
        return None
    return str(request.url.path)


def log_create(
    db: Session,
    user_id: Optional[UUID],
    entity_type: str,
    entity_id: UUID,
    entity: Any,
    description: Optional[str] = None,
    request: Optional[Request] = None,
    exclude_fields: Optional[List[str]] = None
) -> None:
    """
    Log a CREATE action.
    
    Args:
        db: Database session
        user_id: User who performed the action
        entity_type: Type of entity (e.g., "Project", "Experiment")
        entity_id: UUID of the created entity
        entity: The created entity object
        description: Optional human-readable description
        request: Optional FastAPI Request object for context
        exclude_fields: Optional list of fields to exclude from logging
    """
    new_values = get_entity_dict(entity, exclude_fields)
    
    create_audit_log(
        db=db,
        user_id=user_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=ActionType.CREATE,
        new_values=new_values,
        action_description=description or f"Created {entity_type}",
        ip_address=_get_ip_address(request),
        user_agent=_get_user_agent(request),
        request_path=_get_request_path(request)
    )


def log_update(
    db: Session,
    user_id: Optional[UUID],
    entity_type: str,
    entity_id: UUID,
    old_entity: Any,
    new_entity: Any,
    description: Optional[str] = None,
    request: Optional[Request] = None,
    exclude_fields: Optional[List[str]] = None
) -> None:
    """
    Log an UPDATE action.
    
    Args:
        db: Database session
        user_id: User who performed the action
        entity_type: Type of entity
        entity_id: UUID of the updated entity
        old_entity: Entity state before update
        new_entity: Entity state after update
        description: Optional human-readable description
        request: Optional FastAPI Request object
        exclude_fields: Optional list of fields to exclude from logging
    """
    old_values = get_entity_dict(old_entity, exclude_fields)
    new_values = get_entity_dict(new_entity, exclude_fields)
    changed_fields = get_changed_fields(old_values, new_values)
    
    create_audit_log(
        db=db,
        user_id=user_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=ActionType.UPDATE,
        old_values=old_values,
        new_values=new_values,
        changed_fields=changed_fields,
        action_description=description or f"Updated {entity_type}",
        ip_address=_get_ip_address(request),
        user_agent=_get_user_agent(request),
        request_path=_get_request_path(request)
    )


def log_delete(
    db: Session,
    user_id: Optional[UUID],
    entity_type: str,
    entity_id: UUID,
    entity: Any,
    description: Optional[str] = None,
    request: Optional[Request] = None,
    exclude_fields: Optional[List[str]] = None
) -> None:
    """
    Log a DELETE action.
    
    Args:
        db: Database session
        user_id: User who performed the action
        entity_type: Type of entity
        entity_id: UUID of the deleted entity
        entity: The deleted entity object (before deletion)
        description: Optional human-readable description
        request: Optional FastAPI Request object
        exclude_fields: Optional list of fields to exclude from logging
    """
    old_values = get_entity_dict(entity, exclude_fields)
    
    create_audit_log(
        db=db,
        user_id=user_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=ActionType.DELETE,
        old_values=old_values,
        action_description=description or f"Deleted {entity_type}",
        ip_address=_get_ip_address(request),
        user_agent=_get_user_agent(request),
        request_path=_get_request_path(request)
    )


def log_execute(
    db: Session,
    user_id: Optional[UUID],
    entity_type: str,
    entity_id: UUID,
    description: str,
    metadata: Optional[Dict[str, Any]] = None,
    request: Optional[Request] = None
) -> None:
    """
    Log an EXECUTE action (e.g., model run, login).
    
    Args:
        db: Database session
        user_id: User who performed the action
        entity_type: Type of entity (e.g., "ModelRun", "User")
        entity_id: UUID of the entity
        description: Human-readable description of the action
        metadata: Optional metadata dictionary
        request: Optional FastAPI Request object
    """
    create_audit_log(
        db=db,
        user_id=user_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=ActionType.EXECUTE,
        new_values=metadata,
        action_description=description,
        ip_address=_get_ip_address(request),
        user_agent=_get_user_agent(request),
        request_path=_get_request_path(request)
    )


# Export CRUD functions for direct access if needed
from app.services.audit_service.crud.audit_log_crud import (
    get_audit_log_by_id,
    get_audit_logs_by_entity,
    get_audit_logs_by_user,
    get_audit_logs_by_action,
    count_audit_logs_by_entity,
    count_audit_logs_by_user,
    get_audit_logs_by_date_range,
)

__all__ = [
    # Service functions (main API)
    "log_create",
    "log_update",
    "log_delete",
    "log_execute",
    # CRUD functions (for querying)
    "get_audit_log_by_id",
    "get_audit_logs_by_entity",
    "get_audit_logs_by_user",
    "get_audit_logs_by_action",
    "count_audit_logs_by_entity",
    "count_audit_logs_by_user",
    "get_audit_logs_by_date_range",
    # Models and enums
    "AuditLog",
    "ActionType",
    # Utils
    "get_entity_dict",
    "get_changed_fields",
]

