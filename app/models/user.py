from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Boolean,
    Text,
    ForeignKey
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.db.session import Base



class User(Base):
    __tablename__ = "users"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=True)  # Full name; from SSO (e.g. displayName) or set on register/admin
    email = Column(String(255), unique=True, nullable=False)
    password = Column(String(255), nullable=True)  # Nullable for SSO users
    provider = Column(String(50), nullable=True)  # 'local', 'microsoft', 'google', etc.
    provider_id = Column(String(255), nullable=True)  # User ID from SSO provider
    is_active = Column(Boolean, default=True, nullable=False)  # False = blocked by admin
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    user_roles = relationship("UserRole", back_populates="user", foreign_keys="UserRole.user_id", cascade="all, delete-orphan")
    
    projects = relationship("Project", back_populates="user", cascade="all, delete-orphan")
