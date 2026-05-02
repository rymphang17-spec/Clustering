#!/bin/bash

# Installation script for scanned-file-organizer
# This script installs system dependencies and Python packages

set -e

echo "==========================================="
echo "Scanned File Organizer - Installation"
echo "==========================================="

# Detect OS
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    OS="linux"
    echo "Detected: Linux"
elif [[ "$OSTYPE" == "darwin"* ]]; then
    OS="macos"
    echo "Detected: macOS"
else
    echo "Unsupported OS. Please install dependencies manually."
    exit 1
fi

# Install system dependencies
echo ""
echo "Installing system dependencies..."

if [ "$OS" = "linux" ]; then
    sudo apt-get update
    sudo apt-get install -y tesseract-ocr poppler-utils
elif [ "$OS" = "macos" ]; then
    if ! command -v brew &> /dev/null; then
        echo "Homebrew not found. Please install from https://brew.sh"
        exit 1
    fi
    brew install tesseract poppler
fi

# Install Python dependencies
echo ""
echo "Installing Python dependencies..."

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $PYTHON_VERSION"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install requirements
pip install --upgrade pip
pip install -r requirements.txt

# Verify installation
echo ""
echo "Verifying installation..."

if ! command -v tesseract &> /dev/null; then
    echo "Error: Tesseract not found in PATH"
    exit 1
fi

if ! python3 -c "import pymupdf" 2>/dev/null; then
    echo "Error: pymupdf not installed"
    exit 1
fi

echo ""
echo "==========================================="
echo "Installation Complete!"
echo "==========================================="
echo ""
echo "To activate the virtual environment, run:"
echo "  source venv/bin/activate"
echo ""
echo "To test installation, run:"
echo "  python3 cli/main.py --help"
echo ""
