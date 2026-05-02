#!/usr/bin/env python3
"""Generate test image files for scanned file organizer testing."""

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def create_test_image(filename, text, width=800, height=600):
    """Create a PNG image with text content."""
    # Create white background
    img = Image.new('RGB', (width, height), color='white')
    draw = ImageDraw.Draw(img)

    # Try to use a font, fallback to default
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20)
    except:
        font = ImageFont.load_default()

    # Draw text
    y_position = 50
    for line in text.split('\n'):
        draw.text((50, y_position), line, fill='black', font=font)
        y_position += 30

    # Save image
    img.save(filename, 'PNG')

def main():
    """Generate 30 test files with varying similarity."""
    test_dir = Path(__file__).parent / 'test_samples'
    test_dir.mkdir(exist_ok=True)

    # Group 1: 10 files with more than 2 words similar
    common_phrase = "Invoice Number 12345 for Customer ABC dated January 15, 2024"
    for i in range(1, 11):
        filename = test_dir / f'test_{i:03d}.png'
        content = f"Document {i}\n{common_phrase}\nAdditional text for file {i}"
        create_test_image(filename, content)
        print(f"Created {filename}")

    # Group 2: 14 files with only one similar word ("Invoice")
    for i in range(11, 25):
        filename = test_dir / f'test_{i:03d}.png'
        content = f"Invoice Document {i}\nCustomer XYZ{i}\nDate: February {i}, 2024\nAmount: ${i*100}"
        create_test_image(filename, content)
        print(f"Created {filename}")

    # Group 3: 6 files with no similar words
    unique_contents = [
        "Medical Report for Patient John Smith\nDiagnosis: Hypertension\nPrescribed medication: Lisinopril",
        "Purchase Order PO-789\nVendor: Tech Supplies Inc\nItems: Laptops, Monitors\nTotal: $15,000",
        "Contract Agreement\nBetween: ABC Corp and DEF Ltd\nEffective Date: March 1, 2024\nTerm: 2 years",
        "Receipt from Grocery Store\nItems: Bread, Milk, Eggs\nTotal Paid: $25.50\nDate: Today",
        "Bank Statement\nAccount: 123456789\nBalance: $5,432.10\nTransactions: Various",
        "Insurance Claim Form\nPolicy Number: INS-987654\nClaim Amount: $2,500\nReason: Accident"
    ]

    for i, content in enumerate(unique_contents, 25):
        filename = test_dir / f'test_{i:03d}.png'
        create_test_image(filename, content)
        print(f"Created {filename}")

    print(f"\nGenerated 30 test files in {test_dir}")
    print("Group 1 (001-010): 10 files with >2 similar words")
    print("Group 2 (011-024): 14 files with 1 similar word")
    print("Group 3 (025-030): 6 files with no similar words")

if __name__ == '__main__':
    main()