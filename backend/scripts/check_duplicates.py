import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.db.session import AsyncSessionLocal
from sqlalchemy import text

async def main():
    async with AsyncSessionLocal() as session:
        # Get count of unique short descriptions
        res = await session.execute(text("SELECT count(distinct short_description) FROM incidents"))
        unique_short_count = res.scalar()
        print(f"Unique short descriptions: {unique_short_count}")

        # Get count of duplicate incidents
        res = await session.execute(text(
            "SELECT short_description, count(*) FROM incidents GROUP BY short_description HAVING count(*) > 1 ORDER BY count(*) DESC LIMIT 10"
        ))
        duplicates = res.all()
        print("Top duplicates:")
        for row in duplicates:
            print(f"  '{row[0]}': {row[1]} times")

if __name__ == '__main__':
    asyncio.run(main())
