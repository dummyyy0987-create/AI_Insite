from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services.embedding import embedding_service
from app.services.prediction import PredictionService
from app.repositories.incident_repository import IncidentRepository
from app.core.logging import logger
import time

router = APIRouter()

@router.post("/predict-taxonomy", response_model=PredictionResponse)
async def predict_taxonomy(
    request: PredictionRequest, 
    db: AsyncSession = Depends(get_db)
):
    start_time = time.time()
    logger.info("prediction_request_received", short_desc=request.short_description)
    
    try:
        # 1. Generate combined text
        text_to_embed = embedding_service.get_combined_text(
            request.short_description, 
            request.description, 
            request.resolution_notes
        )
        
        # 2. Generate Embedding
        embedding = embedding_service.encode(text_to_embed)
        if not embedding:
            raise HTTPException(status_code=400, detail="Could not generate embedding for provided text")
        
        # 3. Predict
        repo = IncidentRepository(db)
        predictor = PredictionService(repo)
        
        result = await predictor.predict_taxonomy(embedding, text_to_embed)
        
        if "error" in result:
            duration = time.time() - start_time
            logger.info("prediction_guarded", duration=f"{duration:.4f}s", error=result["error"])
            return result
        
        duration = time.time() - start_time
        logger.info("prediction_completed", duration=f"{duration:.4f}s")
        
        return result
        
    except Exception as e:
        logger.error("prediction_failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

@router.get("/health")
async def health_check():
    return {"status": "ok", "timestamp": time.time()}
