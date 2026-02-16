"""
Dataset Service Module

Creates datasets from CSV upload or Snowflake table (project has one dataset).
"""
import io
import uuid
from uuid import UUID

from fastapi import HTTPException, status, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.dataset import Dataset
from app.services.dataset_service.crud import (
    create_dataset as _create_dataset,
    get_dataset_by_id as _get_dataset_by_id,
    get_dataset_by_project_id as _get_dataset_by_project_id,
)
from app.services.project_service import ensure_project_owned_by_user
from app.services.file_storage import get_storage_service
from app.services.file_storage.file_upload_service import FileUploadService
from app.services.snowflake_service import SnowflakeConfig, fetch_table_data


def get_dataset_by_id(db: Session, dataset_id: UUID) -> Dataset | None:
    """Get dataset by ID."""
    return _get_dataset_by_id(db, dataset_id)


def get_dataset_by_project(db: Session, project_id: UUID, user_id: UUID) -> Dataset | None:
    """Get dataset for a project; project must belong to user."""
    ensure_project_owned_by_user(db, project_id, user_id)
    return _get_dataset_by_project_id(db, project_id)


def _allowed_extensions() -> list[str]:
    return settings.get_allowed_extensions_list()


def _validate_upload(file: UploadFile, max_size_bytes: int) -> None:
    """Validate file extension and size; raise HTTPException if invalid."""
    allowed = _allowed_extensions()
    suffix = (file.filename or "").lower().rfind(".")
    ext = (file.filename or "")[suffix:] if suffix >= 0 else ""
    if ext not in [e.lower() for e in allowed]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Allowed file types: {allowed}",
        )
    if file.size is not None and file.size > max_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Max size: {settings.MAX_UPLOAD_SIZE_MB} MB",
        )


async def create_dataset_with_upload(
    db: Session,
    project_id: UUID,
    user_id: UUID,
    file: UploadFile,
) -> Dataset:
    """
    Create a dataset for a project and save the uploaded file to storage.
    Project must belong to user. One dataset per project; replaces existing if any.
    """
    ensure_project_owned_by_user(db, project_id, user_id)
    existing = _get_dataset_by_project_id(db, project_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project already has a dataset. Delete it first to replace.",
        )
    _validate_upload(file, settings.MAX_UPLOAD_SIZE_BYTES)
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Max size: {settings.MAX_UPLOAD_SIZE_MB} MB",
        )
    dataset_id = uuid.uuid4()
    upload_svc = FileUploadService()
    file_path = upload_svc.generate_file_path(
        user_id=user_id,
        project_id=project_id,
        dataset_id=dataset_id,
        filename=file.filename or "uploaded_file",
        file_type="csv",
    )
    upload_svc.storage.save_file(
        file_content=content,
        file_path=file_path,
        content_type=file.content_type,
    )
    name = (file.filename or "dataset").rsplit(".", 1)[0] or "dataset"
    return _create_dataset(
        db,
        dataset_id=dataset_id,
        project_id=project_id,
        name=name[:255],
        raw_csv_path=file_path,
        parquet_path=None,
    )


def create_dataset_from_snowflake(
    db: Session,
    project_id: UUID,
    user_id: UUID,
    config: SnowflakeConfig,
    schema_name: str,
    table_name: str,
    dataset_name: str | None = None,
) -> Dataset:
    """
    Create a dataset by fetching data from a Snowflake table (SELECT *), saving to
    storage as CSV. Credentials are not stored. Project must belong to user.
    """
    ensure_project_owned_by_user(db, project_id, user_id)
    existing = _get_dataset_by_project_id(db, project_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project already has a dataset. Delete it first to replace.",
        )
    df = fetch_table_data(config, schema_name, table_name)
    buf = io.BytesIO()
    df.to_csv(buf, index=False)
    content = buf.getvalue()
    if len(content) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Table result too large. Max size: {settings.MAX_UPLOAD_SIZE_MB} MB",
        )
    dataset_id = uuid.uuid4()
    upload_svc = FileUploadService()
    filename = f"{table_name}.csv"
    file_path = upload_svc.generate_file_path(
        user_id=user_id,
        project_id=project_id,
        dataset_id=dataset_id,
        filename=filename,
        file_type="csv",
    )
    upload_svc.storage.save_file(
        file_content=content,
        file_path=file_path,
        content_type="text/csv",
    )
    name = (dataset_name or table_name).strip()[:255] or "dataset"
    return _create_dataset(
        db,
        dataset_id=dataset_id,
        project_id=project_id,
        name=name,
        raw_csv_path=file_path,
        parquet_path=None,
    )


__all__ = [
    "get_dataset_by_id",
    "get_dataset_by_project",
    "create_dataset_with_upload",
    "create_dataset_from_snowflake",
]
