from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    
    PROJECT_NAME: str = "ITSM Taxonomy Predictor"
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/itsm_db"
    
    # AI Config
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    TOP_K_RESULTS: int = 20
    
    # Confidence Thresholds
    HIGH_CONFIDENCE: float = 0.95
    MEDIUM_CONFIDENCE: float = 0.80
    
    # HDBSCAN Config
    HDBSCAN_MIN_CLUSTER_SIZE: int = 3
    HDBSCAN_METRIC: str = "cosine"
    HDBSCAN_PREDICTION_DATA: bool = True
    # Clustering thresholds
    CLUSTER_ASSIGNMENT_THRESHOLD: float = 0.70
    CLUSTER_VERSION_BUMP_SIMILARITY: float = 0.85
    
    # Groq Config
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    
    # ServiceNow Instance Config
    SERVICENOW_INSTANCE_URL: str = ""
    SERVICENOW_USERNAME: str = ""
    SERVICENOW_PASSWORD: str = ""
    
@lru_cache()
def get_settings():
    return Settings()
