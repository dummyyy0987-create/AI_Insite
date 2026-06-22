from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.core.config import get_settings
from app.repositories.cluster_repository import ClusterRepository
from app.services.cluster_service import ClusterService
from app.schemas.cluster import ClusterOut, ClusterDetailOut, PredictIn, PredictOut, FeedbackIn, FeedbackOut, PaginatedClusterIncidentsOut, SuperClusterOut
from typing import List, Optional

router = APIRouter(prefix="/clusters", tags=["Clustering"])

@router.post("/run", status_code=status.HTTP_202_ACCEPTED)
async def run_clustering(db: AsyncSession = Depends(get_db)):
    service = ClusterService(db)
    result = await service.run_clustering()
    return {"detail": "Clustering started", "result": result}

@router.get("/super", response_model=List[SuperClusterOut])
async def list_super_clusters(db: AsyncSession = Depends(get_db)):
    repo = ClusterRepository(db)
    super_clusters = await repo.get_all_super_clusters()
    return super_clusters

@router.get("/", response_model=List[ClusterOut])
async def list_clusters(db: AsyncSession = Depends(get_db)):
    repo = ClusterRepository(db)
    clusters = await repo.get_all_clusters()
    return clusters

@router.get("/{cluster_id}", response_model=ClusterDetailOut)
async def get_cluster(cluster_id: int, db: AsyncSession = Depends(get_db)):
    repo = ClusterRepository(db)
    cluster = await repo.get_cluster_by_id(cluster_id)
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    members = await repo.get_cluster_members(cluster_id)
    cluster.members = members  # attach for response
    return cluster

@router.get("/{cluster_id}/incidents", response_model=PaginatedClusterIncidentsOut)
async def get_cluster_incidents(
    cluster_id: int, 
    skip: int = 0, 
    limit: int = 20, 
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    repo = ClusterRepository(db)
    cluster = await repo.get_cluster_by_id(cluster_id)
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
        
    incidents, total = await repo.get_cluster_incidents_paginated(
        cluster_id=cluster_id, 
        skip=skip, 
        limit=limit, 
        search=search
    )
    
    return PaginatedClusterIncidentsOut(items=incidents, total=total)

@router.post("/predict", response_model=PredictOut)
async def predict_cluster(payload: PredictIn, db: AsyncSession = Depends(get_db)):
    from app.services.embedding import embedding_service
    
    # If category and subcategory are provided, compute dynamic weighted embedding using LLM
    if payload.category and payload.subcategory:
        from app.services.llm import get_incident_field_weights
        try:
            weights = await get_incident_field_weights(
                description=payload.description or "",
                short_description=payload.short_description or "",
                category_name=payload.category,
                subcategory_name=payload.subcategory
            )
            desc_emb = embedding_service.encode(payload.description or "") or [0.0]*384
            sub_emb = embedding_service.encode(payload.short_description or "") or [0.0]*384
            cat_emb = embedding_service.encode(payload.category) or [0.0]*384
            subcat_emb = embedding_service.encode(payload.subcategory) or [0.0]*384
            
            embedding = embedding_service.compute_weighted_embedding(
                desc_emb=desc_emb,
                sub_emb=sub_emb,
                cat_emb=cat_emb,
                subcat_emb=subcat_emb,
                weights=weights
            )
        except Exception as exc:
            # Fall back to combined text embedding if dynamic weight calculation fails
            text_to_embed = embedding_service.get_combined_text(payload.short_description or "", payload.description)
            embedding = embedding_service.encode(text_to_embed)
    else:
        text_to_embed = embedding_service.get_combined_text(payload.short_description or "", payload.description)
        embedding = embedding_service.encode(text_to_embed)
        
    if not embedding:
        raise HTTPException(status_code=400, detail="Could not generate embedding for provided text")
        
    # Compute similarity to existing centroids
    repo = ClusterRepository(db)
    clusters = await repo.get_all_clusters()
    if not clusters:
        return PredictOut(cluster_id=None, cluster_name=None, confidence=0.0, message="NEW_CLUSTER_CANDIDATE")
        
    import numpy as np
    best_cluster = None
    best_similarity = -1.0
    for cl in clusters:
        if not cl.centroid_embedding:
            continue
        # cosine similarity
        a = np.array(embedding)
        b = np.array(cl.centroid_embedding)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        if norm_a > 0 and norm_b > 0:
            sim = float(np.dot(a, b) / (norm_a * norm_b))
        else:
            sim = 0.0
        if sim > best_similarity:
            best_similarity = sim
            best_cluster = cl
            
    settings = get_settings()
    if best_similarity >= settings.CLUSTER_ASSIGNMENT_THRESHOLD and best_cluster:
        return PredictOut(cluster_id=best_cluster.cluster_id, cluster_name=best_cluster.cluster_name, confidence=best_similarity)
    else:
        return PredictOut(cluster_id=None, cluster_name=None, confidence=best_similarity, message="NEW_CLUSTER_CANDIDATE")

@router.post("/{cluster_id}/feedback", response_model=FeedbackOut)
async def submit_feedback(cluster_id: int, fb: FeedbackIn, db: AsyncSession = Depends(get_db)):
    repo = ClusterRepository(db)
    # Ensure cluster exists
    cluster = await repo.get_cluster_by_id(cluster_id)
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    await repo.upsert_feedback(cluster_id, fb.approved_name, fb.approved_assignment_group, fb.reviewed_by)
    feedback = await repo.get_feedback(cluster_id)
    if not feedback:
        raise HTTPException(status_code=500, detail="Failed to retrieve feedback after submission")
    return feedback

@router.get("/{cluster_id}/feedback", response_model=FeedbackOut)
async def get_feedback(cluster_id: int, db: AsyncSession = Depends(get_db)):
    repo = ClusterRepository(db)
    feedback = await repo.get_feedback(cluster_id)
    if not feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")
    return feedback
