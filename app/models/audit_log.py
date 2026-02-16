from sqlalchemy import Column, String, DateTime, ForeignKey, Enum as SQLEnum, Text, Index
from sqlalchemy.dialects.postgresql import UUID, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from app.db.session import Base


class ActionType(str, enum.Enum):
    """Types of actions that can be audited"""
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    EXECUTE = "EXECUTE"


class AuditLog(Base):
    """Audit log table to track all changes to entities"""
    __tablename__ = "audit_logs"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # User who performed the action
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    
    # Entity information
    entity_type = Column(String(100), nullable=False, index=True)  # e.g., "Project", "Experiment"
    entity_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    # Action details
    action = Column(SQLEnum(ActionType), nullable=False, index=True)
    action_description = Column(String(500), nullable=True)  # Human-readable description
    
    # Change tracking (using JSON for PostgreSQL compatibility)
    old_values = Column(JSON, nullable=True)  # Before state (for UPDATE/DELETE)
    new_values = Column(JSON, nullable=True)  # After state (for CREATE/UPDATE)
    changed_fields = Column(JSON, nullable=True)  # List of field names that changed
    
    # Request context (optional but useful for security)
    ip_address = Column(String(45), nullable=True)  # IPv4 or IPv6
    user_agent = Column(String(500), nullable=True)
    request_path = Column(String(500), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False, index=True)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id])
    
    # Indexes for common queries
    __table_args__ = (
        # Composite index for entity lookups
        Index('idx_audit_entity', 'entity_type', 'entity_id'),
        # Composite index for user activity
        Index('idx_audit_user_created', 'user_id', 'created_at'),
        # Composite index for action filtering
        Index('idx_audit_action_created', 'action', 'created_at'),
    )