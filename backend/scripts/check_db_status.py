import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.db.session import AsyncSessionLocal
from sqlalchemy import text

async def main():
    async with AsyncSessionLocal() as session:
        # Count total incidents
        res = await session.execute(text("SELECT count(*) FROM incidents"))
        count = res.scalar()
        print(f"Total incidents: {count}")

        # Count incidents with embedding
        res = await session.execute(text("SELECT count(*) FROM incidents WHERE embedding IS NOT NULL"))
        emb_count = res.scalar()
        print(f"Incidents with embedding: {emb_count}")

        # Count incidents with weights
        res = await session.execute(text("SELECT count(*) FROM incidents WHERE description_weight IS NOT NULL"))
        weight_count = res.scalar()
        print(f"Incidents with weights: {weight_count}")

        # Count clusters
        res = await session.execute(text("SELECT count(*) FROM clusters"))
        cluster_count = res.scalar()
        print(f"Clusters: {cluster_count}")

        # Count cluster members
        res = await session.execute(text("SELECT count(*) FROM cluster_members"))
        member_count = res.scalar()
        print(f"Cluster members: {member_count}")

if __name__ == '__main__':
    asyncio.run(main())
