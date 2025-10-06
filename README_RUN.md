# How to run this project by double-click (Windows)

Files added:
- `run.bat` — double-click to run `run.py` using the `python` on your PATH.
- `run.ps1` — PowerShell launcher (uses `python` on PATH). If execution is blocked, use `run.vbs`.
- `run.vbs` — VisualBasic wrapper that calls the PowerShell script; useful when PowerShell scripts are blocked.

Behavior and guarantees:
- These launchers call `python run.py` from the project folder, so any edits you make to the Python files are loaded at runtime.
- They do NOT bundle your code into a single exe; they simply make running `run.py` by double-click simple.

If you want a single self-contained executable instead (optional):
1. Install PyInstaller in your environment: `pip install pyinstaller`
2. From this folder run: `pyinstaller --onefile run.py` to produce a single exe in `dist\run.exe`.
   - Note: That exe will embed the current code at build time; to update code you must re-run PyInstaller.

Windows quick run examples:
```powershell
# Double-click run.bat or run.vbs from Explorer.
# Or run from terminal:
./run.bat
powershell -ExecutionPolicy Bypass -File .\run.ps1
``` 

Troubleshooting
- If `python` is not found, install Python and add it to PATH or edit the launchers to point to the full python path.
- To create an exe that updates automatically, consider packaging a tiny bootstrapper that calls the local Python files instead of embedding them; I can help set that up.
