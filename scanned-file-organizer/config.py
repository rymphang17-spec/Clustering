"""Configuration module for scanned file organizer."""

from dataclasses import dataclass
from typing import Dict, Optional
import json
from pathlib import Path


@dataclass
class Config:
    """Configuration for the scanned file organizer."""
    
    # OCR Settings
    tesseract_path: Optional[str] = None
    ocr_language: str = 'eng'  # Tesseract language code
    
    # Similarity Scoring Weights
    text_weight: float = 0.5
    metadata_weight: float = 0.3
    filename_weight: float = 0.2
    
    # Clustering
    default_threshold: float = 0.5
    
    # Supported file formats
    supported_formats: list = None
    
    # Processing
    batch_size: int = 100
    skip_on_error: bool = True
    
    def __post_init__(self):
        """Initialize default values."""
        if self.supported_formats is None:
            self.supported_formats = ['pdf', 'tiff', 'tif', 'jpeg', 'jpg', 'png']
    
    @classmethod
    def from_json(cls, filepath: str) -> 'Config':
        """Load configuration from JSON file.
        
        Args:
            filepath: Path to JSON config file
            
        Returns:
            Config instance
        """
        with open(filepath, 'r') as f:
            data = json.load(f)
        return cls(**data)
    
    def to_json(self, filepath: str):
        """Save configuration to JSON file.
        
        Args:
            filepath: Path to save JSON config
        """
        data = {
            'tesseract_path': self.tesseract_path,
            'ocr_language': self.ocr_language,
            'text_weight': self.text_weight,
            'metadata_weight': self.metadata_weight,
            'filename_weight': self.filename_weight,
            'default_threshold': self.default_threshold,
            'supported_formats': self.supported_formats,
            'batch_size': self.batch_size,
            'skip_on_error': self.skip_on_error,
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)


# Default configuration instance
DEFAULT_CONFIG = Config()
