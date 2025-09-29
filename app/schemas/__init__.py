"""Schemas package initialization."""
from .user import UserBase, UserCreate, UserLogin, UserResponse, Token, TokenData
from .document import DocumentBase, DocumentCreate, DocumentResponse
from .analysis import AnalysisBase, AnalysisCreate, AnalysisResponse
from .common import APIResponse, PaginatedResponse

__all__ = [
    # User schemas
    "UserBase",
    "UserCreate", 
    "UserLogin",
    "UserResponse",
    "Token",
    "TokenData",
    
    # Document schemas
    "DocumentBase",
    "DocumentCreate",
    "DocumentResponse",
    
    # Analysis schemas
    "AnalysisBase",
    "AnalysisCreate", 
    "AnalysisResponse",
    
    # Common schemas
    "APIResponse",
    "PaginatedResponse"
]
