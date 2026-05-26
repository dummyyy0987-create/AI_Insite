from typing import List, Dict, Any
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import Incident, Service, ServiceOffering, Category, Subcategory
from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()

class IncidentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def search_similar_incidents(self, embedding: List[float], top_k: int = None) -> List[Dict[str, Any]]:
        if top_k is None:
            top_k = settings.TOP_K_RESULTS

        # Fetch all incidents and their related info
        # In a real large-scale app, we'd use a vector DB or pgvector, 
        # but here we fallback to Python similarity for compatibility.
        query = select(
            Incident, Service, ServiceOffering, Category, Subcategory
        ).join(Service, Incident.service_id == Service.service_id)\
         .join(ServiceOffering, Incident.offering_id == ServiceOffering.offering_id)\
         .join(Category, Incident.category_id == Category.category_id)\
         .join(Subcategory, Incident.subcategory_id == Subcategory.subcategory_id)
        
        result = await self.db.execute(query)
        
        def cosine_similarity(v1, v2):
            import math
            dot_product = sum(a*b for a, b in zip(v1, v2))
            magnitude1 = math.sqrt(sum(a*a for a in v1))
            magnitude2 = math.sqrt(sum(b*b for b in v2))
            if magnitude1 == 0 or magnitude2 == 0:
                return 0.0
            return dot_product / (magnitude1 * magnitude2)

        incidents = []
        for incident, service, offering, category, subcategory in result:
            # incident.embedding is stored as a list/dict in JSONB
            # Distance = 1 - similarity
            sim = cosine_similarity(embedding, incident.embedding)
            distance = 1.0 - sim
            
            incidents.append({
                "incident_id": incident.incident_id,
                "service_id": incident.service_id,
                "offering_id": incident.offering_id,
                "category_id": incident.category_id,
                "subcategory_id": incident.subcategory_id,
                "service_name": service.service_name,
                "offering_name": offering.offering_name,
                "category_name": category.category_name,
                "subcategory_name": subcategory.subcategory_name,
                "distance": distance
            })
            
        # Sort by distance (ascending)
        incidents.sort(key=lambda x: x["distance"])
        return incidents[:top_k]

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
