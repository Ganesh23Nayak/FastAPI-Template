"""
Pydantic schemas for Audit Log (for API responses when audit APIs are added).
"""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ActionType(str, Enum):
    """Types of actions that can be audited"""
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    EXECUTE = "EXECUTE"


class AuditLogBase(BaseModel):
    """Base schema for audit log"""
    entity_type: str
    entity_id: UUID
    action: ActionType
    action_description: Optional[str] = None
    old_values: Optional[Dict[str, Any]] = None
    new_values: Optional[Dict[str, Any]] = None
    changed_fields: Optional[List[str]] = None


class AuditLogResponse(AuditLogBase):
    """Schema for audit log API response"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: Optional[UUID] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    request_path: Optional[str] = None
    created_at: datetime
