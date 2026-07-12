#!/bin/bash
echo "Building Packinator Python Port for Linux..."

# Install dependencies if you have a virtualenv setup, or system-wide
pip install -r requirements.txt

# Run PyInstaller
pyinstaller --onefile --windowed --name "Packinator" main.py

echo "Build complete. Executable is in the 'dist' folder."
