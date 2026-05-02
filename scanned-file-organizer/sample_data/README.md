# Sample Data and Test Directory

This directory is for testing the application with sample scanned files.

## Adding Sample Files

1. Create subdirectories for different document types:
   ```
   sample_data/
   ├── invoices/        # Sample invoices
   ├── contracts/       # Sample contracts
   ├── receipts/        # Sample receipts
   └── mixed/           # Mixed document types
   ```

2. Add sample PDF or image files to these directories

## Running Tests

```bash
# Test with sample invoices
python cli/main.py sample_data/invoices --output-dir output/invoice_test

# Test with mixed documents
python cli/main.py sample_data/mixed --output-dir output/mixed_test --organize

# Test with low threshold (more aggressive grouping)
python cli/main.py sample_data/mixed --output-dir output/mixed_test --threshold 0.3
```

## Testing Notes

- For realistic testing, use actual scanned documents or PDFs
- Small image files (~100KB) process quickly for testing
- Test with various document types to validate grouping logic
- Check output reports to verify clustering accuracy
