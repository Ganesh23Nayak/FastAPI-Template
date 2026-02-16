from app.core.config import settings
from .storage_interface import StorageInterface
from .local_storage import LocalStorage
# from .s3_storage import S3Storage  # Uncomment when implementing
# from .gcp_storage import GCPStorage  # Uncomment when implementing


def get_storage_service() -> StorageInterface:
    """
    Factory function to get the appropriate storage service based on config
    
    Returns:
        StorageInterface implementation
    """
    storage_type = settings.STORAGE_TYPE.lower()
    
    if storage_type == "local":
        return LocalStorage()
    elif storage_type == "s3":
        # return S3Storage(bucket_name=settings.S3_BUCKET_NAME)
        raise NotImplementedError("S3 storage not yet implemented")
    elif storage_type == "gcp":
        # return GCPStorage(bucket_name=settings.GCP_BUCKET_NAME)
        raise NotImplementedError("GCP storage not yet implemented")
    else:
        raise ValueError(f"Unknown storage type: {storage_type}")


