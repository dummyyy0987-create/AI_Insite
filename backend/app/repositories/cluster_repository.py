import logging
from typing import List, Optional, Tuple
from sqlalchemy import select, func, delete, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import Cluster, ClusterMember, Incident, Category, Subcategory, AssignmentGroup, SuperCluster

logger = logging.getLogger(__name__)

class ClusterRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all_embeddings(self) -> List[Incident]:
        """Fetch all incidents with non‑null embedding"""
        stmt = select(Incident).where(Incident.embedding != None)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def save_clusters(self, clusters: List[Cluster]) -> None:
        """Bulk insert or upsert a list of Cluster objects"""
        for cluster in clusters:
            stmt = insert(Cluster).values(
                cluster_id=cluster.cluster_id,
                super_cluster_id=cluster.super_cluster_id,
                cluster_name=cluster.cluster_name,
                summary=cluster.summary,
                root_cause=cluster.root_cause,
                assignment_group=cluster.assignment_group,
                confidence=cluster.confidence,
                centroid_embedding=cluster.centroid_embedding,
                incident_count=cluster.incident_count,
                avg_similarity=cluster.avg_similarity,
                cluster_density=cluster.cluster_density,
                variance=cluster.variance,
                noise_ratio=cluster.noise_ratio,
                last_reclustered_at=cluster.last_reclustered_at,
                cluster_version=cluster.cluster_version,
                trend_score=cluster.trend_score,
                emerging_problem_flag=cluster.emerging_problem_flag,
            ).on_conflict_do_update(
                index_elements=[Cluster.cluster_id],
                set_={
                    "super_cluster_id": cluster.super_cluster_id,
                    "cluster_name": cluster.cluster_name,
                    "summary": cluster.summary,
                    "root_cause": cluster.root_cause,
                    "assignment_group": cluster.assignment_group,
                    "confidence": cluster.confidence,
                    "centroid_embedding": cluster.centroid_embedding,
                    "incident_count": cluster.incident_count,
                    "avg_similarity": cluster.avg_similarity,
                    "cluster_density": cluster.cluster_density,
                    "variance": cluster.variance,
                    "noise_ratio": cluster.noise_ratio,
                    "last_reclustered_at": cluster.last_reclustered_at,
                    "cluster_version": cluster.cluster_version,
                    "trend_score": cluster.trend_score,
                    "emerging_problem_flag": cluster.emerging_problem_flag,
                    "updated_at": func.now(),
                },
            )
            await self.db.execute(stmt)
        await self.db.commit()

    async def save_cluster_members(self, members: List[ClusterMember]) -> None:
        """Bulk insert ClusterMember rows"""
        for member in members:
            stmt = insert(ClusterMember).values(
                cluster_id=member.cluster_id,
                incident_id=member.incident_id,
                distance=member.distance,
                is_representative=member.is_representative,
            ).on_conflict_do_nothing()
            await self.db.execute(stmt)
        await self.db.commit()

    async def get_cluster_by_id(self, cluster_id: int) -> Optional[Cluster]:
        stmt = select(Cluster).where(Cluster.cluster_id == cluster_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all_clusters(self) -> List[Cluster]:
        from sqlalchemy.orm import selectinload
        stmt = select(Cluster).options(selectinload(Cluster.super_cluster))
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_cluster_members(self, cluster_id: int) -> List[ClusterMember]:
        stmt = select(ClusterMember).where(ClusterMember.cluster_id == cluster_id)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def save_super_clusters(self, super_clusters: List[SuperCluster]) -> None:
        """Bulk insert or upsert a list of SuperCluster objects"""
        for sc in super_clusters:
            stmt = insert(SuperCluster).values(
                super_cluster_id=sc.super_cluster_id,
                super_cluster_name=sc.super_cluster_name,
                summary=sc.summary,
                cluster_count=sc.cluster_count,
                total_incident_count=sc.total_incident_count,
            ).on_conflict_do_update(
                index_elements=[SuperCluster.super_cluster_id],
                set_={
                    "super_cluster_name": sc.super_cluster_name,
                    "summary": sc.summary,
                    "cluster_count": sc.cluster_count,
                    "total_incident_count": sc.total_incident_count,
                    "updated_at": func.now(),
                }
            )
            await self.db.execute(stmt)
        await self.db.commit()

    async def get_all_super_clusters(self) -> List[SuperCluster]:
        from sqlalchemy.orm import selectinload
        stmt = select(SuperCluster).options(selectinload(SuperCluster.clusters))
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def clear_super_clusters(self) -> None:
        """Clear all records from super_clusters table and reset FKs in clusters table"""
        await self.db.execute(update(Cluster).values(super_cluster_id=None))
        await self.db.execute(delete(SuperCluster))
        await self.db.commit()

    async def upsert_feedback(self, cluster_id: int, approved_name: str, approved_group: str, reviewer: str) -> None:
        from app.models.models import ClusterFeedback
        stmt = insert(ClusterFeedback).values(
            cluster_id=cluster_id,
            approved_name=approved_name,
            approved_assignment_group=approved_group,
            reviewed_by=reviewer,
        ).on_conflict_do_update(
            index_elements=[ClusterFeedback.cluster_id],
            set_={
                "approved_name": approved_name,
                "approved_assignment_group": approved_group,
                "reviewed_by": reviewer,
                "approved_at": func.now(),
            },
        )
        await self.db.execute(stmt)
        await self.db.commit()

    async def get_feedback(self, cluster_id: int) -> Optional["ClusterFeedback"]:
        from app.models.models import ClusterFeedback
        stmt = select(ClusterFeedback).where(ClusterFeedback.cluster_id == cluster_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_cluster_incidents_paginated(
        self, cluster_id: int, skip: int = 0, limit: int = 20, search: Optional[str] = None
    ) -> Tuple[List[dict], int]:
        from sqlalchemy import or_
        
        # Base query for joins
        base_query = (
            select(
                Incident.incident_id,
                Incident.short_description,
                Incident.description,
                Category.category_name,
                Subcategory.subcategory_name,
                AssignmentGroup.assignment_group_name,
                ClusterMember.distance,
                Incident.created_at
            )
            .select_from(ClusterMember)
            .join(Incident, ClusterMember.incident_id == Incident.incident_id)
            .outerjoin(Category, Incident.category_id == Category.category_id)
            .outerjoin(Subcategory, Incident.subcategory_id == Subcategory.subcategory_id)
            .outerjoin(AssignmentGroup, Incident.assignment_group_id == AssignmentGroup.assignment_group_id)
            .where(ClusterMember.cluster_id == cluster_id)
        )
        
        # Apply search if provided
        if search:
            search_term = f"%{search}%"
            base_query = base_query.where(
                or_(
                    Incident.short_description.ilike(search_term),
                    Incident.description.ilike(search_term)
                )
            )

        # Count total matching incidents
        count_stmt = select(func.count()).select_from(base_query.subquery())
        total_count = (await self.db.execute(count_stmt)).scalar() or 0

        # Fetch paginated items
        stmt = base_query.order_by(ClusterMember.distance.asc()).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        rows = result.all()
        
        incidents = []
        for row in rows:
            incidents.append({
                "incident_id": row.incident_id,
                "short_description": row.short_description,
                "description": row.description,
                "category_name": row.category_name,
                "subcategory_name": row.subcategory_name,
                "assignment_group_name": row.assignment_group_name,
                "similarity_score": 1.0 - (row.distance or 0.0), # Assuming distance is cosine distance (1 - sim)
                "created_at": row.created_at
            })
            
        return incidents, total_count

    async def clear_all_cluster_members(self) -> None:
        """Clear all records from cluster_members table"""
        await self.db.execute(delete(ClusterMember))
        await self.db.commit()

    async def delete_clusters_except(self, active_ids: List[int]) -> None:
        """Delete old clusters that are not in the new active clusters list"""
        if not active_ids:
            stmt = delete(Cluster)
        else:
            stmt = delete(Cluster).where(Cluster.cluster_id.not_in(active_ids))
        await self.db.execute(stmt)
        await self.db.commit()

    async def get_all_incidents_with_taxonomy(self) -> List[Tuple[Incident, str, str]]:
        """Fetch all incidents joined with their category and subcategory names"""
        stmt = (
            select(Incident, Category.category_name, Subcategory.subcategory_name)
            .join(Category, Incident.category_id == Category.category_id)
            .join(Subcategory, Incident.subcategory_id == Subcategory.subcategory_id)
        )
        result = await self.db.execute(stmt)
        return result.all()
