#!/usr/bin/env python3
"""Web application runner for Scanned File Organizer."""

import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from web.app import app

if __name__ == '__main__':
    print("Starting Scanned File Organizer Web Application...")
    print("Open your browser to: http://localhost:5000")
    print("Press Ctrl+C to stop the server")
    print("-" * 50)

    app.run(
        debug=True,
        host='0.0.0.0',
        port=5001,
        use_reloader=True
    )