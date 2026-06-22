import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.db.session import AsyncSessionLocal
from app.services.cluster_service import ClusterService

async def main():
    async with AsyncSessionLocal() as db:
        service = ClusterService(db)
        print("Running clustering in Python script...")
        try:
            result = await service.run_clustering()
            print(f"Success! Result: {result}")
        except Exception as e:
            import traceback
            print("ERROR occurred:")
            traceback.print_exc()

if __name__ == '__main__':
    asyncio.run(main())
