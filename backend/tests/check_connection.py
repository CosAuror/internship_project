"""Check connectivity to Neo4j database without logging credentials."""
from __future__ import annotations

import asyncio
import sys

from neo4j import AsyncGraphDatabase

from core.config import get_settings

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass


async def test_connection() -> None:
    settings = get_settings()
    # Mask password for safety
    masked_uri = settings.neo4j_uri
    print(f"Connecting to: {masked_uri}")
    driver = AsyncGraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password),
    )
    try:
        await driver.verify_connectivity()
        print("Driver verify_connectivity(): SUCCESS")
        async with driver.session(database=settings.neo4j_database) as session:
            result = await session.run("RETURN 1 AS ping")
            record = await result.single()
            if record and record["ping"] == 1:
                print("Query 'RETURN 1': SUCCESS (ping = 1)")
            else:
                print(f"Query returned unexpected: {record}")
    except Exception as e:
        print(f"Connection FAILED: {type(e).__name__}: {e}")
    finally:
        await driver.close()


if __name__ == "__main__":
    asyncio.run(test_connection())
