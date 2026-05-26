import asyncio
from sqlalchemy import text
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.db.session import engine

async def check_extensions():
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT name FROM pg_available_extensions WHERE name = 'vector';"))
        row = result.fetchone()
        if row:
            print("FOUND: pgvector extension is available in the system.")
        else:
            print("NOT FOUND: pgvector extension is NOT available in the system.")
            
        result = await conn.execute(text("SELECT version();"))
        print(f"PostgreSQL version: {result.scalar()}")

if __name__ == "__main__":
    asyncio.run(check_extensions())
