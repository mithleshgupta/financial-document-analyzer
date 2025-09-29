from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from datetime import datetime
from .base import Base

#analysis model

class Analysis(Base):
    
    __tablename__ = "analyses"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    analysis_type = Column(String(50), nullable=False, default="financial_analysis")
    query = Column(Text, nullable=True)
    status = Column(String(20), nullable=False, default="pending")  
    analysis_result = Column(Text)
    error_message = Column(Text)
    processing_time_seconds = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime)
    
    
    document = relationship("Document", back_populates="analyses")
    user = relationship("User", back_populates="analyses")
    
    
    __table_args__ = (
        Index("idx_user_created", "user_id", "created_at"),
        Index("idx_document_status", "document_id", "status"),
    )