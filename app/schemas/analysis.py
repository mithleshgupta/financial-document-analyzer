from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from .document import DocumentResponse


class AnalysisBase(BaseModel):
    
    query: str

#analysis create schema
class AnalysisCreate(AnalysisBase):
    
    document_id: int


class AnalysisResponse(AnalysisBase):
    
    id: int
    analysis_result: str
    status: str
    analysis_type: str
    created_at: datetime
    processing_time_seconds: Optional[int]
    document_id: int
    user_id: int
    document: Optional[DocumentResponse] = None
    
    model_config = {"from_attributes": True}