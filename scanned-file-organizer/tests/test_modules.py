"""Unit tests for scanned file organizer modules."""

import unittest
import tempfile
import json
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from ingest.scanner import FileScanner
from extract.metadata import MetadataExtractor
from group.clustering import SimilarityScorer, ClusterGenerator
from output.exporter import Exporter


class TestFileScanner(unittest.TestCase):
    """Tests for file scanning module."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.scanner = FileScanner()
        self.temp_dir = tempfile.TemporaryDirectory()
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.temp_dir.cleanup()
    
    def test_supported_formats(self):
        """Test that scanner recognizes supported formats."""
        supported = self.scanner.supported_formats
        self.assertIn('pdf', supported)
        self.assertIn('jpg', supported)
        self.assertIn('png', supported)
    
    def test_file_info_extraction(self):
        """Test file info extraction."""
        # Create test file
        test_file = Path(self.temp_dir.name) / "test.txt"
        test_file.write_text("test content")
        
        # Scanner should not pick up .txt files
        files = self.scanner.scan_directory(self.temp_dir.name)
        self.assertEqual(len(files), 0)


class TestMetadataExtractor(unittest.TestCase):
    """Tests for metadata extraction module."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.extractor = MetadataExtractor()
    
    def test_extract_dates(self):
        """Test date extraction."""
        text = "Invoice dated 01/15/2024 and 2024-01-15"
        fields = self.extractor.extract_fields(text)
        self.assertIn('dates', fields)
        self.assertGreater(len(fields['dates']), 0)
    
    def test_extract_emails(self):
        """Test email extraction."""
        text = "Contact us at support@example.com or info@test.org"
        fields = self.extractor.extract_fields(text)
        self.assertIn('email', fields)
        self.assertEqual(len(fields['email']), 2)
    
    def test_normalize_text(self):
        """Test text normalization."""
        text = "Hello   WORLD!!!  Multiple   Spaces"
        normalized = self.extractor.normalize_text(text)
        self.assertEqual(normalized, "hello world multiple spaces")
    
    def test_text_summary(self):
        """Test text summary statistics."""
        text = "This is a test. This is only a test."
        summary = self.extractor.get_text_summary(text)
        self.assertIn('word_count', summary)
        self.assertIn('sentence_count', summary)
        self.assertGreater(summary['word_count'], 0)


class TestSimilarityScorer(unittest.TestCase):
    """Tests for similarity scoring module."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.scorer = SimilarityScorer()
    
    def test_jaccard_similarity(self):
        """Test Jaccard similarity calculation."""
        set1 = {'a', 'b', 'c'}
        set2 = {'b', 'c', 'd'}
        
        similarity = self.scorer.jaccard_similarity(set1, set2)
        # Intersection: {b,c} = 2, Union: {a,b,c,d} = 4, Jaccard = 2/4 = 0.5
        self.assertAlmostEqual(similarity, 0.5)
    
    def test_string_similarity(self):
        """Test string similarity calculation."""
        # Identical strings
        sim1 = self.scorer.string_similarity("hello", "hello")
        self.assertEqual(sim1, 1.0)
        
        # Completely different
        sim2 = self.scorer.string_similarity("abc", "xyz")
        self.assertEqual(sim2, 0.0)
        
        # Partial match
        sim3 = self.scorer.string_similarity("hello", "hallo")
        self.assertGreater(sim3, 0.5)


class TestClusterGenerator(unittest.TestCase):
    """Tests for clustering module."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.generator = ClusterGenerator(threshold=0.5)
    
    def test_empty_cluster_generation(self):
        """Test clustering with empty input."""
        clusters = self.generator.generate_clusters([])
        self.assertEqual(len(clusters), 0)
    
    def test_single_file_clustering(self):
        """Test clustering with single file."""
        files = [{'name': 'test.pdf', 'keywords': set(), 'fields': {}, 'filename': 'test'}]
        clusters = self.generator.generate_clusters(files)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(clusters[0]), 1)

    def test_transitive_clustering(self):
        """Test that transitive similarity forms a single cluster."""
        files = [
            {'name': 'invoice_a.pdf', 'keywords': {'invoice', 'customer'}, 'fields': {'customer_id': ['CUST1']}, 'filename': 'invoice_a'},
            {'name': 'invoice_b.pdf', 'keywords': {'invoice', 'payment'}, 'fields': {'customer_id': ['CUST1']}, 'filename': 'invoice_b'},
            {'name': 'receipt_c.pdf', 'keywords': {'receipt', 'payment'}, 'fields': {'customer_id': ['CUST1']}, 'filename': 'receipt_c'}
        ]
        clusters = self.generator.generate_clusters(files)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(clusters[0]), 3)


class TestExporter(unittest.TestCase):
    """Tests for export module."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.exporter = Exporter(self.temp_dir.name)
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.temp_dir.cleanup()
    
    def test_export_to_json(self):
        """Test JSON export."""
        test_clusters = [
            [
                {'name': 'file1.pdf', 'path': '/tmp/file1.pdf', 'extension': 'pdf'},
                {'name': 'file2.pdf', 'path': '/tmp/file2.pdf', 'extension': 'pdf'}
            ]
        ]
        
        output_file = self.exporter.export_clusters_to_json(test_clusters)
        self.assertTrue(Path(output_file).exists())
        
        with open(output_file) as f:
            data = json.load(f)
        
        self.assertIn('clusters', data)
        self.assertEqual(len(data['clusters']), 1)
    
    def test_export_to_csv(self):
        """Test CSV export."""
        test_clusters = [
            [
                {'name': 'file1.pdf', 'path': '/tmp/file1.pdf', 'extension': 'pdf', 'size_bytes': 1000}
            ]
        ]
        
        output_file = self.exporter.export_clusters_to_csv(test_clusters)
        self.assertTrue(Path(output_file).exists())


if __name__ == '__main__':
    unittest.main()
