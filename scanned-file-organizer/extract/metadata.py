"""Metadata extraction and field recognition."""

import re
from typing import Dict, List, Optional, Set
from datetime import datetime


class MetadataExtractor:
    """Extracts structured metadata and fields from text."""
    
    # Common patterns for field extraction
    PATTERNS = {
        'dates': r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{4}\b',
        'invoice_numbers': r'(?:Invoice|Bill|Receipt|Ref)(?:\s*[:#]?)?\s*([A-Z0-9-]{4,20})',
        'amounts': r'\$\s*[\d,]+(?:\.\d{2})?|\b\d+(?:,\d{3})*(?:\.\d{2})?\s*(?:USD|dollars?|€|GBP)\b',
        'phone': r'\b(?:\+?1[-.]?)?\(?([0-9]{3})\)?[-.]?([0-9]{3})[-.]?([0-9]{4})\b',
        'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        'urls': r'https?://[^\s]+',
        'customer_id': r'(?:Cust(?:omer)?|Acct|Account|ID)\s*[:#]?\s*([A-Z0-9]{4,15})',
        'po_number': r'(?:PO|Purchase Order|Order)\s*[:#]?\s*([A-Z0-9]{4,15})'
    }
    
    def __init__(self, patterns: Optional[Dict[str, str]] = None):
        """Initialize extractor with optional custom patterns.
        
        Args:
            patterns: Dict of pattern name to regex pattern
        """
        self.patterns = patterns or self.PATTERNS
    
    def extract_fields(self, text: str) -> Dict[str, List[str]]:
        """Extract structured fields from text.
        
        Args:
            text: Text to extract fields from
            
        Returns:
            Dict mapping field names to lists of found values
        """
        fields = {}
        
        for field_name, pattern in self.patterns.items():
            matches = re.findall(pattern, text, re.IGNORECASE | re.MULTILINE)
            if matches:
                # Flatten tuples from grouped patterns
                if isinstance(matches[0], tuple):
                    fields[field_name] = [''.join(m).strip() for m in matches]
                else:
                    fields[field_name] = [m.strip() for m in matches]
        
        return fields
    
    def normalize_text(self, text: str) -> str:
        """Normalize text for comparison.
        
        Args:
            text: Text to normalize
            
        Returns:
            Normalized text
        """
        # Convert to lowercase
        text = text.lower()
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters for matching
        text = re.sub(r'[^\w\s]', '', text)
        
        return text.strip()
    
    def extract_keywords(self, text: str, min_length: int = 4) -> Set[str]:
        """Extract important keywords from text.
        
        Args:
            text: Text to extract keywords from
            min_length: Minimum keyword length
            
        Returns:
            Set of keywords
        """
        # Simple keyword extraction: words that appear capitalized or are common business terms
        keywords = set()
        
        # Extract capitalized words (likely names, places, etc.)
        capitalized = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
        keywords.update([w for w in capitalized if len(w) >= min_length])
        
        # Extract common business terms
        business_terms = [
            'invoice', 'purchase', 'order', 'receipt', 'contract', 'agreement',
            'customer', 'vendor', 'account', 'reference', 'amount', 'total',
            'payment', 'date', 'number', 'item', 'description', 'quantity'
        ]
        
        for term in business_terms:
            if term.lower() in text.lower():
                keywords.add(term)
        
        return keywords
    
    def get_text_summary(self, text: str) -> Dict:
        """Get summary statistics about text.
        
        Args:
            text: Text to analyze
            
        Returns:
            Dict with text statistics
        """
        # Remove extra whitespace for counting
        words = text.split()
        lines = text.split('\n')
        
        # Extract sentences (simple heuristic)
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        return {
            'word_count': len(words),
            'line_count': len(lines),
            'sentence_count': len(sentences),
            'character_count': len(text),
            'average_word_length': sum(len(w) for w in words) / len(words) if words else 0,
            'is_mostly_numbers': sum(1 for w in words if w.replace('.', '').replace(',', '').isdigit()) / len(words) > 0.3 if words else False
        }
