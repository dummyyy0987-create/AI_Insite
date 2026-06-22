import asyncio
import sys
import os
import numpy as np
from sklearn.cluster import HDBSCAN
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.db.session import AsyncSessionLocal
from app.repositories.cluster_repository import ClusterRepository
from app.core.config import get_settings

async def main():
    async with AsyncSessionLocal() as db:
        repo = ClusterRepository(db)
        settings = get_settings()
        incidents = await repo.get_all_embeddings()
        if not incidents:
            print("No incidents with embeddings found.")
            return
        
        embeddings = np.array([inc.embedding for inc in incidents])
        print(f"Loaded {len(embeddings)} embeddings of shape {embeddings.shape}")
        
        clusterer = HDBSCAN(
            min_cluster_size=settings.HDBSCAN_MIN_CLUSTER_SIZE,
            min_samples=2,
            metric=settings.HDBSCAN_METRIC,
        )
        labels = clusterer.fit_predict(embeddings)
        
        unique_labels = set(labels)
        print(f"Unique HDBSCAN labels found: {unique_labels}")
        print(f"Number of clusters (excluding noise -1): {len([l for l in unique_labels if l != -1])}")
        
        # Count elements in each label
        for label in sorted(unique_labels):
            count = np.sum(labels == label)
            print(f"  Label {label}: {count} incidents")

if __name__ == '__main__':
    asyncio.run(main())
