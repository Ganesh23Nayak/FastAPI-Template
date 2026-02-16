from typing import List, Optional
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.audit_log import AuditLog, ActionType


def create_audit_log(
    db: Session,
    user_id: Optional[UUID],
    entity_type: str,
    entity_id: UUID,
    action: ActionType,
    old_values: Optional[dict] = None,
    new_values: Optional[dict] = None,
    changed_fields: Optional[List[str]] = None,
    action_description: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    request_path: Optional[str] = None
) -> AuditLog:
    """Create a new audit log entry"""
    audit_log = AuditLog(
        user_id=user_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        old_values=old_values,
        new_values=new_values,
        changed_fields=changed_fields,
        action_description=action_description,
        ip_address=ip_address,
        user_agent=user_agent,
        request_path=request_path
    )
    
    db.add(audit_log)
    db.commit()
    db.refresh(audit_log)
    return audit_log


def get_audit_log_by_id(db: Session, log_id: UUID) -> Optional[AuditLog]:
    """Get an audit log by ID"""
    return db.query(AuditLog).filter(AuditLog.id == log_id).first()


def get_audit_logs_by_entity(
    db: Session,
    entity_type: str,
    entity_id: UUID,
    skip: int = 0,
    limit: int = 100
) -> List[AuditLog]:
    """Get audit logs for a specific entity"""
    return db.query(AuditLog).filter(
        AuditLog.entity_type == entity_type,
        AuditLog.entity_id == entity_id
    ).order_by(desc(AuditLog.created_at)).offset(skip).limit(limit).all()


def get_audit_logs_by_user(
    db: Session,
    user_id: UUID,
    skip: int = 0,
    limit: int = 100
) -> List[AuditLog]:
    """Get audit logs for a specific user"""
    return db.query(AuditLog).filter(
        AuditLog.user_id == user_id
    ).order_by(desc(AuditLog.created_at)).offset(skip).limit(limit).all()


def get_audit_logs_by_action(
    db: Session,
    action: ActionType,
    skip: int = 0,
    limit: int = 100
) -> List[AuditLog]:
    """Get audit logs by action type"""
    return db.query(AuditLog).filter(
        AuditLog.action == action
    ).order_by(desc(AuditLog.created_at)).offset(skip).limit(limit).all()


def count_audit_logs_by_entity(
    db: Session,
    entity_type: str,
    entity_id: UUID
) -> int:
    """Count audit logs for an entity"""
    return db.query(AuditLog).filter(
        AuditLog.entity_type == entity_type,
        AuditLog.entity_id == entity_id
    ).count()


def count_audit_logs_by_user(
    db: Session,
    user_id: UUID
) -> int:
    """Count audit logs for a user"""
    return db.query(AuditLog).filter(
        AuditLog.user_id == user_id
    ).count()


def get_audit_logs_by_date_range(
    db: Session,
    start_date: datetime,
    end_date: datetime,
    skip: int = 0,
    limit: int = 100
) -> List[AuditLog]:
    """Get audit logs within a date range"""
    return db.query(AuditLog).filter(
        AuditLog.created_at >= start_date,
        AuditLog.created_at <= end_date
    ).order_by(desc(AuditLog.created_at)).offset(skip).limit(limit).all()