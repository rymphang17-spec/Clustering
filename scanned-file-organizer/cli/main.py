"""Main CLI interface for scanned file organizer."""

import argparse
import sys
from pathlib import Path
from typing import Optional, Dict
import json

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from ingest.scanner import FileScanner
from ocr.extractor import OCRExtractor
from extract.metadata import MetadataExtractor
from group.clustering import ClusterGenerator, SimilarityScorer
from output.exporter import Exporter


class ScannedFileOrganizer:
    """Main application class."""
    
    def __init__(self, verbose: bool = False):
        """Initialize organizer.
        
        Args:
            verbose: Whether to print verbose output
        """
        self.verbose = verbose
        self.scanner = FileScanner()
        self.metadata_extractor = MetadataExtractor()
        self.exporter = None
    
    def log(self, message: str):
        """Print log message if verbose mode enabled."""
        if self.verbose:
            print(f"[INFO] {message}")
    
    def process_directory(self, input_dir: str, output_dir: str, 
                         threshold: float = 0.5,
                         organize_files: bool = False) -> Dict:
        """Process directory and group scanned files.
        
        Args:
            input_dir: Input directory with scanned files
            output_dir: Output directory for results
            threshold: Similarity threshold for clustering
            organize_files: Whether to copy files into organized folders
            
        Returns:
            Dict with results
        """
        self.log(f"Starting processing of {input_dir}")
        
        # Step 1: Scan directory
        self.log("Scanning directory for files...")
        files = self.scanner.scan_directory(input_dir)
        self.log(f"Found {len(files)} files")
        
        if not files:
            print("No scanned files found in directory.")
            return {'success': False, 'error': 'No files found'}
        
        # Step 2: Validate files
        validated = self.scanner.validate_files(files)
        valid_files = validated['valid']
        self.log(f"Validated {len(valid_files)} files (skipped {len(validated['invalid'])})")
        
        if not valid_files:
            return {'success': False, 'error': 'No valid files to process'}
        
        # Initialize exporter
        self.exporter = Exporter(output_dir)
        
        # Step 3: Extract text and metadata
        self.log("Extracting text and metadata from files...")
        enriched_files = self._enrich_files(valid_files)
        
        # Step 4: Generate clusters
        self.log(f"Generating clusters with threshold {threshold}...")
        cluster_generator = ClusterGenerator(threshold=threshold)
        clusters = cluster_generator.generate_clusters(enriched_files)
        self.log(f"Generated {len(clusters)} clusters")
        
        # Step 5: Add cluster metadata
        for cluster in clusters:
            if cluster:
                metadata = cluster_generator.generate_cluster_labels(cluster)
                for file in cluster:
                    file['_cluster_metadata'] = metadata
        
        # Step 6: Export results
        self.log("Exporting results...")
        
        results = {
            'success': True,
            'input_dir': input_dir,
            'output_dir': output_dir,
            'files_processed': len(enriched_files),
            'clusters_created': len(clusters),
            'exports': {}
        }
        
        # Export to JSON
        json_file = self.exporter.export_clusters_to_json(clusters)
        results['exports']['json'] = json_file
        self.log(f"Exported clusters to JSON: {json_file}")
        
        # Export to CSV
        csv_file = self.exporter.export_clusters_to_csv(clusters)
        results['exports']['csv'] = csv_file
        self.log(f"Exported clusters to CSV: {csv_file}")
        
        # Generate report
        report_file = self.exporter.generate_report(clusters)
        results['exports']['report'] = report_file
        self.log(f"Generated report: {report_file}")
        
        # Organize files if requested
        if organize_files:
            self.log("Organizing files into cluster folders...")
            organize_dir = Path(output_dir) / 'organized_files'
            org_results = self.exporter.organize_files_by_cluster(clusters, str(organize_dir))
            results['exports']['organized'] = {
                'folder': str(organize_dir),
                'results': org_results
            }
            self.log(f"Organized {org_results['total_files']} files into folders")
        
        self.log("Processing complete!")
        return results
    
    def _enrich_files(self, files: list) -> list:
        """Enrich file records with extracted text and metadata."""
        enriched = []
        ocr_extractor = OCRExtractor()
        
        for file in files:
            self.log(f"Processing {file['name']}...")
            
            try:
                # Extract text via OCR
                ocr_result = ocr_extractor.extract_text(file['path'])
                text = ocr_result.get('text', '')
                
                # Extract metadata
                fields = self.metadata_extractor.extract_fields(text)
                keywords = self.metadata_extractor.extract_keywords(text)
                summary = self.metadata_extractor.get_text_summary(text)
                
                # Build enriched record
                enriched_file = {
                    **file,
                    'text': text,
                    'text_length': len(text),
                    'fields': fields,
                    'keywords': keywords,
                    'summary': summary,
                    'ocr_success': ocr_result.get('success', False)
                }
                
                enriched.append(enriched_file)
                
            except Exception as e:
                print(f"Warning: Error processing {file['name']}: {e}")
                continue
        
        return enriched


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Organize scanned files by identifying and grouping related documents'
    )
    
    parser.add_argument(
        'input_dir',
        help='Directory containing scanned files to process'
    )
    
    parser.add_argument(
        '--output-dir', '-o',
        default='./output',
        help='Directory for output files (default: ./output)'
    )
    
    parser.add_argument(
        '--threshold', '-t',
        type=float,
        default=0.5,
        help='Similarity threshold for clustering 0-1 (default: 0.5)'
    )
    
    parser.add_argument(
        '--organize', '-org',
        action='store_true',
        help='Copy files into organized cluster folders'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )
    
    args = parser.parse_args()
    
    try:
        organizer = ScannedFileOrganizer(verbose=args.verbose)
        results = organizer.process_directory(
            input_dir=args.input_dir,
            output_dir=args.output_dir,
            threshold=args.threshold,
            organize_files=args.organize
        )
        
        # Print summary
        print("\n" + "=" * 60)
        print("PROCESSING COMPLETE")
        print("=" * 60)
        print(f"Input Directory: {results['input_dir']}")
        print(f"Output Directory: {results['output_dir']}")
        print(f"Files Processed: {results['files_processed']}")
        print(f"Clusters Created: {results['clusters_created']}")
        print("\nExport Files:")
        for export_type, export_path in results['exports'].items():
            if isinstance(export_path, dict):
                print(f"  • {export_type}: {export_path.get('folder', '')}")
            else:
                print(f"  • {export_type}: {export_path}")
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
