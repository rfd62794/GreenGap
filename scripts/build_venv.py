"""
Build Virtual Environment for GreenGap.

Creates a fresh .venv with all dependencies and pre-commit hooks.
Cross-platform Python script.

Usage:
    python scripts/build_venv.py
"""

import subprocess
import sys
import shutil
from pathlib import Path


def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    """Run a command and print output."""
    print(f"  > {' '.join(cmd)}")
    return subprocess.run(cmd, check=check)


def main():
    print("=" * 60)
    print("Building GreenGap Virtual Environment")
    print("=" * 60)
    print()

    project_root = Path(__file__).parent.parent
    venv_path = project_root / ".venv"

    # Check Python version
    if sys.version_info < (3, 12):
        print(f"⚠ Python 3.12+ recommended (current: {sys.version})")
    print(f"✓ Using Python {sys.version}")
    print()

    # Remove existing venv
    if venv_path.exists():
        print("Removing existing .venv...")
        shutil.rmtree(venv_path)
        print()

    # Create virtual environment
    print("Creating virtual environment...")
    run([sys.executable, "-m", "venv", str(venv_path)])
    print()

    # Determine pip/python paths
    if sys.platform == "win32":
        pip_path = venv_path / "Scripts" / "pip.exe"
        python_path = venv_path / "Scripts" / "python.exe"
    else:
        pip_path = venv_path / "bin" / "pip"
        python_path = venv_path / "bin" / "python"

    # Upgrade pip
    print("Upgrading pip...")
    run([str(python_path), "-m", "pip", "install", "--upgrade", "pip"])
    print()

    # Install dependencies
    print("Installing dependencies...")
    run([str(pip_path), "install", "-e", ".[dev]"])
    print()

    # Install pre-commit hooks
    print("Installing pre-commit hooks...")
    precommit_path = venv_path / ("Scripts" if sys.platform == "win32" else "bin") / "pre-commit"
    if precommit_path.exists():
        run([str(precommit_path), "install"], check=False)
    else:
        print("  (pre-commit not found, skipping)")
    print()

    print("=" * 60)
    print("✓ Virtual Environment Ready!")
    print("=" * 60)
    print()

    if sys.platform == "win32":
        print("To activate:")
        print("  .venv\\Scripts\\activate")
    else:
        print("To activate:")
        print("  source .venv/bin/activate")
    print()
    print("To run the server:")
    print("  python -m uvicorn backend.main:app --reload")
    print()
    print("To run tests:")
    print("  pytest")
    print()


if __name__ == "__main__":
    main()
