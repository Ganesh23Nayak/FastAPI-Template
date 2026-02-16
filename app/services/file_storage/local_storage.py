import os
from pathlib import Path
from typing import Optional

from app.core.config import settings
from .storage_interface import StorageInterface


class LocalStorage(StorageInterface):
    """Local filesystem storage implementation"""
    
    def __init__(self, base_path: Optional[str] = None):
        """
        Initialize local storage
        
        Args:
            base_path: Base directory for storage. If None, uses STORAGE_PATH from config
        """
        self.base_path = Path(base_path or settings.STORAGE_PATH)
        self._ensure_directory_exists(self.base_path)
    
    def _ensure_directory_exists(self, path: Path) -> None:
        """Ensure directory exists, create if it doesn't"""
        path.mkdir(parents=True, exist_ok=True)
    
    def _get_full_path(self, file_path: str) -> Path:
        """Get full filesystem path for a file"""
        # Normalize path to prevent directory traversal
        normalized_path = Path(file_path).as_posix()
        if normalized_path.startswith('/') or '..' in normalized_path:
            raise ValueError(f"Invalid file path: {file_path}")
        
        full_path = self.base_path / normalized_path
        # Ensure the full path is within base_path
        try:
            full_path.resolve().relative_to(self.base_path.resolve())
        except ValueError:
            raise ValueError(f"File path outside storage directory: {file_path}")
        
        return full_path
    
    def save_file(
        self,
        file_content: bytes,
        file_path: str,
        content_type: Optional[str] = None
    ) -> str:
        """Save file to local storage"""
        full_path = self._get_full_path(file_path)
        
        # Create parent directories if they don't exist
        self._ensure_directory_exists(full_path.parent)
        
        # Write file
        with open(full_path, 'wb') as f:
            f.write(file_content)
        
        # Return relative path (for database storage)
        return file_path
    
    def get_file(self, file_path: str) -> bytes:
        """Retrieve file from local storage"""
        full_path = self._get_full_path(file_path)
        
        if not full_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        with open(full_path, 'rb') as f:
            return f.read()
    
    def _delete_file_impl(self, file_path: str) -> bool:
        """Internal implementation: Delete file from local storage"""
        full_path = self._get_full_path(file_path)
        
        if not full_path.exists():
            return False
        
        try:
            # Delete the file
            full_path.unlink()
            return True
        except Exception:
            return False
    
    def _cleanup_empty_folders(self, file_path: str) -> None:
        """Clean up empty parent directories after file deletion"""
        full_path = self._get_full_path(file_path)
        self._cleanup_empty_directories(full_path.parent)
    
    def cleanup_folder(self, folder_path: str) -> bool:
        """Clean up an empty folder if it exists and is empty"""
        try:
            full_folder_path = self._get_full_path(folder_path)
            if full_folder_path.exists() and full_folder_path.is_dir():
                # Check if folder is empty
                if not any(full_folder_path.iterdir()):
                    full_folder_path.rmdir()
                    # Clean up parent directories if empty
                    self._cleanup_empty_directories(full_folder_path.parent)
                    return True
            return False
        except Exception:
            return False
    
    def _cleanup_empty_directories(self, directory: Path) -> None:
        """
        Recursively remove empty directories up to base_path
        
        Args:
            directory: Directory to start cleanup from
        """
        try:
            # Stop at base_path - don't delete the storage root
            if directory == self.base_path or not directory.exists():
                return
            
            # Only delete if directory is empty
            try:
                # Check if directory is empty (no files or subdirectories)
                if not any(directory.iterdir()):
                    directory.rmdir()
                    # Recursively clean up parent directory
                    self._cleanup_empty_directories(directory.parent)
            except OSError:
                # Directory not empty or other error - stop cleanup
                pass
        except Exception:
            # Silently fail on cleanup errors
            pass
    
    def file_exists(self, file_path: str) -> bool:
        """Check if file exists"""
        full_path = self._get_full_path(file_path)
        return full_path.exists()
    
    def get_file_url(self, file_path: str) -> str:
        """Get local file path"""
        full_path = self._get_full_path(file_path)
        return str(full_path.resolve())
    
    def get_file_size(self, file_path: str) -> int:
        """Get file size in bytes"""
        full_path = self._get_full_path(file_path)
        if not full_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        return full_path.stat().st_size


