"""OCR integration and text extraction."""

import subprocess
import os
from pathlib import Path
from typing import Optional, Dict, List
import json


class OCRExtractor:
    """Extracts text from images and PDFs using Tesseract OCR."""
    
    def __init__(self, tesseract_path: Optional[str] = None):
        """Initialize OCR extractor.
        
        Args:
            tesseract_path: Path to tesseract executable (auto-detect if None)
        """
        self.tesseract_path = tesseract_path or self._find_tesseract()
        if not self.tesseract_path:
            raise RuntimeError("Tesseract not found. Please install Tesseract OCR.")
    
    def _find_tesseract(self) -> Optional[str]:
        """Find tesseract executable in system PATH."""
        result = subprocess.run(['which', 'tesseract'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            return result.stdout.strip()
        return None
    
    def extract_text(self, file_path: str, lang: str = 'eng') -> Dict:
        """Extract text from image or PDF file.
        
        Args:
            file_path: Path to file to extract text from
            lang: Tesseract language code
            
        Returns:
            Dict with extracted text and metadata
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        ext = file_path.suffix.lower()
        
        try:
            if ext == '.pdf':
                return self._extract_from_pdf(file_path, lang)
            else:  # TIFF, JPEG, PNG
                return self._extract_from_image(file_path, lang)
        except Exception as e:
            return {
                'file': str(file_path),
                'text': '',
                'error': str(e),
                'success': False
            }
    
    def _extract_from_image(self, file_path: Path, lang: str) -> Dict:
        """Extract text from image file."""
        output_path = str(file_path.parent / f"{file_path.stem}_ocr")
        
        cmd = [
            self.tesseract_path,
            str(file_path),
            output_path,
            '-l', lang,
            'txt'
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        text_file = output_path + '.txt'
        text = ""
        
        if os.path.exists(text_file):
            with open(text_file, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
            os.remove(text_file)
        
        return {
            'file': str(file_path),
            'text': text,
            'success': result.returncode == 0,
            'language': lang
        }
    
    def _extract_from_pdf(self, file_path: Path, lang: str) -> Dict:
        """Extract text from PDF file.
        
        Note: For multi-page PDFs, converts to images first.
        """
        # Try to use pdftoimage and then OCR
        # For now, simple approach using pdftoppm (part of Poppler)
        try:
            import pymupdf
        except ImportError:
            pymupdf = None
        
        if pymupdf:
            return self._extract_from_pdf_pymupdf(file_path, lang)
        else:
            return self._extract_from_pdf_tesseract(file_path, lang)
    
    def _extract_from_pdf_pymupdf(self, file_path: Path, lang: str) -> Dict:
        """Extract text from PDF using pymupdf."""
        try:
            import pymupdf
            doc = pymupdf.open(file_path)
            text = ""
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                text += page.get_text()
            
            doc.close()
            
            return {
                'file': str(file_path),
                'text': text,
                'success': True,
                'pages': len(doc),
                'method': 'text_extraction'
            }
        except Exception as e:
            return {
                'file': str(file_path),
                'text': '',
                'error': str(e),
                'success': False
            }
    
    def _extract_from_pdf_tesseract(self, file_path: Path, lang: str) -> Dict:
        """Extract text from PDF using Tesseract via pdftoppm."""
        # Fallback: use pdftoppm to convert PDF to images, then OCR
        output_path = str(file_path.parent / f"{file_path.stem}_page")
        
        try:
            # Convert PDF to PPM images
            cmd = ['pdftoppm', str(file_path), output_path]
            subprocess.run(cmd, capture_output=True, check=True)
            
            # OCR each page
            text_parts = []
            page_num = 1
            
            while True:
                ppm_file = f"{output_path}-{page_num:06d}.ppm"
                if not os.path.exists(ppm_file):
                    break
                
                ocr_result = self._extract_from_image(Path(ppm_file), lang)
                if ocr_result['success']:
                    text_parts.append(ocr_result['text'])
                
                os.remove(ppm_file)
                page_num += 1
            
            return {
                'file': str(file_path),
                'text': '\n---PAGE BREAK---\n'.join(text_parts),
                'success': len(text_parts) > 0,
                'pages': len(text_parts),
                'method': 'pdf_to_image_ocr'
            }
        except Exception as e:
            return {
                'file': str(file_path),
                'text': '',
                'error': str(e),
                'success': False
            }
    
    def batch_extract(self, file_paths: List[str], lang: str = 'eng') -> List[Dict]:
        """Extract text from multiple files.
        
        Args:
            file_paths: List of file paths
            lang: Tesseract language code
            
        Returns:
            List of extraction results
        """
        results = []
        for file_path in file_paths:
            result = self.extract_text(file_path, lang)
            results.append(result)
        return results
