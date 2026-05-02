# Development and Architecture Guide

## System Architecture

### Data Flow

```
Input Files
    ↓
[File Scanner] → Validate & detect format
    ↓
[OCR Extractor] → Extract text from images/PDFs
    ↓
[Metadata Extractor] → Extract fields, keywords, statistics
    ↓
[Similarity Scorer] → Compare files pairwise
    ↓
[Cluster Generator] → Group similar files
    ↓
[Exporter] → Generate outputs (JSON, CSV, organized folders)
    ↓
Output Files
```

### Module Dependencies

```
cli/main.py (entry point)
├── ingest/scanner.py (file discovery & validation)
├── ocr/extractor.py (text extraction)
├── extract/metadata.py (field & keyword extraction)
├── group/clustering.py (similarity & clustering)
└── output/exporter.py (export & report generation)
```

## Module Descriptions

### ingest/scanner.py
- **Purpose**: Find and validate scanned files
- **Main Class**: `FileScanner`
- **Key Methods**:
  - `scan_directory()` - Find files in directory
  - `validate_files()` - Check file readability
  - `_get_file_info()` - Extract file metadata

### ocr/extractor.py
- **Purpose**: Extract text from images and PDFs
- **Main Class**: `OCRExtractor`
- **Key Methods**:
  - `extract_text()` - Extract text from single file
  - `batch_extract()` - Extract from multiple files
  - `_extract_from_image()` - Handle image files
  - `_extract_from_pdf_pymupdf()` - Handle PDFs with PyMuPDF
  - `_extract_from_pdf_tesseract()` - Fallback PDF handling

### extract/metadata.py
- **Purpose**: Extract structured metadata from text
- **Main Class**: `MetadataExtractor`
- **Key Methods**:
  - `extract_fields()` - Find dates, IDs, amounts, etc.
  - `extract_keywords()` - Identify important words
  - `normalize_text()` - Standardize text for comparison
  - `get_text_summary()` - Compute text statistics

### group/clustering.py
- **Purpose**: Score similarity and cluster files
- **Main Classes**: `SimilarityScorer`, `ClusterGenerator`
- **Key Methods**:
  - `jaccard_similarity()` - Set-based similarity
  - `string_similarity()` - String comparison using LCS
  - `score_file_pair()` - Combined similarity score
  - `generate_clusters()` - Greedy clustering algorithm
  - `generate_cluster_labels()` - Create descriptive labels

### output/exporter.py
- **Purpose**: Generate reports and organize files
- **Main Class**: `Exporter`
- **Key Methods**:
  - `export_clusters_to_json()` - Export to JSON
  - `export_clusters_to_csv()` - Export to CSV
  - `organize_files_by_cluster()` - Copy files into folders
  - `generate_report()` - Create text report

## Configuration

Edit `config.py` to change:
- OCR language and tesseract path
- Similarity scoring weights
- Clustering threshold
- Supported file formats
- Batch processing parameters

## Extending the Application

### Adding New Field Patterns

Edit `extract/metadata.py`:

```python
PATTERNS = {
    'existing_patterns': r'...',
    'new_pattern': r'your_regex_here',
}
```

### Custom Similarity Scoring

Create subclass in `group/clustering.py`:

```python
class CustomScorer(SimilarityScorer):
    def score_file_pair(self, file1, file2):
        # Custom logic here
        return custom_score
```

### Additional Export Formats

Add method to `output/exporter.py`:

```python
def export_clusters_to_xml(self, clusters, filename='clusters.xml'):
    # XML export logic
    return str(output_file)
```

## Performance Optimization

### For Large Batches

1. **Parallel Processing**: Modify `batch_extract()` to use `multiprocessing`
2. **Caching**: Store OCR results to avoid re-processing
3. **Incremental Clustering**: Process files in chunks
4. **Lazy Loading**: Load file contents only when needed

### Memory Management

- Stream file reading for large PDFs
- Limit vocabulary size for similarity computation
- Clean up temporary files after OCR

### OCR Optimization

- Pre-process images (crop, deskew, denoise)
- Use PDF native text when available
- Batch PDF-to-image conversion

## Testing

Run unit tests:
```bash
python -m pytest tests/test_modules.py -v
```

Or:
```bash
python tests/test_modules.py
```

## Error Handling

Current error handling strategy:
- Skip files that fail OCR
- Continue processing on errors
- Log errors to console
- Report failures in output

Improve error recovery:
```python
try:
    # Process file
except OCRError:
    # Retry with different settings
except IOError:
    # Handle file access issues
finally:
    # Cleanup
```

## Logging

Add logging throughout:

```python
import logging

logger = logging.getLogger(__name__)
logger.info("Processing started")
logger.warning("File may be corrupted")
logger.error("OCR failed")
```

## Debugging

Enable verbose mode:
```bash
python cli/main.py input_dir --verbose
```

Or add debugging in code:
```python
print(f"DEBUG: Similarity score = {score}")
```

## Performance Metrics

Monitor:
- Files processed per second
- Average OCR time per file
- Clustering time vs. file count
- Memory usage for large batches

Example:
```python
import time

start = time.time()
# Process files
elapsed = time.time() - start
print(f"Processed {count} files in {elapsed:.2f}s")
```

## Future Enhancements

### Phase 2 Features
- [ ] Interactive web UI for cluster review
- [ ] Machine learning-based grouping
- [ ] Support for cloud OCR APIs
- [ ] Parallel processing
- [ ] Advanced NLP for better extraction

### Phase 3 Features
- [ ] Database for file tracking
- [ ] API server
- [ ] Docker containerization
- [ ] S3/cloud storage support
- [ ] Scheduled batch processing

### Phase 4 Features
- [ ] User authentication
- [ ] Audit logging
- [ ] Advanced analytics
- [ ] Custom workflow definition
