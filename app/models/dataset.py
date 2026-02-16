from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.db.session import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, unique=True)
    name = Column(String(255), nullable=False)
    raw_csv_path = Column(String(500), nullable=False)  # Immutable
    parquet_path = Column(String(500), nullable=True)  # Optimized read format
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    project = relationship("Project", back_populates="dataset")
    schema = relationship("DatasetSchema", back_populates="dataset", uselist=False, cascade="all, delete-orphan")


class DatasetSchema(Base):
    __tablename__ = "dataset_schema"
    
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id"), primary_key=True)
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    dataset = relationship("Dataset", back_populates="schema")