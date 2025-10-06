@echo off
REM Build a single-file executable using PyInstaller for the launcher.
REM The produced exe will call the system Python to run run.py, so runtime
REM source files remain editable.

where python >nul 2>&1 || (
  echo Python not found on PATH. Install Python and ensure it's on PATH.
  exit /b 1
)

pip install --upgrade pyinstaller >nul

REM Create a onefile exe for launcher.py; the resulting exe will be in dist\launcher.exe
pyinstaller --onefile --noconsole launcher.py

echo Build finished. See dist\launcher.exe
