from pydantic import BaseModel
from datetime import datetime

# base document schema

class DocumentBase(BaseModel):
    
    filename: str
    original_filename: str


class DocumentCreate(DocumentBase):
    
    file_path: str
    file_size: int
    mime_type: str


class DocumentResponse(DocumentBase):
    
    id: int
    file_size: int
    mime_type: str
    upload_timestamp: datetime
    user_id: int
    
    model_config = {"from_attributes": True}