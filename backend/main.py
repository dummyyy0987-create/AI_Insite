from fastapi import FastAPI
# Trigger reload to pick up new .env settings
from fastapi.middleware.cors import CORSMiddleware
from app.api.prediction import router as prediction_router
from app.api.cluster import router as cluster_router
from app.api.servicenow import router as servicenow_router
from app.core.logging import setup_logging
from app.core.config import get_settings

settings = get_settings()

def create_app() -> FastAPI:
    setup_logging()
    
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version="1.0.0",
        description="Enterprise AI-powered Hierarchical Incident Taxonomy Predictor"
    )

    # CORS settings
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"], # In production, restrict this
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include routers
    app.include_router(prediction_router, prefix="/api/v1", tags=["Prediction"])
    app.include_router(cluster_router, prefix="/api/v1")
    app.include_router(servicenow_router, prefix="/api/v1")

    @app.on_event("startup")
    async def startup_event():
        from app.db.session import engine, Base
        import app.models.models
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    @app.get("/")
    async def root():
        return {"message": "Welcome to the ITSM Taxonomy Predictor API"}

    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
