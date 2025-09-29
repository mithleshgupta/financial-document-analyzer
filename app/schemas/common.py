from pydantic import BaseModel
from typing import Optional, List

# response schema  for API
class APIResponse(BaseModel):
    
    success: bool
    message: str
    data: Optional[dict] = None


class PaginatedResponse(BaseModel):
    
    items: List[dict]
    total: int
    page: int
    per_page: int
    pages: int