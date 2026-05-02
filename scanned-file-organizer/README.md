# Scanned File Organizer

Automatically organize scanned files by analyzing their content and metadata to identify and group related documents together.

## Overview

This application reads scanned files (PDF, TIFF, JPEG, PNG), extracts text using OCR, analyzes their content and metadata, and intelligently groups related files based on similarity. Perfect for organizing invoices, contracts, medical records, and other multi-page document batches.

## Features

- **Multi-format Support**: Handles PDF, TIFF, JPEG, and PNG files
- **OCR Integration**: Automatic text extraction using Tesseract
- **Intelligent Grouping**: Clusters files based on content similarity and metadata matching
- **Flexible Output**: Generate JSON, CSV reports and organized folder structure
- **Batch Processing**: Process hundreds of files efficiently
- **Configurable Thresholds**: Adjust clustering sensitivity to your needs

## Installation

### Prerequisites

- Python 3.8+
- Tesseract OCR (system level)
- Poppler utilities (for PDF processing)

### System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt-get install tesseract-ocr poppler-utils
```

**macOS:**
```bash
brew install tesseract poppler
```

**Windows:**
Download installers from:
- Tesseract: https://github.com/UB-Mannheim/tesseract/wiki
- Poppler: https://github.com/oschwartz10612/poppler-windows/releases/

### Python Setup

```bash
cd scanned-file-organizer
pip install -r requirements.txt
```

## Usage

### Web Interface (Recommended)

Start the web application for an easy-to-use graphical interface:

```bash
python run_web.py
```

Then open your browser to `http://localhost:5000` and:
1. Upload scanned files using the web form
2. Adjust similarity threshold (0.1-0.9)
3. Choose whether to organize files into folders
4. View results and download organized files

### Command Line Interface

For batch processing and automation:

```bash
python cli/main.py <input_directory> --output-dir results --organize --verbose
```

#### CLI Options

```bash
positional arguments:
  input_dir             Directory containing scanned files to process

options:
  -h, --help            Show help message
  --output-dir, -o      Output directory (default: ./output)
  --threshold, -t       Similarity threshold 0-1 (default: 0.5)
  --organize, -org      Copy files into organized cluster folders
  --verbose, -v         Enable verbose output
```

#### CLI Examples

```bash
# Basic processing
python cli/main.py my_scans --output-dir results

# With file organization
python cli/main.py my_scans --output-dir results --organize

# Adjust clustering sensitivity
python cli/main.py my_scans --threshold 0.3 --organize

# Full processing with verbose output
python cli/main.py my_scans --output-dir results --threshold 0.5 --organize --verbose
```

## Output

Both web and CLI interfaces generate the same output files:

1. **clusters.json** - Complete clustering data in JSON format
2. **clusters.csv** - File-to-cluster mapping in CSV format
3. **report.txt** - Human-readable summary report
4. **organized_files/** (optional) - Files copied into grouped directories

### Web Interface Features

The web application provides:
- **Drag & drop file upload** with progress indicators
- **Interactive threshold slider** with real-time feedback
- **Visual results dashboard** with summary statistics
- **Manual cluster review** for fine-tuning group assignments
- **Downloadable reports** in multiple formats
- **Organized file browser** to view folder structure
- **Responsive design** that works on desktop and mobile

### CLI Output Structure

```
results/
├── 📄 clusters.json          # Complete clustering data
├── 📄 clusters.csv           # File-to-cluster mapping
├── 📄 report.txt             # Human-readable summary
└── 📁 organized_files/       # Files copied into groups
    ├── 000_Invoice erence - Date 01102024/ (4 contracts)
    ├── 001_Invoice INV-2024-0 - Customer omer - Date 02182024/ (6 invoices)
    └── ...
```

## How It Works

### Processing Pipeline

1. **File Scanning**: Detects and validates supported file formats
2. **OCR Extraction**: Converts images and PDFs to searchable text
3. **Metadata Extraction**: Identifies dates, invoice numbers, customer IDs, amounts
4. **Similarity Analysis**: Compares files based on:
   - Text content and keywords
   - Extracted metadata fields
   - Filename patterns
5. **Clustering**: Groups similar files using configurable thresholds
6. **Output Generation**: Creates reports and organized structure

### Similarity Scoring

Files are scored on three components:
- **Text Similarity (50%)**: Keyword overlap from OCR text
- **Metadata Similarity (30%)**: Common field values (dates, IDs, amounts)
- **Filename Similarity (20%)**: Filename pattern matching

Weighted score ≥ threshold → files are grouped together

## Configuration

### Adjusting Thresholds

- **Higher threshold (0.7-0.9)**: Stricter grouping, fewer but more confident clusters
- **Lower threshold (0.2-0.4)**: Looser grouping, more clusters with less strict matching

Example:
```bash
# Conservative: only very similar files grouped
python cli/main.py ./files --threshold 0.8

# Aggressive: group more files together
python cli/main.py ./files --threshold 0.3
```

### Custom Patterns

Edit patterns in `extract/metadata.py` to match your document types:

```python
PATTERNS = {
    'invoice_numbers': r'Invoice[#:\s]*([A-Z0-9-]{4,20})',
    'dates': r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',
    # Add custom patterns...
}
```

## Project Structure

```
scanned-file-organizer/
├── ingest/              # File scanning and validation
├── ocr/                 # OCR integration and text extraction
├── extract/             # Metadata and field extraction
├── group/               # Clustering and similarity scoring
├── output/              # Export and report generation
├── cli/                 # Command-line interface
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

## Workflow Example

```bash
# 1. Process scanned invoices
python cli/main.py ~/documents/invoices --output-dir ~/results/invoices

# 2. Review clusters in report
cat ~/results/invoices/report.txt

# 3. Organize files into folders
python cli/main.py ~/documents/invoices --output-dir ~/results/invoices --organize

# 4. Files now organized:
# ~/results/invoices/organized_files/
#   ├── 000_Invoice 1234 - Customer ABC/
#   ├── 001_Invoice 5678 - Customer DEF/
#   └── 002_Single file/
```

## Troubleshooting

### Tesseract Not Found
Ensure Tesseract is installed and in system PATH:
```bash
which tesseract  # Linux/Mac
where tesseract  # Windows
```

### Poor OCR Quality
- Check image quality (scans should be at least 150 DPI)
- Try preprocessing: crop margins, increase contrast
- Consider commercial OCR APIs for critical documents

### Incorrect Groupings
Adjust threshold and custom patterns:
- Increase threshold if unrelated files are grouped
- Decrease threshold if related files are split
- Add custom field patterns for your document type

## Use Cases

- **Invoices & Receipts**: Group by customer, vendor, or date range
- **Legal Documents**: Cluster contracts, amendments, and supporting docs
- **Medical Records**: Associate prescriptions, test results, and summaries
- **Multi-page Scans**: Reunite related supporting documentation

## Performance

- Single file: ~2-5 seconds (depends on file size and OCR complexity)
- Batch of 100 files: ~5-15 minutes
- Batch of 1000 files: ~1-2 hours

For faster processing on large batches, consider parallel processing enhancements.

## Limitations

- OCR accuracy depends on scan quality
- Very similar unrelated files may be grouped together
- Large batches (>1000 files) may take significant time
- Requires Tesseract installation and system resources

## Future Enhancements

- Web UI for interactive review and adjustment
- Parallel OCR processing for faster batch handling
- Machine learning models for improved grouping
- Support for cloud OCR APIs (Google, AWS)
- Incremental processing and caching
- Advanced metadata extraction with NLP

## License

MIT License

## Contributing

Contributions welcome! Please feel free to submit pull requests or issues.

## Support

For issues, questions, or suggestions, please open an issue on the repository.
