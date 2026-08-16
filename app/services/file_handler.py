import os
import shutil
import aiofiles
import structlog
import mimetypes
from pathlib import Path
from typing import BinaryIO, Optional
import hashlib
from datetime import datetime

from ..core.config import settings
from ..core.exceptions import FileValidationError
from ..utils.file_utils import get_file_extension, sanitize_filename

logger = structlog.get_logger()

class FileHandlerService:
    """Service for handling file operations"""
    
    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.processed_dir = Path(settings.PROCESSED_DIR)
        self.cache_dir = Path(settings.CACHE_DIR)
        
        # Ensure directories exist
        for directory in [self.upload_dir, self.processed_dir, self.cache_dir]:
            directory.mkdir(parents=True, exist_ok=True)

    async def save_uploaded_file(
        self, 
        file_content: bytes, 
        filename: str,
        validate: bool = True
    ) -> str:
        """Save uploaded file and return file path"""
        
        try:
            if validate:
                await self._validate_file(file_content, filename)
            
            # Generate unique filename
            safe_filename = sanitize_filename(filename)
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            unique_filename = f"{timestamp}_{safe_filename}"
            
            file_path = self.upload_dir / unique_filename
            
            # Save file
            async with aiofiles.open(file_path, 'wb') as f:
                await f.write(file_content)
            
            logger.info(
                "File saved successfully",
                original_filename=filename,
                saved_path=str(file_path),
                file_size=len(file_content)
            )
            
            return str(file_path)
            
        except Exception as e:
            logger.error("Failed to save file", filename=filename, error=str(e))
            raise FileValidationError(f"Failed to save file: {str(e)}", filename)

    async def _validate_file(self, file_content: bytes, filename: str) -> None:
        """Validate uploaded file"""
        
        # Check file size
        if len(file_content) > settings.MAX_FILE_SIZE:
            raise FileValidationError(
                f"File size {len(file_content)} exceeds maximum {settings.MAX_FILE_SIZE}",
                filename
            )
        
        # Check file extension
        extension = get_file_extension(filename)
        if extension not in settings.ALLOWED_EXTENSIONS:
            raise FileValidationError(
                f"File extension '{extension}' not allowed. Allowed: {settings.ALLOWED_EXTENSIONS}",
                filename
            )
        
        # Check MIME type (guessed from extension; libmagic content-sniffing
        # isn't reliably available cross-platform, e.g. Windows lacks libmagic)
        mime_type, _ = mimetypes.guess_type(filename)
        expected_mime_types = self._get_expected_mime_types(extension)
        
        if mime_type not in expected_mime_types:
            logger.warning(
                "MIME type mismatch",
                filename=filename,
                detected_mime=mime_type,
                expected_mimes=expected_mime_types
            )
            # Don't raise error for MIME type mismatch, just log warning

    def _get_expected_mime_types(self, extension: str) -> list:
        """Get expected MIME types for file extension"""
        
        mime_map = {
            'pdf': ['application/pdf'],
            'docx': ['application/vnd.openxmlformats-officedocument.wordprocessingml.document'],
            'doc': ['application/msword'],
            'xlsx': ['application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'],
            'xls': ['application/vnd.ms-excel'],
            'png': ['image/png'],
            'jpg': ['image/jpeg'],
            'jpeg': ['image/jpeg'],
            'tiff': ['image/tiff'],
            'bmp': ['image/bmp']
        }
        
        return mime_map.get(extension.lower(), [])

    async def move_to_processed(self, file_path: str) -> str:
        """Move file from upload to processed directory"""
        
        try:
            source_path = Path(file_path)
            if not source_path.exists():
                raise FileNotFoundError(f"Source file not found: {file_path}")
            
            destination_path = self.processed_dir / source_path.name
            
            # Move file
            shutil.move(str(source_path), str(destination_path))
            
            logger.info(
                "File moved to processed directory",
                source=str(source_path),
                destination=str(destination_path)
            )
            
            return str(destination_path)
            
        except Exception as e:
            logger.error("Failed to move file", file_path=file_path, error=str(e))
            raise

    async def delete_file(self, file_path: str) -> bool:
        """Delete a file"""
        
        try:
            path = Path(file_path)
            if path.exists():
                path.unlink()
                logger.info("File deleted", file_path=file_path)
                return True
            else:
                logger.warning("File not found for deletion", file_path=file_path)
                return False
                
        except Exception as e:
            logger.error("Failed to delete file", file_path=file_path, error=str(e))
            return False

    async def get_file_info(self, file_path: str) -> Optional[dict]:
        """Get file information"""
        
        try:
            path = Path(file_path)
            if not path.exists():
                return None
            
            stat = path.stat()
            
            return {
                "file_path": str(path),
                "filename": path.name,
                "file_size": stat.st_size,
                "created_at": datetime.fromtimestamp(stat.st_ctime),
                "modified_at": datetime.fromtimestamp(stat.st_mtime),
                "extension": get_file_extension(path.name)
            }
            
        except Exception as e:
            logger.error("Failed to get file info", file_path=file_path, error=str(e))
            return None

    async def calculate_file_hash(self, file_path: str) -> Optional[str]:
        """Calculate SHA256 hash of file"""
        
        try:
            hash_sha256 = hashlib.sha256()
            
            async with aiofiles.open(file_path, 'rb') as f:
                while chunk := await f.read(8192):
                    hash_sha256.update(chunk)
            
            return hash_sha256.hexdigest()
            
        except Exception as e:
            logger.error("Failed to calculate file hash", file_path=file_path, error=str(e))
            return None
