"""File scanning and detection module."""

import os
from pathlib import Path
from typing import List, Dict, Optional
import mimetypes

SUPPORTED_FORMATS = {
    'pdf': 'application/pdf',
    'tiff': 'image/tiff',
    'tif': 'image/tiff',
    'jpeg': 'image/jpeg',
    'jpg': 'image/jpeg',
    'png': 'image/png'
}


class FileScanner:
    """Scans directories for scanned files and validates them."""
    
    def __init__(self, supported_formats: Optional[List[str]] = None):
        """Initialize scanner with supported formats.
        
        Args:
            supported_formats: List of file extensions to accept (e.g., ['pdf', 'jpg'])
        """
        self.supported_formats = supported_formats or list(SUPPORTED_FORMATS.keys())
    
    def scan_directory(self, directory: str, recursive: bool = True) -> List[Dict]:
        """Scan directory for scanned files.
        
        Args:
            directory: Path to directory to scan
            recursive: Whether to scan subdirectories
            
        Returns:
            List of dicts with file metadata
        """
        directory = Path(directory)
        
        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")
        
        files = []
        pattern = "**/*" if recursive else "*"
        
        for file_path in directory.glob(pattern):
            if file_path.is_file():
                file_info = self._get_file_info(file_path)
                if file_info:
                    files.append(file_info)
        
        return sorted(files, key=lambda x: x['path'])
    
    def _get_file_info(self, file_path: Path) -> Optional[Dict]:
        """Extract file information and validate.
        
        Args:
            file_path: Path to file
            
        Returns:
            Dict with file metadata or None if not supported
        """
        ext = file_path.suffix.lower().lstrip('.')
        
        # Check if format is supported
        if ext not in self.supported_formats:
            return None
        
        try:
            stat = file_path.stat()
            return {
                'path': str(file_path),
                'name': file_path.name,
                'filename': file_path.stem,
                'extension': ext,
                'size_bytes': stat.st_size,
                'created': stat.st_ctime,
                'modified': stat.st_mtime,
                'is_readable': os.access(file_path, os.R_OK)
            }
        except OSError as e:
            print(f"Warning: Could not read file {file_path}: {e}")
            return None
    
    def validate_files(self, files: List[Dict]) -> Dict[str, List]:
        """Validate list of files.
        
        Args:
            files: List of file info dicts
            
        Returns:
            Dict with 'valid' and 'invalid' file lists
        """
        valid = []
        invalid = []
        
        for file_info in files:
            if file_info['is_readable'] and file_info['size_bytes'] > 0:
                valid.append(file_info)
            else:
                invalid.append((file_info['path'], 'File not readable or empty'))
        
        return {'valid': valid, 'invalid': invalid}
