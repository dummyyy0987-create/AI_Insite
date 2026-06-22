from typing import List, Dict, Any
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import Incident, Service, ServiceOffering, Category, Subcategory
from app.core.config import get_settings
from app.core.logging import logger
from app.services.chroma_service import chroma_service

settings = get_settings()

class IncidentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def search_similar_incidents(self, embedding: List[float], top_k: int = None) -> List[Dict[str, Any]]:
        if top_k is None:
            top_k = settings.TOP_K_RESULTS

        logger.info("chromadb_similarity_search_started", top_k=top_k)
        
        # Query ChromaDB Vector Index
        results = chroma_service.search_similar(embedding, top_k)
        
        incidents = []
        if not results or not results["ids"]:
            logger.warning("chromadb_similarity_search_returned_empty")
            return incidents

        for doc_id, metadata, distance in zip(results["ids"], results["metadatas"], results["distances"]):
            incidents.append({
                "incident_id": int(doc_id),
                "service_id": int(metadata.get("service_id", 1)),
                "offering_id": int(metadata.get("offering_id", 1)),
                "category_id": int(metadata.get("category_id", 1)),
                "subcategory_id": int(metadata.get("subcategory_id", 1)),
                "service_name": metadata.get("service_name", "IT Operations"),
                "offering_name": metadata.get("offering_name", "General IT Support"),
                "category_name": metadata.get("category_name", "Software"),
                "subcategory_name": metadata.get("subcategory_name", "Service Request"),
                "distance": float(distance)
            })

        logger.info("chromadb_similarity_search_completed", matches=len(incidents))
        return incidents

    async def get_service_offerings(self, service_id: int):
        query = select(ServiceOffering).where(ServiceOffering.service_id == service_id, ServiceOffering.is_active == True)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_categories_for_offering(self, offering_id: int):
        from app.models.models import offering_category_map
        query = select(Category).join(offering_category_map).where(offering_category_map.c.offering_id == offering_id)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_subcategories_for_category(self, category_id: int):
        query = select(Subcategory).where(Subcategory.category_id == category_id, Subcategory.is_active == True)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_assignment_group_for_offering(self, offering_id: int):
        from app.models.models import OfferingAssignmentMap, AssignmentGroup
        query = select(AssignmentGroup).join(OfferingAssignmentMap).where(OfferingAssignmentMap.offering_id == offering_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
