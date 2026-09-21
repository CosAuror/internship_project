"""Run Neo4j Cypher migrations in order.

AuraDB compatibility:
- Strips comments and blank lines
- Executes exactly one Cypher statement per session.run() call
- Loads settings from .env file

Usage:
    python graph/run_migrations.py
    python graph/run_migrations.py --dry-run
"""
from __future__ import annotations

import argparse
import logging
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load .env from workspace root
load_dotenv(Path(__file__).parent.parent / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)


def get_neo4j_driver() -> object:
    """Create and return a Neo4j driver from environment variables."""
    from core.config import get_settings
    settings = get_settings()
    log.info("Connecting to Neo4j at %s as %s", settings.neo4j_uri, settings.neo4j_user)
    return GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password),
    )


def wait_for_neo4j(driver: object, retries: int = 15, delay: float = 2.0) -> None:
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


def parse_cypher_statements(content: str) -> list[str]:
    """Parse a Cypher file into individual executable statements."""
    # Remove single-line comments
    lines = []
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("//"):
            continue
        # Strip inline comments
        line_clean = re.sub(r"//.*$", "", line)
        if line_clean.strip():
            lines.append(line_clean)

    cleaned_text = "\n".join(lines)
    # Split by semicolon
    statements = [s.strip() for s in cleaned_text.split(";") if s.strip()]
    return statements


def run_migration_file(session: object, path: Path, dry_run: bool = False) -> None:
    """Execute a single Cypher migration file statement by statement."""
    content = path.read_text(encoding="utf-8")
    statements = parse_cypher_statements(content)
    log.info("Running migration: %s (%d statements)", path.name, len(statements))
    for i, stmt in enumerate(statements, 1):
        if not stmt:
            continue
        if dry_run:
            log.info("[DRY RUN %d/%d] %s", i, len(statements), stmt[:100].replace("\n", " "))
        else:
            log.info("Executing statement %d/%d from %s", i, len(statements), path.name)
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

    sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))
    from core.config import get_settings
    settings = get_settings()

    driver = get_neo4j_driver()
    try:
        wait_for_neo4j(driver)
        with driver.session(database=settings.neo4j_database) as session:
            for migration_file in migration_files:
                run_migration_file(session, migration_file, dry_run=args.dry_run)
        log.info("All migrations completed successfully.")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
