"""
CRUD operations for Dataset and DatasetSchema models.
"""
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.dataset import Dataset, DatasetSchema


def create_dataset(
    db: Session,
    dataset_id: UUID,
    project_id: UUID,
    name: str,
    raw_csv_path: str,
    parquet_path: Optional[str] = None,
) -> Dataset:
    """Create a dataset and its schema record."""
    try:
        dataset = Dataset(
            id=dataset_id,
            project_id=project_id,
            name=name,
            raw_csv_path=raw_csv_path,
            parquet_path=parquet_path,
        )
        db.add(dataset)
        db.flush()
        schema = DatasetSchema(dataset_id=dataset.id)
        db.add(schema)
        db.commit()
        db.refresh(dataset)
        return dataset
    except Exception:
        db.rollback()
        raise


def get_dataset_by_id(db: Session, dataset_id: UUID) -> Optional[Dataset]:
    """Get dataset by ID."""
    return db.query(Dataset).filter(Dataset.id == dataset_id).first()


def get_dataset_by_project_id(db: Session, project_id: UUID) -> Optional[Dataset]:
    """Get the single dataset for a project (one-to-one)."""
    return db.query(Dataset).filter(Dataset.project_id == project_id).first()


def delete_dataset(db: Session, dataset_id: UUID) -> bool:
    """Delete dataset (cascade deletes schema)."""
    dataset = get_dataset_by_id(db, dataset_id)
    if not dataset:
        return False
    try:
        db.delete(dataset)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
