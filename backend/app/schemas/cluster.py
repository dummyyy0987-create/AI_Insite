from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

class ClusterMemberOut(BaseModel):
    incident_id: int
    distance: Optional[float] = None
    is_representative: bool

    model_config = {
        "from_attributes": True
    }

class ClusterOut(BaseModel):
    cluster_id: int
    cluster_name: Optional[str] = None
    summary: Optional[str] = None
    root_cause: Optional[str] = None
    assignment_group: Optional[str] = None
    confidence: Optional[float] = None
    incident_count: int
    avg_similarity: Optional[float] = None
    cluster_density: Optional[float] = None
    variance: Optional[float] = None
    noise_ratio: Optional[float] = None
    last_reclustered_at: Optional[datetime] = None
    cluster_version: int
    trend_score: Optional[float] = None
    emerging_problem_flag: bool

    model_config = {
        "from_attributes": True
    }

class ClusterDetailOut(ClusterOut):
    members: List[ClusterMemberOut] = []

class PredictIn(BaseModel):
    description: str
    short_description: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None

class PredictOut(BaseModel):
    cluster_id: Optional[int] = None
    cluster_name: Optional[str] = None
    confidence: Optional[float] = None
    message: Optional[str] = None

class FeedbackIn(BaseModel):
    approved_name: str = Field(..., description="Human‑approved cluster name")
    approved_assignment_group: str = Field(..., description="Human‑approved assignment group")
    reviewed_by: str = Field(..., description="User identifier (e.g., email)")

class FeedbackOut(BaseModel):
    cluster_id: int
    approved_name: str
    approved_assignment_group: str
    reviewed_by: str
    approved_at: datetime

    model_config = {
        "from_attributes": True
    }

class ClusterIncidentOut(BaseModel):
    incident_id: int
    short_description: str
    description: str
    category_name: Optional[str] = None
    subcategory_name: Optional[str] = None
    assignment_group_name: Optional[str] = None
    similarity_score: Optional[float] = None
    created_at: datetime

    model_config = {
        "from_attributes": True
    }

class PaginatedClusterIncidentsOut(BaseModel):
    items: List[ClusterIncidentOut]
    total: int
