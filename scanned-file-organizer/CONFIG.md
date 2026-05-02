# Scanned File Organizer - Configuration

## Local Configuration

Create a `config.json` file in the project root to customize settings:

```json
{
  "tesseract_path": "/usr/bin/tesseract",
  "ocr_language": "eng",
  "text_weight": 0.5,
  "metadata_weight": 0.3,
  "filename_weight": 0.2,
  "default_threshold": 0.5,
  "supported_formats": ["pdf", "tiff", "tif", "jpeg", "jpg", "png"],
  "batch_size": 100,
  "skip_on_error": true
}
```

## Configuration Options

### OCR Settings

- **tesseract_path**: Path to Tesseract executable (auto-detected if null)
- **ocr_language**: Tesseract language code (e.g., 'eng', 'fra', 'deu', 'spa')
  - Use '+' for multiple languages: 'eng+fra'
  - See [Tesseract Languages](https://tesseract-ocr.github.io/tessdoc/Data-Files)

### Similarity Scoring

- **text_weight**: Weight for text similarity (0-1)
- **metadata_weight**: Weight for metadata field matching (0-1)
- **filename_weight**: Weight for filename similarity (0-1)
  - Weights are automatically normalized to sum to 1.0

### Clustering

- **default_threshold**: Default similarity threshold (0-1)
  - 0.0-0.3: Very permissive grouping
  - 0.3-0.6: Moderate grouping
  - 0.6-1.0: Strict grouping

### Processing

- **supported_formats**: List of file extensions to process
- **batch_size**: Number of files to process in parallel batches
- **skip_on_error**: Continue processing if individual file fails

## Environment Variables

Override config with environment variables (optional):

```bash
export TESSERACT_PATH=/usr/bin/tesseract
export OCR_LANGUAGE=fra
export SIMILARITY_THRESHOLD=0.4
```

## Using Configuration Programmatically

```python
from config import Config

# Load from JSON
config = Config.from_json('config.json')

# Create custom config
config = Config(
    ocr_language='fra',
    default_threshold=0.6,
    text_weight=0.6
)

# Save config
config.to_json('my_config.json')
```
