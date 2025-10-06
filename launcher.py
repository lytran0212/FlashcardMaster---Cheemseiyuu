"""Launcher that invokes the system Python to run run.py in the same folder.

This script prefers to call a system 'python' or the 'py' launcher so that the
actual project Python files are read from disk at runtime (you can edit them
and the launcher will pick up changes).

If you later build this file into an exe, the exe will just call the system
python to run the project's `run.py` (so source edits still apply).
"""
import os
import subprocess
import sys


def find_and_run():
    here = os.path.dirname(os.path.abspath(__file__))
    # Order: 'python', 'py' (Windows launcher), fallback to sys.executable
    candidates = [
        ["python", "-u", "run.py"],
        ["py", "-3", "-u", "run.py"],
        [sys.executable, "-u", "run.py"],
    ]

    for cmd in candidates:
        try:
            print(f"Trying: {cmd[0]} ...")
            completed = subprocess.run(cmd, cwd=here)
            # Exit with whatever return code the child returned
            sys.exit(completed.returncode)
        except FileNotFoundError:
            continue
        except Exception as e:
            print(f"Launcher: failed to run {cmd[0]}: {e}")

    print("No suitable Python runtime found on PATH. Install Python or edit this launcher to point to the interpreter.")
    sys.exit(1)


if __name__ == "__main__":
    find_and_run()
