import logging
import asyncio
import numpy as np
from datetime import datetime
from typing import List, Dict, Any
from sklearn.cluster import HDBSCAN
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Incident, Cluster, ClusterMember
from app.repositories.cluster_repository import ClusterRepository
from app.services.llm import generate_cluster_metadata
from app.core.config import get_settings

logger = logging.getLogger(__name__)

class ClusterService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = ClusterRepository(db)
        self.settings = get_settings()

    async def run_clustering(self) -> Dict[str, Any]:
        # 1. Dynamically compute weights and weighted embeddings for incidents that need it
        from app.services.llm import get_incident_field_weights
        from app.services.embedding import embedding_service
        
        incidents_data = await self.repo.get_all_incidents_with_taxonomy()
        
        sem = asyncio.Semaphore(10) # limit to 10 concurrent requests to Groq
        
        async def process_incident(inc, cat_name, subcat_name):
            async with sem:
                if (inc.description_weight is None or 
                    inc.subdescription_weight is None or 
                    inc.category_weight is None or 
                    inc.subcategory_weight is None or
                    inc.embedding is None):
                    
                    try:
                        weights = await get_incident_field_weights(
                            description=inc.description or "",
                            short_description=inc.short_description or "",
                            category_name=cat_name or "",
                            subcategory_name=subcat_name or ""
                        )
                        
                        inc.description_weight = weights["description_weight"]
                        inc.subdescription_weight = weights["subdescription_weight"]
                        inc.category_weight = weights["category_weight"]
                        inc.subcategory_weight = weights["subcategory_weight"]
                        
                        desc_emb = embedding_service.encode(inc.description or "") or [0.0]*384
                        sub_emb = embedding_service.encode(inc.short_description or "") or [0.0]*384
                        cat_emb = embedding_service.encode(cat_name or "") or [0.0]*384
                        subcat_emb = embedding_service.encode(subcat_name or "") or [0.0]*384
                        
                        weighted_emb = embedding_service.compute_weighted_embedding(
                            desc_emb=desc_emb,
                            sub_emb=sub_emb,
                            cat_emb=cat_emb,
                            subcat_emb=subcat_emb,
                            weights=weights
                        )
                        inc.embedding = weighted_emb
                        return True
                    except Exception as exc:
                        logger.error(f"Error processing incident {inc.incident_id}: {exc}")
                        return False
                return False

        # Run weightage updates in parallel with Semaphore 10
        tasks = [process_incident(inc, cat_name, subcat_name) for inc, cat_name, subcat_name in incidents_data]
        results = await asyncio.gather(*tasks)
        updated_count = sum(1 for r in results if r)
        
        if updated_count > 0:
            await self.repo.db.commit()
            logger.info(f"Updated dynamic weights and embeddings for {updated_count} incidents.")
            
        # Re-fetch incidents with updated embeddings
        incidents = await self.repo.get_all_embeddings()
        ids = [inc.incident_id for inc in incidents]
        embeddings = np.array([inc.embedding for inc in incidents])

        # 2. Run HDBSCAN
        clusterer = HDBSCAN(
            min_cluster_size=self.settings.HDBSCAN_MIN_CLUSTER_SIZE,
            min_samples=2,
            metric=self.settings.HDBSCAN_METRIC,
        )
        labels = clusterer.fit_predict(embeddings)

        # 3. Group incidents by cluster label
        clusters_dict: Dict[int, List[int]] = {}
        for idx, label in enumerate(labels):
            if label == -1:
                # Noise, treat as UNCLUSTERED later
                continue
            clusters_dict.setdefault(label, []).append(ids[idx])

        # 4. Build Cluster objects
        cluster_objs: List[Cluster] = []
        member_objs: List[ClusterMember] = []
        for label, incident_ids in clusters_dict.items():
            # Compute centroid
            cluster_embeddings = embeddings[[ids.index(i) for i in incident_ids]]
            centroid = cluster_embeddings.mean(axis=0).tolist()
            # Statistics
            incident_count = len(incident_ids)
            # avg similarity to centroid (cosine similarity)
            norm_cent = np.linalg.norm(centroid)
            sims = [np.dot(emb, centroid) / (np.linalg.norm(emb) * norm_cent) for emb in cluster_embeddings]
            avg_similarity = float(np.mean(sims))
            # simple density as incident_count / (1 + variance of distances)
            distances = [1 - s for s in sims]
            variance = float(np.var(distances))
            cluster_density = incident_count / (1 + variance)
            noise_ratio = float((labels == -1).sum() / len(labels))
            # Representative incidents (top 3 by similarity)
            top_idxs = np.argsort(sims)[-3:]
            reps = [incident_ids[i] for i in top_idxs]
            for inc_id in incident_ids:
                member_objs.append(
                    ClusterMember(
                        cluster_id=label,
                        incident_id=inc_id,
                        distance=1 - sims[incident_ids.index(inc_id)],
                        is_representative=inc_id in reps,
                    )
                )

            # Retrieve previous cluster to handle versioning and trends
            old_cluster = await self.repo.get_cluster_by_id(label)
            
            # Versioning & Trend logic
            version = 1
            trend_score = 0.0
            emerging_problem_flag = False
            
            if old_cluster and old_cluster.centroid_embedding:
                # Cosine similarity between old and new centroid
                a_cent = np.array(centroid)
                b_cent = np.array(old_cluster.centroid_embedding)
                norm_a = np.linalg.norm(a_cent)
                norm_b = np.linalg.norm(b_cent)
                if norm_a > 0 and norm_b > 0:
                    sim_centroids = float(np.dot(a_cent, b_cent) / (norm_a * norm_b))
                else:
                    sim_centroids = 1.0
                
                # If similarity is lower than threshold, increment version
                if sim_centroids < self.settings.CLUSTER_VERSION_BUMP_SIMILARITY:
                    version = old_cluster.cluster_version + 1
                else:
                    version = old_cluster.cluster_version
                
                # Trend is simple difference in ticket count
                trend_score = float(incident_count - old_cluster.incident_count)
                # Flag as emerging if ticket volume grows significantly (e.g. by 2+ tickets)
                if trend_score >= 2.0:
                    emerging_problem_flag = True

            # Check for human feedback
            feedback = await self.repo.get_feedback(label)
            if feedback:
                name = feedback.approved_name
                assignment = feedback.approved_assignment_group
                confidence = 1.0
                summary = old_cluster.summary if old_cluster else "Human-reviewed custom cluster."
                root_cause = old_cluster.root_cause if old_cluster else "Under investigation."
            else:
                # Build representative incident payload for LLM
                rep_incidents = []
                for inc in incidents:
                    if inc.incident_id in reps:
                        rep_incidents.append({
                            "description": inc.description,
                            "short_description": inc.short_description,
                            "category": inc.category_id,
                            "subcategory": inc.subcategory_id,
                        })
                try:
                    llm_output = await generate_cluster_metadata(rep_incidents)
                    name = llm_output.get("cluster_name", f"Cluster {label}")
                    assignment = llm_output.get("suggested_assignment_group", "App Support L1")
                    confidence = llm_output.get("confidence", 0.0)
                    summary = llm_output.get("summary", "No summary generated.")
                    root_cause = llm_output.get("root_cause", "No root cause generated.")
                except Exception as e:
                    logger.error(f"LLM metadata generation failed: {e}")
                    name = f"Cluster {label}"
                    assignment = "App Support L1"
                    confidence = 0.5
                    summary = "Automatic backup summary due to LLM error."
                    root_cause = "Pending automatic investigation."

            cluster_objs.append(
                Cluster(
                    cluster_id=label,
                    cluster_name=name,
                    summary=summary,
                    root_cause=root_cause,
                    assignment_group=assignment,
                    confidence=confidence,
                    centroid_embedding=centroid,
                    incident_count=incident_count,
                    avg_similarity=avg_similarity,
                    cluster_density=cluster_density,
                    variance=variance,
                    noise_ratio=noise_ratio,
                    last_reclustered_at=datetime.utcnow(),
                    cluster_version=version,
                    trend_score=trend_score,
                    emerging_problem_flag=emerging_problem_flag,
                )
            )

        # Persist to DB
        # 1. Clear old cluster members first to avoid duplicate/stale memberships
        await self.repo.clear_all_cluster_members()
        # 2. Save new clusters (uses on_conflict_do_update)
        await self.repo.save_clusters(cluster_objs)
        # 3. Delete obsolete/old clusters that did not appear in this clustering run
        new_cluster_ids = [c.cluster_id for c in cluster_objs]
        await self.repo.delete_clusters_except(new_cluster_ids)
        # 4. Save new cluster members
        await self.repo.save_cluster_members(member_objs)
        
        return {"clusters_created": len(cluster_objs), "noise_ratio": float((labels == -1).sum() / len(labels))}
