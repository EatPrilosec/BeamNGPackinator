@echo off
echo Building Packinator Python Port for Windows...

rem Install dependencies
pip install -r requirements.txt

rem Run PyInstaller
pyinstaller --onefile --windowed --name "Packinator" main.py

echo Build complete. Executable is in the 'dist' folder.
pause
