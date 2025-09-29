"""
Background job processing with Celery for heavy tasks.
"""
from celery import Celery
from typing import Dict, Any, Optional
import logging
import os
import traceback
from datetime import datetime

logger = logging.getLogger(__name__)

# Celery with Redis as broker/backend
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/1")

celery_app = Celery(
    "financial_analyzer",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=['app.services.background_jobs']
)


celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  
    task_soft_time_limit=25 * 60,  
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# background task for document analysis

@celery_app.task(bind=True, name='analyze_document_async')
def analyze_document_async(self, document_id: int, user_id: int, query: str = None):
    
    try:
        
        from app.services.analysis import AnalysisService
        from app.db.session import SessionLocal
        from app.models import Document, Analysis, User
        
        #  database session
        db = SessionLocal()
        
        try:
            # Update task 
            self.update_state(
                state='PROCESSING',
                meta={'status': 'Starting analysis', 'progress': 0}
            )
            
            
            document = db.query(Document).filter(Document.id == document_id).first()
            user = db.query(User).filter(User.id == user_id).first()
            
            if not document or not user:
                raise ValueError("Document or user not found")
            
            
            self.update_state(
                state='PROCESSING',
                meta={'status': 'Reading document', 'progress': 20}
            )
            
            
            with open(document.file_path, 'rb') as file:
                file_content = file.read()
            
            
            self.update_state(
                state='PROCESSING',
                meta={'status': 'Creating analysis crew', 'progress': 40}
            )
            
            
            analysis_service = AnalysisService()
            
            
            self.update_state(
                state='PROCESSING',
                meta={'status': 'Running AI analysis', 'progress': 60}
            )
            
            # Run analysis
            analysis_query = query or f"Analyze this financial document: {document.original_filename}"
            result = analysis_service.analyze_document(str(file_content), analysis_query)
            
            # Update progress
            self.update_state(
                state='PROCESSING',
                meta={'status': 'Saving results', 'progress': 80}
            )
            
            # Save analysis to database
            analysis = Analysis(
                document_id=document_id,
                user_id=user_id,
                query=analysis_query,
                analysis_result=str(result),
                status="completed",
                created_at=datetime.utcnow(),
                processing_time_seconds=0  
            )
            
            db.add(analysis)
            db.commit()
            db.refresh(analysis)
            
            
            self.update_state(
                state='SUCCESS',
                meta={
                    'status': 'Analysis complete',
                    'progress': 100,
                    'analysis_id': analysis.id,
                    'result': str(result)[:1000] 
                }
            )
            
            return {
                'status': 'completed',
                'analysis_id': analysis.id,
                'document_id': document_id,
                'user_id': user_id
            }
            
        finally:
            db.close()
            
    except Exception as exc:
        logger.error(f"Analysis task failed: {exc}")
        logger.error(traceback.format_exc())
        
        self.update_state(
            state='FAILURE',
            meta={
                'status': 'Analysis failed',
                'error': str(exc),
                'progress': 0
            }
        )
        raise exc


@celery_app.task(name='cleanup_old_files')
def cleanup_old_files():
    """Background task to cleanup old uploaded files."""
    try:
        import os
        import time
        from app.core.config import settings
        
        upload_dir = settings.upload_dir
        max_age_days = 30  # Delete files older than 30 days
        max_age_seconds = max_age_days * 24 * 60 * 60
        
        cleaned_count = 0
        current_time = time.time()
        
        for filename in os.listdir(upload_dir):
            file_path = os.path.join(upload_dir, filename)
            if os.path.isfile(file_path):
                file_age = current_time - os.path.getctime(file_path)
                if file_age > max_age_seconds:
                    try:
                        os.remove(file_path)
                        cleaned_count += 1
                        logger.info(f"Deleted old file: {filename}")
                    except Exception as e:
                        logger.error(f"Failed to delete {filename}: {e}")
        
        logger.info(f"Cleanup completed. Removed {cleaned_count} old files.")
        return {'cleaned_files': cleaned_count}
        
    except Exception as exc:
        logger.error(f"Cleanup task failed: {exc}")
        raise exc


@celery_app.task(name='generate_user_report')
def generate_user_report(user_id: int, report_type: str = 'monthly'):
    """Background task to generate user reports."""
    try:
        from app.models import User, Document, Analysis
        from app.db.session import SessionLocal
        from datetime import datetime, timedelta
        
        db = SessionLocal()
        
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError("User not found")
            
            
            if report_type == 'monthly':
                start_date = datetime.utcnow() - timedelta(days=30)
            else:
                start_date = datetime.utcnow() - timedelta(days=7)
            
            
            documents_count = db.query(Document).filter(
                Document.user_id == user_id,
                Document.upload_timestamp >= start_date
            ).count()
            
            analyses_count = db.query(Analysis).filter(
                Analysis.user_id == user_id,
                Analysis.created_at >= start_date
            ).count()
            
            report = {
                'user_id': user_id,
                'username': user.username,
                'report_type': report_type,
                'period_start': start_date.isoformat(),
                'period_end': datetime.utcnow().isoformat(),
                'documents_uploaded': documents_count,
                'analyses_completed': analyses_count,
                'generated_at': datetime.utcnow().isoformat()
            }
            
            logger.info(f"Generated {report_type} report for user {user_id}")
            return report
            
        finally:
            db.close()
            
    except Exception as exc:
        logger.error(f"Report generation failed: {exc}")
        raise exc



celery_app.conf.beat_schedule = {
    'cleanup-files-daily': {
        'task': 'cleanup_old_files',
        'schedule': 24 * 60 * 60,  # Run daily
    },
}