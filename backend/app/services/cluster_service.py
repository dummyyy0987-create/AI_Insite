import logging
import asyncio
import numpy as np
from datetime import datetime
from typing import List, Dict, Any
from sklearn.cluster import HDBSCAN, AgglomerativeClustering
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Incident, Cluster, ClusterMember, SuperCluster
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
                if inc.embedding is None:
                    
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

        # Pre-load taxonomy details for fallback mapping
        from sqlalchemy import select
        from app.models.models import Service, ServiceOffering, Category, Subcategory, AssignmentGroup
        
        services_map = {s.service_id: s.service_name for s in (await self.db.execute(select(Service))).scalars().all()}
        offerings_map = {o.offering_id: o.offering_name for o in (await self.db.execute(select(ServiceOffering))).scalars().all()}
        categories_map = {c.category_id: c.category_name for c in (await self.db.execute(select(Category))).scalars().all()}
        subcategories_map = {sc.subcategory_id: sc.subcategory_name for sc in (await self.db.execute(select(Subcategory))).scalars().all()}
        groups_map = {g.assignment_group_id: g.assignment_group_name for g in (await self.db.execute(select(AssignmentGroup))).scalars().all()}

        # 4. Build Cluster objects in parallel using asyncio
        cluster_objs: List[Cluster] = []
        member_objs: List[ClusterMember] = []
        
        llm_sem = asyncio.Semaphore(2)  # Limit concurrent Groq calls to 2 to respect rate limits
        
        async def process_cluster_data(label, incident_ids):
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
            
            local_members = []
            for inc_id in incident_ids:
                local_members.append(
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
            elif old_cluster and old_cluster.cluster_name and not old_cluster.cluster_name.startswith("Cluster "):
                # REUSE existing cluster metadata if it already exists and has a non-generic name
                name = old_cluster.cluster_name
                assignment = old_cluster.assignment_group
                confidence = old_cluster.confidence or 0.8
                summary = old_cluster.summary or "Under review."
                root_cause = old_cluster.root_cause or "Under investigation."
            else:
                # Build representative incident payload for LLM/fallback
                rep_incidents_objs = [inc for inc in incidents if inc.incident_id in reps]
                rep_incidents = []
                for inc in rep_incidents_objs:
                    rep_incidents.append({
                        "description": inc.description,
                        "short_description": inc.short_description,
                        "category": inc.category_id,
                        "subcategory": inc.subcategory_id,
                    })
                
                # Determine smart fallbacks
                subcats_in_cluster = [inc.subcategory_id for inc in rep_incidents_objs if inc.subcategory_id]
                cats_in_cluster = [inc.category_id for inc in rep_incidents_objs if inc.category_id]
                grps_in_cluster = [inc.assignment_group_id for inc in rep_incidents_objs if inc.assignment_group_id]
                
                from collections import Counter
                fallback_subcat = Counter(subcats_in_cluster).most_common(1)
                fallback_cat = Counter(cats_in_cluster).most_common(1)
                fallback_grp = Counter(grps_in_cluster).most_common(1)
                
                subcat_name = subcategories_map.get(fallback_subcat[0][0]) if fallback_subcat else None
                cat_name = categories_map.get(fallback_cat[0][0]) if fallback_cat else "Incident"
                group_name = groups_map.get(fallback_grp[0][0]) if fallback_grp else "L1 Service Desk"
                
                if subcat_name:
                    fallback_name = f"{subcat_name} Issues Group"
                    fallback_summary = f"Automated grouping of incidents related to {subcat_name} under the {cat_name} category."
                    fallback_root_cause = f"Investigating connectivity, configurations, or hardware faults under {subcat_name}."
                else:
                    fallback_name = f"{cat_name} Issues Group"
                    fallback_summary = f"Automated grouping of incidents categorized under {cat_name}."
                    fallback_root_cause = f"Investigating general issues under {cat_name}."

                try:
                    # Throttle LLM calls to respect Groq rate limits
                    async with llm_sem:
                        # Introduce a tiny delay between requests to avoid burst limit triggers
                        await asyncio.sleep(0.5)
                        llm_output = await generate_cluster_metadata(rep_incidents)
                    
                    name = llm_output.get("cluster_name") or fallback_name
                    assignment = llm_output.get("suggested_assignment_group") or group_name
                    confidence = llm_output.get("confidence")
                    if confidence is None:
                        confidence = 0.7
                    else:
                        confidence = float(confidence)
                    summary = llm_output.get("summary") or fallback_summary
                    root_cause = llm_output.get("root_cause") or fallback_root_cause
                except Exception as e:
                    logger.error(f"LLM metadata generation failed for cluster {label}, using fallbacks: {e}")
                    name = fallback_name
                    assignment = group_name
                    confidence = 0.5
                    summary = fallback_summary
                    root_cause = fallback_root_cause

            cluster_obj = Cluster(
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
            return cluster_obj, local_members

        # Run cluster metadata generation concurrently
        tasks = [process_cluster_data(label, incident_ids) for label, incident_ids in clusters_dict.items()]
        results = await asyncio.gather(*tasks)
        
        for cluster_obj, local_members in results:
            cluster_objs.append(cluster_obj)
            member_objs.extend(local_members)

        # 5. Super-Clustering Phase
        # We clear the existing super-clusters first
        await self.repo.clear_super_clusters()
        
        super_cluster_objs = []
        if len(cluster_objs) > 0:
            def normalize(v):
                norm = np.linalg.norm(v)
                return v / norm if norm > 0 else v

            normalized_centroids = np.array([normalize(c.centroid_embedding) for c in cluster_objs])
            
            if len(cluster_objs) >= 2:
                # Run Agglomerative Clustering on normalized cluster centroids
                # A distance threshold of 0.9 on Euclidean space corresponds to ~0.68 cosine similarity
                clustering = AgglomerativeClustering(
                    n_clusters=None,
                    distance_threshold=0.9,
                    metric="euclidean",
                    linkage="average"
                )
                super_labels = clustering.fit_predict(normalized_centroids)
            else:
                super_labels = np.array([0])
            
            unique_labels = set(super_labels)
            
            from app.services.llm import generate_super_cluster_name
            
            for i, label in enumerate(sorted(unique_labels)):
                super_cluster_id = i + 1
                cluster_indices = np.where(super_labels == label)[0]
                child_clusters = [cluster_objs[idx] for idx in cluster_indices]
                child_names = [c.cluster_name for c in child_clusters]
                
                # Gather representative incidents (up to 3) for the super cluster naming prompt
                rep_incidents = []
                # First pass: take up to 1 representative incident from each child cluster
                for c in child_clusters:
                    reps_for_cluster = [m.incident_id for m in member_objs if m.cluster_id == c.cluster_id and m.is_representative]
                    for inc_id in reps_for_cluster[:1]:
                        inc_obj = next((inc for inc in incidents if inc.incident_id == inc_id), None)
                        if inc_obj:
                            rep_incidents.append({
                                "description": inc_obj.description,
                                "short_description": inc_obj.short_description,
                                "category": inc_obj.category_id,
                                "subcategory": inc_obj.subcategory_id
                            })
                
                # Second pass: if we have less than 3, pad with more representative incidents
                if len(rep_incidents) < 3:
                    for c in child_clusters:
                        reps_for_cluster = [m.incident_id for m in member_objs if m.cluster_id == c.cluster_id and m.is_representative]
                        for inc_id in reps_for_cluster:
                            inc_obj = next((inc for inc in incidents if inc.incident_id == inc_id), None)
                            if inc_obj and inc_obj not in rep_incidents:
                                rep_incidents.append({
                                    "description": inc_obj.description,
                                    "short_description": inc_obj.short_description,
                                    "category": inc_obj.category_id,
                                    "subcategory": inc_obj.subcategory_id
                                })
                                if len(rep_incidents) >= 3:
                                    break
                        if len(rep_incidents) >= 3:
                            break

                # Resolve IDs to names for LLM metadata generator
                for inc in rep_incidents:
                    if isinstance(inc.get("category"), int):
                        inc["category"] = categories_map.get(inc["category"], "General")
                    if isinstance(inc.get("subcategory"), int):
                        inc["subcategory"] = subcategories_map.get(inc["subcategory"], "General")

                # Fallback names
                subcats_in_super = []
                cats_in_super = []
                for c in child_clusters:
                    cluster_inc_ids = [m.incident_id for m in member_objs if m.cluster_id == c.cluster_id]
                    inc_objs = [inc for inc in incidents if inc.incident_id in cluster_inc_ids]
                    subcats_in_super.extend([inc.subcategory_id for inc in inc_objs if inc.subcategory_id])
                    cats_in_super.extend([inc.category_id for inc in inc_objs if inc.category_id])

                from collections import Counter
                fallback_subcat = Counter(subcats_in_super).most_common(1)
                fallback_cat = Counter(cats_in_super).most_common(1)

                subcat_str = subcategories_map.get(fallback_subcat[0][0]) if fallback_subcat else None
                cat_str = categories_map.get(fallback_cat[0][0]) if fallback_cat else "General"

                if subcat_str:
                    fallback_name = f"{subcat_str} Related Issues"
                    fallback_summary = f"Super-cluster grouping incidents related to {subcat_str}."
                else:
                    fallback_name = f"{cat_str} Related Issues"
                    fallback_summary = f"Super-cluster grouping incidents related to {cat_str}."

                try:
                    async with llm_sem:
                        await asyncio.sleep(0.5)
                        llm_output = await generate_super_cluster_name(child_names, rep_incidents)
                    super_name = llm_output.get("super_cluster_name") or fallback_name
                    summary = llm_output.get("summary") or fallback_summary
                except Exception as e:
                    logger.error(f"LLM super-cluster name generation failed: {e}")
                    super_name = fallback_name
                    summary = fallback_summary

                total_incidents = sum(c.incident_count for c in child_clusters)

                sc = SuperCluster(
                    super_cluster_id=super_cluster_id,
                    super_cluster_name=super_name,
                    summary=summary,
                    cluster_count=len(child_clusters),
                    total_incident_count=total_incidents
                )
                super_cluster_objs.append(sc)

                # Assign super_cluster_id to child clusters
                for c in child_clusters:
                    c.super_cluster_id = super_cluster_id

        # Persist to DB
        # 1. Clear old cluster members first to avoid duplicate/stale memberships
        await self.repo.clear_all_cluster_members()
        # 2. Save new super clusters first to avoid foreign key violation
        if super_cluster_objs:
            await self.repo.save_super_clusters(super_cluster_objs)
        # 3. Save new clusters (uses on_conflict_do_update)
        await self.repo.save_clusters(cluster_objs)
        # 4. Delete obsolete/old clusters that did not appear in this clustering run
        new_cluster_ids = [c.cluster_id for c in cluster_objs]
        await self.repo.delete_clusters_except(new_cluster_ids)
        # 5. Save new cluster members
        await self.repo.save_cluster_members(member_objs)
        
        return {"clusters_created": len(cluster_objs), "noise_ratio": float((labels == -1).sum() / len(labels))}