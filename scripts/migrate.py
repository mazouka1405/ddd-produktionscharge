#!/usr/bin/env python3
"""
Migration runner script for Docker deployment
"""

import os
import sys
import subprocess
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


def run_migrations():
    """Run Alembic migrations"""
    try:
        # Change to the project root directory
        os.chdir(Path(__file__).parent.parent)

        # Run alembic upgrade head
        result = subprocess.run(
            ["alembic", "upgrade", "head"], check=True, capture_output=True, text=True
        )

        print("✅ Migrations completed successfully")
        print(result.stdout)

    except subprocess.CalledProcessError as e:
        print(f"❌ Migration failed: {e}")
        print(f"Error output: {e.stderr}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    run_migrations()
