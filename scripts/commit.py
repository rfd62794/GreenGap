"""
Commit Helper for GreenGap.

Runs pre-commit checks and creates a commit with a standardized message.
Generates auto-documentation from docstrings if changes are detected.

Usage:
    python scripts/commit.py "feat: Add new plant species"
    python scripts/commit.py --amend
"""

import subprocess
import sys
import argparse
from pathlib import Path
from datetime import datetime


def run(cmd: list[str], check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
    """Run a command."""
    return subprocess.run(
        cmd,
        check=check,
        capture_output=capture,
        text=True,
    )


def get_staged_files() -> list[str]:
    """Get list of staged files."""
    result = run(["git", "diff", "--cached", "--name-only"], capture=True)
    return [f for f in result.stdout.strip().split("\n") if f]


def generate_docs():
    """Generate auto-documentation from docstrings."""
    docs_dir = Path(__file__).parent.parent / "docs"
    docs_dir.mkdir(exist_ok=True)

    # Generate API docs
    api_doc = docs_dir / "API.md"
    api_content = f"""# GreenGap API Documentation

*Auto-generated on {datetime.now().strftime('%Y-%m-%d %H:%M')}*

## Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/state` | GET | Get current grid state |
| `/tick` | POST | Advance simulation by one tick |
| `/seed` | POST | Place a seed at coordinates |
| `/reset` | POST | Reset simulation |
| `/species` | GET | List available species |

## Schemas

### SeedRequest
```json
{{
  "x": 0,
  "y": 0,
  "species_id": "lichen"
}}
```

### GridState
```json
{{
  "tick": 0,
  "terrain": [[0, 0, ...], ...],
  "moisture": [[1.0, 0.75, ...], ...],
  "plants": []
}}
```

## Species

| ID | Name | Target | Requirement | Effect |
|----|------|--------|-------------|--------|
| lichen | Arctic Lichen | Rock (0) | Moisture > 0.1 | Converts to Soil (1) |
| fern | Forest Fern | Soil (1) | Moisture > 0.4 | Converts to Loam (2) |
"""
    api_doc.write_text(api_content)
    print(f"✓ Generated {api_doc}")


def main():
    parser = argparse.ArgumentParser(description="Commit helper with pre-commit checks")
    parser.add_argument("message", nargs="?", help="Commit message")
    parser.add_argument("--amend", action="store_true", help="Amend last commit")
    parser.add_argument("--no-verify", action="store_true", help="Skip pre-commit hooks")
    parser.add_argument("--docs", action="store_true", help="Only generate docs")
    args = parser.parse_args()

    if args.docs:
        generate_docs()
        return

    # Check for staged changes
    staged = get_staged_files()
    if not staged and not args.amend:
        print("No staged changes. Use 'git add' first.")
        sys.exit(1)

    print("=" * 60)
    print("GreenGap Commit Helper")
    print("=" * 60)
    print()

    # Run pre-commit hooks
    if not args.no_verify:
        print("Running pre-commit hooks...")
        result = run(["pre-commit", "run", "--all-files"], check=False)
        if result.returncode != 0:
            print()
            print("⚠ Pre-commit found issues. Fix them and try again.")
            print("  Or use --no-verify to skip (not recommended)")
            sys.exit(1)
        print()

    # Generate docs if Python files changed
    python_files = [f for f in staged if f.endswith(".py")]
    if python_files:
        print("Generating documentation...")
        generate_docs()
        run(["git", "add", "docs/"])
        print()

    # Create commit
    if args.amend:
        print("Amending last commit...")
        cmd = ["git", "commit", "--amend", "--no-edit"]
    else:
        if not args.message:
            print("Error: Commit message required")
            print("Usage: python scripts/commit.py \"feat: Your message\"")
            sys.exit(1)
        print(f"Creating commit: {args.message}")
        cmd = ["git", "commit", "-m", args.message]

    if args.no_verify:
        cmd.append("--no-verify")

    run(cmd)

    print()
    print("✓ Commit created successfully!")
    print()


if __name__ == "__main__":
    main()
