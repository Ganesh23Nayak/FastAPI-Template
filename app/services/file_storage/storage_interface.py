from abc import ABC, abstractmethod
from typing import Optional


class StorageInterface(ABC):
    """Abstract interface for file storage backends"""
    
    @abstractmethod
    def save_file(
        self,
        file_content: bytes,
        file_path: str,
        content_type: Optional[str] = None
    ) -> str:
        """
        Save file to storage
        
        Args:
            file_content: File content as bytes
            file_path: Relative path where file should be stored
            content_type: MIME type of the file
            
        Returns:
            Full path/URL to the saved file
        """
        pass
    
    @abstractmethod
    def get_file(self, file_path: str) -> bytes:
        """
        Retrieve file from storage
        
        Args:
            file_path: Path to the file
            
        Returns:
            File content as bytes
        """
        pass
    
    @abstractmethod
    def file_exists(self, file_path: str) -> bool:
        """
        Check if file exists
        
        Args:
            file_path: Path to the file
            
        Returns:
            True if exists, False otherwise
        """
        pass
    
    @abstractmethod
    def get_file_url(self, file_path: str) -> str:
        """
        Get URL/path to access the file
        
        Args:
            file_path: Path to the file
            
        Returns:
            URL or path to access the file
        """
        pass
    
    def delete_file(self, file_path: str) -> bool:
        """
        Delete file from storage and clean up empty parent directories/folders
        
        This method:
        1. Deletes the file using _delete_file_impl
        2. Cleans up empty parent directories/folders (if applicable)
        
        Args:
            file_path: Path to the file to delete
            
        Returns:
            True if deleted, False otherwise
        """
        result = self._delete_file_impl(file_path)
        if result:
            # Clean up empty parent directories/folders
            self._cleanup_empty_folders(file_path)
        return result
    
    @abstractmethod
    def _delete_file_impl(self, file_path: str) -> bool:
        """
        Internal implementation of file deletion (without cleanup)
        
        Args:
            file_path: Path to the file to delete
            
        Returns:
            True if deleted, False otherwise
        """
        pass
    
    def _cleanup_empty_folders(self, file_path: str) -> None:
        """
        Clean up empty parent directories/folders after file deletion
        
        This is a default implementation that can be overridden by storage backends.
        For cloud storage (S3/GCP), folders are just prefixes, so this may be a no-op
        or check for remaining objects with the prefix.
        
        Args:
            file_path: Path of the deleted file
        """
        pass
    
    def cleanup_folder(self, folder_path: str) -> bool:
        """
        Clean up an empty folder/directory if it exists and is empty
        
        This method should check if the folder exists and is empty,
        then remove it if applicable. For cloud storage, this may
        check if any objects exist with the folder prefix.
        
        Args:
            folder_path: Path to the folder to clean up
            
        Returns:
            True if folder was cleaned up, False otherwise
        """
        return False


