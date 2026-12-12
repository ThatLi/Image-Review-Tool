"""Launch Photo Scout with usage statistics disabled, from any working folder."""
from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parent
    return subprocess.run(
        [sys.executable, '-m', 'streamlit', 'run', str(root/'app.py'),
         '--browser.gatherUsageStats=false'],
        cwd=root,
    ).returncode


if __name__ == '__main__':
    raise SystemExit(main())
