from pydantic import BaseModel, Field
from typing import Optional

class PredictionRequest(BaseModel):
    short_description: str
    description: str
    resolution_notes: Optional[str] = ""

class TaxonomyItem(BaseModel):
    id: int
    name: str
    confidence: Optional[float] = None

class AssignmentGroupItem(BaseModel):
    id: int
    name: str

class PredictionResponse(BaseModel):
    service: Optional[TaxonomyItem] = None
    service_offering: Optional[TaxonomyItem] = None
    assignment_group: Optional[AssignmentGroupItem] = None
    category: Optional[TaxonomyItem] = None
    subcategory: Optional[TaxonomyItem] = None
    error: Optional[str] = None
    message: Optional[str] = None
