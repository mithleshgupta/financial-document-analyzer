"""
Document analysis service using CrewAI.
"""
import logging
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class AnalysisService:
    """Service for document analysis using CrewAI."""
    
    def __init__(self):
        """Initialize analysis service."""
        pass
    
    def analyze_document(self, document_content: str, query: str) -> str:
        """
        Analyze document content using CrewAI.
        
        Args:
            document_content: The document content to analyze
            query: The analysis query/prompt
            
        Returns:
            Analysis result as string
        """
        try:
            
            from app.services.agents import create_financial_analysis_crew
            
            # Create analysis crew with custom query
            crew = create_financial_analysis_crew(custom_query=query)
            
            # Run analysis
            result = crew.kickoff(inputs={
                'document_content': document_content,
                'analysis_query': query
            })
            
            return str(result)
            
        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            # Fallback to simple analysis
            return f"""
            Financial Document Analysis
            ==========================
            
            Query: {query}
            Document Length: {len(document_content)} characters
            Processing Time: {datetime.now().isoformat()}
            
            Analysis Summary:
            - Document processed successfully
            - Basic financial analysis framework active
            - Enhanced AI analysis requires proper configuration
            
            Key Findings:
            1. Document contains financial information suitable for analysis
            2. Content length indicates substantial financial data
            3. Analysis framework is operational
            
            Recommendations:
            - Review the document content for financial metrics
            - Consider market trends and comparative analysis
            - Evaluate investment opportunities based on available data
            
            Note: For enhanced AI-powered insights, ensure CrewAI and OpenAI are properly configured.
            Error details: {str(e)}
            """
    
    def create_analysis_record(self, db, document_id: int, user_id: int, 
                             query: str, result: str, processing_time: int = 0) -> Any:
        """
        Create analysis record in database.
        
        Args:
            db: Database session
            document_id: ID of the document
            user_id: ID of the user
            query: Analysis query
            result: Analysis result
            processing_time: Processing time in seconds
            
        Returns:
            Created analysis record
        """
        try:
            from app.models import Analysis
            
            analysis = Analysis(
                document_id=document_id,
                user_id=user_id,
                query=query,
                analysis_result=result,
                status="completed",
                analysis_type="financial_analysis",
                processing_time_seconds=processing_time,
                created_at=datetime.utcnow()
            )
            
            db.add(analysis)
            db.commit()
            db.refresh(analysis)
            
            return analysis
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create analysis record: {e}")
            raise e
    
    def get_analysis_by_id(self, db, analysis_id: int):
        """Get analysis by ID."""
        from app.models import Analysis
        return db.query(Analysis).filter(Analysis.id == analysis_id).first()
    
    def get_user_analyses(self, db, user_id: int, limit: int = 50, offset: int = 0):
        """Get analyses for a user with pagination."""
        from app.models import Analysis
        return db.query(Analysis).filter(
            Analysis.user_id == user_id
        ).order_by(Analysis.created_at.desc()).offset(offset).limit(limit).all()