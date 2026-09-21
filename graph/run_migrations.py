"""Run Neo4j Cypher migrations in order.

Usage:
    python graph/run_migrations.py
    python graph/run_migrations.py --dry-run
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from pathlib import Path

from neo4j import GraphDatabase

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)


def get_neo4j_driver() -> object:
    """Create and return a Neo4j driver from environment variables."""
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "changeme123")
    log.info("Connecting to Neo4j at %s as %s", uri, user)
    return GraphDatabase.driver(uri, auth=(user, password))


def wait_for_neo4j(driver: object, retries: int = 30, delay: float = 2.0) -> None:
    """Wait until Neo4j is ready to accept connections."""
    for attempt in range(1, retries + 1):
        try:
            with driver.session() as session:
                session.run("RETURN 1")
            log.info("Neo4j is ready.")
            return
        except Exception as exc:  # noqa: BLE001
            log.warning("Attempt %d/%d: Neo4j not ready (%s)", attempt, retries, exc)
            if attempt < retries:
                time.sleep(delay)
    log.error("Neo4j did not become ready in time. Exiting.")
    sys.exit(1)


def run_migration_file(session: object, path: Path, dry_run: bool = False) -> None:
    """Execute a single Cypher migration file."""
    content = path.read_text(encoding="utf-8")
    # Split on semicolons, strip comments and blank lines
    statements = [
        s.strip()
        for s in content.split(";")
        if s.strip() and not s.strip().startswith("//")
    ]
    log.info("Running migration: %s (%d statements)", path.name, len(statements))
    for stmt in statements:
        if not stmt:
            continue
        if dry_run:
            log.info("[DRY RUN] %s", stmt[:120])
        else:
            session.run(stmt)


def main() -> None:
    """Entry point for running all migrations."""
    parser = argparse.ArgumentParser(description="Run Neo4j Cypher migrations")
    parser.add_argument("--dry-run", action="store_true", help="Print statements without executing")
    args = parser.parse_args()

    migrations_dir = Path(__file__).parent / "migrations"
    if not migrations_dir.exists():
        log.error("Migrations directory not found: %s", migrations_dir)
        sys.exit(1)

    migration_files = sorted(migrations_dir.glob("*.cypher"))
    if not migration_files:
        log.warning("No migration files found in %s", migrations_dir)
        return

    driver = get_neo4j_driver()
    try:
        wait_for_neo4j(driver)
        db = os.getenv("NEO4J_DATABASE", "neo4j")
        with driver.session(database=db) as session:
            for migration_file in migration_files:
                run_migration_file(session, migration_file, dry_run=args.dry_run)
        log.info("All migrations completed successfully.")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
