# Scanned File Organizer - Quickstart Guide

Get up and running with the Scanned File Organizer in 5 minutes.

## Prerequisites

- Python 3.8+
- Linux, macOS, or Windows
- Tesseract OCR (will be installed)

## 1. Quick Installation

### Linux/macOS

```bash
cd scanned-file-organizer
bash install.sh
source venv/bin/activate
```

### Windows

```bash
# Install Tesseract from: https://github.com/UB-Mannheim/tesseract/wiki
# Then:
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Prepare Your Files

Create a folder with scanned files:
```bash
mkdir my_scans
cp /path/to/scanned/files/* my_scans/
```

Supported formats: PDF, TIFF, JPEG, PNG

## 3. Run Basic Processing

```bash
python cli/main.py my_scans --output-dir results
```

## 4. Review Results

Check the report:
```bash
cat results/report.txt
```

View clustered data:
```bash
cat results/clusters.json
```

## 5. Organize Files (Optional)

Copy files into grouped folders:
```bash
python cli/main.py my_scans --output-dir results --organize
```

Files will be organized in:
```
results/organized_files/
├── 000_Invoice 1234 - Customer ABC/
├── 001_Invoice 5678 - Customer XYZ/
└── ...
```

## Common Commands

**Strict grouping (fewer clusters):**
```bash
python cli/main.py my_scans --threshold 0.8
```

**Loose grouping (more clusters):**
```bash
python cli/main.py my_scans --threshold 0.3
```

**Full workflow:**
```bash
python cli/main.py my_scans \
    --output-dir results \
    --threshold 0.5 \
    --organize \
    --verbose
```

**Help:**
```bash
python cli/main.py --help
```

## What Gets Generated

1. **clusters.json** - Complete clustering data
2. **clusters.csv** - File-to-cluster mapping
3. **report.txt** - Readable summary
4. **organized_files/** - Grouped folders (if --organize used)

## Troubleshooting

**Tesseract not found:**
```bash
# Linux
sudo apt-get install tesseract-ocr

# macOS
brew install tesseract
```

**Wrong language?**
Edit config.json or use environment variable:
```bash
export OCR_LANGUAGE=fra  # French
```

**Too many or too few groups?**
Adjust threshold (0-1, default 0.5):
- Lower = more groups
- Higher = fewer groups

## Next Steps

- Review [CONFIG.md](CONFIG.md) for advanced settings
- See [README.md](README.md) for full documentation
- Check [tests/](tests/) for test examples
