import os
import tempfile
from pathlib import Path
from uuid import UUID
from typing import Optional
from fastapi import UploadFile

from app.services.file_storage import get_storage_service
from app.services.csv_service import read_csv
from app.services.parquet_service import write_parquet


class FileUploadService:
    """Service for handling file uploads and storage"""
    
    def __init__(self):
        self.storage = get_storage_service()
    
    def generate_file_path(
        self,
        user_id: UUID,
        project_id: UUID,
        dataset_id: UUID,
        filename: str,
        file_type: str = "csv"
    ) -> str:
        """
        Generate organized file path
        
        Structure: {user_id}/{project_id}/{dataset_id}/{filename}
        
        Args:
            user_id: User UUID
            project_id: Project UUID
            dataset_id: Dataset UUID
            filename: Original filename
            file_type: File type (csv, parquet)
            
        Returns:
            Relative file path
        """
        # Get file extension
        original_ext = Path(filename).suffix
        if file_type == "parquet":
            ext = ".parquet"
        else:
            ext = original_ext or ".csv"
        
        # Generate path
        # Use stem to remove extension, then add the correct one
        file_stem = Path(filename).stem
        path = f"{user_id}/{project_id}/{dataset_id}/{file_stem}{ext}"
        return path
    
    async def save_uploaded_file(
        self,
        file: UploadFile,
        user_id: UUID,
        project_id: UUID,
        dataset_id: UUID
    ) -> str:
        """
        Save uploaded file to storage
        
        Args:
            file: Uploaded file
            user_id: User UUID
            project_id: Project UUID
            dataset_id: Dataset UUID
            
        Returns:
            Relative file path
        """
        # Read file content
        content = await file.read()
        
        # Generate file path
        file_path = self.generate_file_path(
            user_id=user_id,
            project_id=project_id,
            dataset_id=dataset_id,
            filename=file.filename or "uploaded_file",
            file_type="csv"
        )
        
        # Save to storage
        self.storage.save_file(
            file_content=content,
            file_path=file_path,
            content_type=file.content_type
        )
        
        return file_path
    
    def convert_csv_to_parquet(
        self,
        csv_path: str,
        user_id: UUID,
        project_id: UUID,
        dataset_id: UUID,
        original_filename: str
    ) -> str:
        """
        Convert CSV to Parquet format
        
        Args:
            csv_path: Path to CSV file in storage
            user_id: User UUID
            project_id: Project UUID
            dataset_id: Dataset UUID
            original_filename: Original CSV filename
            
        Returns:
            Relative path to parquet file
        """
        # Read CSV from storage
        csv_content = self.storage.get_file(csv_path)
        
        # Save CSV temporarily to read with pandas
        with tempfile.NamedTemporaryFile(mode='wb', suffix='.csv', delete=False) as tmp_csv:
            tmp_csv.write(csv_content)
            tmp_csv_path = tmp_csv.name
        
        try:
            # Read CSV
            df = read_csv(tmp_csv_path)
            
            # Generate parquet path
            parquet_filename = Path(original_filename).stem + ".parquet"
            parquet_path = self.generate_file_path(
                user_id=user_id,
                project_id=project_id,
                dataset_id=dataset_id,
                filename=parquet_filename,
                file_type="parquet"
            )
            
            # Get full path for writing
            # Check if it's local storage
            if hasattr(self.storage, 'base_path'):
                # Local storage - write directly
                full_parquet_path = self.storage._get_full_path(parquet_path)
                write_parquet(df, str(full_parquet_path))
            else:
                # Cloud storage - write to temp then upload
                with tempfile.NamedTemporaryFile(mode='wb', suffix='.parquet', delete=False) as tmp_parquet:
                    write_parquet(df, tmp_parquet.name)
                    with open(tmp_parquet.name, 'rb') as f:
                        parquet_content = f.read()
                    self.storage.save_file(
                        file_content=parquet_content,
                        file_path=parquet_path,
                        content_type="application/parquet"
                    )
                    os.unlink(tmp_parquet.name)
            
            return parquet_path
        finally:
            # Clean up temp CSV
            if os.path.exists(tmp_csv_path):
                os.unlink(tmp_csv_path)
    
    def delete_file(self, file_path: str) -> bool:
        """Delete file from storage"""
        return self.storage.delete_file(file_path)
    
    def file_exists(self, file_path: str) -> bool:
        """Check if file exists"""
        return self.storage.file_exists(file_path)
    
    def get_file_url(self, file_path: str) -> str:
        """Get URL/path to access file"""
        return self.storage.get_file_url(file_path)


