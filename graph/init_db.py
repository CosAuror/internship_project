"""One-command runner for Neo4j migrations and seed data.

Usage:
    python graph/init_db.py [--clear]
"""
from __future__ import annotations

import argparse
import logging
import subprocess
import sys
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

GRAPH_DIR = Path(__file__).parent


def run_command(cmd: list[str]) -> None:
    """Run a Python subprocess and exit on error."""
    log.info("Running: %s", " ".join(cmd))
    res = subprocess.run([sys.executable, *cmd], check=False)
    if res.returncode != 0:
        log.error("Command failed with exit code %d", res.returncode)
        sys.exit(res.returncode)


def main() -> None:
    """Execute migrations and seeding sequentially."""
    parser = argparse.ArgumentParser(description="Run Neo4j migrations and seed in one step")
    parser.add_argument("--clear", action="store_true", help="Clear database before seeding")
    args = parser.parse_args()

    log.info("Step 1: Running Cypher migrations...")
    run_command([str(GRAPH_DIR / "run_migrations.py")])

    log.info("Step 2: Running Seed generator...")
    seed_args = [str(GRAPH_DIR / "seed" / "seed_data.py")]
    if args.clear:
        seed_args.append("--clear")
    run_command(seed_args)

    log.info("✅ Database initialization (migrations + seed) completed successfully!")


if __name__ == "__main__":
    main()
