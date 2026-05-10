"""Build a Windows .exe with PyInstaller."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
APP_NAME = "CompetitorMonitor"


def clean() -> None:
    for name in ("build", "dist", "__pycache__"):
        path = ROOT / name
        if path.exists():
            shutil.rmtree(path)
            print(f"Removed {path}")
    for spec in ROOT.glob("*.spec"):
        spec.unlink()
        print(f"Removed {spec}")


def build() -> None:
    args = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--name",
        APP_NAME,
        "--onefile",
        "--windowed",
        "--noconfirm",
        "--clean",
        "--add-data",
        f"styles.py{os.pathsep}.",
        "--add-data",
        f"api_client.py{os.pathsep}.",
        "main.py",
    ]
    print("Running:", " ".join(args))
    subprocess.check_call(args, cwd=ROOT)
    exe_name = f"{APP_NAME}.exe" if os.name == "nt" else APP_NAME
    print(f"Built: {ROOT / 'dist' / exe_name}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "clean":
        clean()
    else:
        build()
