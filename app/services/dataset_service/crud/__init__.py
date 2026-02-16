"""
CRUD operations for dataset service.
"""
from .dataset_crud import (
    create_dataset,
    get_dataset_by_id,
    get_dataset_by_project_id,
    delete_dataset,
)

__all__ = [
    "create_dataset",
    "get_dataset_by_id",
    "get_dataset_by_project_id",
    "delete_dataset",
]
