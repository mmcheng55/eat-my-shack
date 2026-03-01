#!/usr/bin/env python3
"""Simple script to test Supabase connection"""

import asyncio
import asyncpg
import sys
import os

# Supabase connection URL - using session pooler (port 6543)
DATABASE_URL = "postgresql://postgres.dnqljxkjuhwkpfacfvwa:{password}@aws-1-ap-northeast-2.pooler.supabase.com:5432/postgres"


async def test_connection():
    try:
        print("Attempting to connect to Supabase...")
        conn = await asyncpg.connect(
            DATABASE_URL.format(password=os.getenv("SUPABASE_PASSWORD"))
        )

        print("✓ Connected successfully!")

        # Test a simple query
        version = await conn.fetchval("SELECT version()")
        print(f"✓ PostgreSQL version: {version}")

        await conn.close()
        print("✓ Connection closed")

        return True
    except Exception as e:
        print(f"✗ Connection failed: {e}")
        return False


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()  # Load environment variables from .env file
    success = asyncio.run(test_connection())
    sys.exit(0 if success else 1)
