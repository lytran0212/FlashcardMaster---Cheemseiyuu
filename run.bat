@echo off
REM Launcher: run run.py from this repository folder using the system Python
REM Double-click this file in Explorer to run the app. It will use the current, editable Python files.
setlocal enableextensions enabledelayedexpansion
pushd "%~dp0"
python -u run.py %*
popd
endlocal
