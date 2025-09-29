"""Services package initialization."""
from .analysis import AnalysisService
from .cache import CacheService, cache

# Import background jobs conditionally
try:
    from .background_jobs import celery_app, analyze_document_async
    BACKGROUND_JOBS_AVAILABLE = True
except ImportError:
    BACKGROUND_JOBS_AVAILABLE = False
    celery_app = None
    analyze_document_async = None

__all__ = [
    "AnalysisService",
    "CacheService", 
    "cache",
    "celery_app",
    "analyze_document_async",
    "BACKGROUND_JOBS_AVAILABLE"
]
