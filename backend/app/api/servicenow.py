import re
import datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.logging import logger
from app.services.servicenow import servicenow_service
from app.services.chroma_service import chroma_service
from app.services.embedding import embedding_service
from app.models.models import Incident, Service, ServiceOffering, Category, Subcategory, AssignmentGroup
from app.models.models import Cluster, ClusterMember

router = APIRouter(prefix="/servicenow", tags=["ServiceNow Integration"])

@router.post("/feed", status_code=status.HTTP_200_OK)
async def feed_to_servicenow(db: AsyncSession = Depends(get_db)):
    """
    Feeds (migrates) existing Postgres incidents into the simulated ServiceNow platform.
    This acts as a data seeding script to populate ServiceNow.
    """
    try:
        count = await servicenow_service.feed_postgres_incidents(db)
        return {"status": "success", "message": f"Successfully migrated {count} incident records to ServiceNow"}
    except Exception as e:
        logger.error("servicenow_feed_api_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to migrate database to ServiceNow: {str(e)}")

@router.post("/reset-and-seed", status_code=status.HTTP_200_OK)
async def reset_and_seed_servicenow():
    """
    Clears all incident records from the connected ServiceNow instance and
    repopulates it from the local 150-record seed file.
    """
    try:
        count = await servicenow_service.reset_and_seed_from_json()
        return {
            "status": "success",
            "message": f"Reset ServiceNow incidents and seeded {count} records from the local JSON file",
            "count": count
        }
    except Exception as e:
        logger.error("servicenow_reset_seed_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to reset and seed ServiceNow: {str(e)}")

@router.post("/rebuild", status_code=status.HTTP_200_OK)
async def rebuild_servicenow_pipeline(db: AsyncSession = Depends(get_db)):
    """
    Rebuild the full pipeline from the local ServiceNow JSON dataset:
    clear live incidents, seed 150 records, sync to Postgres/ChromaDB, then run HDBSCAN clustering.
    """
    try:
        result = await servicenow_service.rebuild_from_json(db)
        return {
            "status": "success",
            "message": "Rebuilt ServiceNow dataset, embeddings, and clusters from the local JSON file",
            "result": result,
        }
    except Exception as e:
        logger.error("servicenow_rebuild_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to rebuild ServiceNow pipeline: {str(e)}")

@router.get("/debug-counts", status_code=status.HTTP_200_OK)
async def debug_counts(db: AsyncSession = Depends(get_db)):
    """
    Return quick counts for the live ServiceNow source, local relational cache,
    and cluster tables to help verify the rebuild pipeline.
    """
    try:
        try:
            servicenow_incidents = await servicenow_service.get_all_incidents()
            sn_count = len(servicenow_incidents)
        except Exception as e:
            logger.warning(f"Failed to fetch live ServiceNow incidents: {e}")
            sn_count = 0

        postgres_incidents = (await db.execute(select(func.count()).select_from(Incident))).scalar() or 0
        cluster_count = (await db.execute(select(func.count()).select_from(Cluster))).scalar() or 0
        cluster_member_count = (await db.execute(select(func.count()).select_from(ClusterMember))).scalar() or 0

        return {
            "servicenow_incidents": sn_count,
            "postgres_incidents": postgres_incidents,
            "clusters": cluster_count,
            "cluster_members": cluster_member_count,
            "noise_incidents": max(0, postgres_incidents - cluster_member_count),
        }
    except Exception as e:
        logger.error("servicenow_debug_counts_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to collect debug counts: {str(e)}")

@router.post("/sync", status_code=status.HTTP_200_OK)
async def sync_from_servicenow(db: AsyncSession = Depends(get_db)):
    """
    Synchronizes simulated ServiceNow incidents into PostgreSQL and ChromaDB.
    This:
    1. Fetches all tickets from ServiceNow.
    2. Resolves human-readable names to database IDs.
    3. Generates sentence-transformer vector embeddings.
    4. Upserts operational tickets into Postgres (relational cache).
    5. Indexes vectors and document text into ChromaDB.
    """
    try:
        # 1. Fetch tickets from ServiceNow
        sn_incidents = await servicenow_service.get_all_incidents()
        if not sn_incidents:
            return {"status": "success", "message": "No ServiceNow records to synchronize", "count": 0}

        logger.info("sync_started", source="servicenow", count=len(sn_incidents))

        # Start from a clean relational cache so the source-of-truth sync stays exact.
        await db.execute(delete(Incident))
        await db.commit()
        
        # Pre-load taxonomy structures to optimize database lookup speed
        services_map = {s.service_name.lower(): s.service_id for s in (await db.execute(select(Service))).scalars().all()}
        offerings_map = {o.offering_name.lower(): o.offering_id for o in (await db.execute(select(ServiceOffering))).scalars().all()}
        categories_map = {c.category_name.lower(): c.category_id for c in (await db.execute(select(Category))).scalars().all()}
        subcategories_map = {sc.subcategory_name.lower(): sc.subcategory_id for sc in (await db.execute(select(Subcategory))).scalars().all()}
        groups_map = {g.assignment_group_name.lower(): g.assignment_group_id for g in (await db.execute(select(AssignmentGroup))).scalars().all()}
        
        # Clear ChromaDB before bulk index
        chroma_service.clear_collection()
        
        synced_count = 0
        chroma_ids = []
        chroma_embeddings = []
        chroma_documents = []
        chroma_metadatas = []
        seen_numbers = set()
        
        for ticket in sn_incidents:
            number_str = ticket.get("number", "")
            if number_str in seen_numbers:
                logger.warning("sync_skipped_duplicate_number", number=number_str)
                continue
            seen_numbers.add(number_str)

            # Extract numerical id from INC000XXXX
            numeric_match = re.search(r"\d+", number_str)
            incident_id = int(numeric_match.group()) if numeric_match else 9999
            
            # Resolve foreign key IDs from names
            service_id = services_map.get(ticket["u_service"].lower(), 1)
            offering_id = offerings_map.get(ticket["u_service_offering"].lower(), 1)
            category_id = categories_map.get(ticket["category"].lower(), 1)
            subcategory_id = subcategories_map.get(ticket["subcategory"].lower(), 1)
            group_id = groups_map.get(ticket["assignment_group"].lower(), 1)
            
            # 2. Compile document text and generate vector embedding
            short_desc = ticket["short_description"]
            desc = ticket["description"]
            res_notes = ticket["close_notes"]
            
            combined_text = embedding_service.get_combined_text(short_desc, desc, res_notes)
            embedding = embedding_service.encode(combined_text)
            
            if not embedding:
                logger.warning("sync_skipped_no_embedding", ticket=number_str)
                continue
                
            # 3. Upsert incident in PostgreSQL
            # Check if incident already exists to perform clean update or create
            stmt = select(Incident).where(Incident.incident_id == incident_id)
            existing = (await db.execute(stmt)).scalar_one_or_none()
            
            if existing:
                existing.short_description = short_desc
                existing.description = desc
                existing.resolution_notes = res_notes
                existing.service_id = service_id
                existing.offering_id = offering_id
                existing.category_id = category_id
                existing.subcategory_id = subcategory_id
                existing.assignment_group_id = group_id
                existing.embedding = embedding
            else:
                new_inc = Incident(
                    incident_id=incident_id,
                    short_description=short_desc,
                    description=desc,
                    resolution_notes=res_notes,
                    service_id=service_id,
                    offering_id=offering_id,
                    category_id=category_id,
                    subcategory_id=subcategory_id,
                    assignment_group_id=group_id,
                    embedding=embedding
                )
                db.add(new_inc)
                
            # 4. Prepare batch lists for ChromaDB ingestion
            chroma_ids.append(str(incident_id))
            chroma_embeddings.append(embedding)
            chroma_documents.append(combined_text)
            chroma_metadatas.append({
                "incident_id": incident_id,
                "service_id": service_id,
                "offering_id": offering_id,
                "category_id": category_id,
                "subcategory_id": subcategory_id,
                "service_name": ticket["u_service"],
                "offering_name": ticket["u_service_offering"],
                "category_name": ticket["category"],
                "subcategory_name": ticket["subcategory"]
            })
            
            synced_count += 1

        # Save all edits to PostgreSQL
        await db.commit()
        
        # Batch insert into ChromaDB
        if chroma_ids:
            chroma_service.upsert_incidents(
                ids=chroma_ids,
                embeddings=chroma_embeddings,
                documents=chroma_documents,
                metadatas=chroma_metadatas
            )
            
        logger.info("sync_completed", count=synced_count)
        return {
            "status": "success", 
            "message": f"Successfully synchronized {synced_count} records from ServiceNow to ChromaDB and Postgres",
            "count": synced_count
        }
        
    except Exception as e:
        logger.error("servicenow_sync_api_failed", error=str(e))
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Synchronization pipeline failed: {str(e)}")

@router.get("/incidents", response_model=List[dict])
async def get_servicenow_incidents(response: Response):
    """
    Fetch all simulated incident tickets in ServiceNow.
    """
    try:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return await servicenow_service.get_all_incidents()
    except Exception as e:
        logger.error("servicenow_get_incidents_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to fetch ServiceNow incidents: {str(e)}")

@router.post("/incidents", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_servicenow_incident(payload: dict):
    """
    Directly create a new incident ticket in the ServiceNow platform.
    """
    try:
        incident = await servicenow_service.create_incident(payload)
        return incident
    except Exception as e:
        logger.error("servicenow_create_incident_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to create ServiceNow incident: {str(e)}")
