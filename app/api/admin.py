
from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session
from app.core import require_admin
from app.db import get_database
from app.models import User, AuditLog
from app.services import cache

router = APIRouter(tags=["admin"])

# HERE I HAVE APIS FOR ADMIN TO GET ALL USERS , AUDIT LOGS , CACHE STATUS AND CLEAR CACHE, ALL FOR THE ADMIN


@router.get("/users", dependencies=[Depends(require_admin)])
def list_all_users(db: Session = Depends(get_database)):
    users = db.query(User).all()
    return users


@router.get("/audit-logs", dependencies=[Depends(require_admin)])
def list_audit_logs(db: Session = Depends(get_database)):
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(100).all()
    return logs


@router.get("/cache-status", dependencies=[Depends(require_admin)])
async def get_cache_status():
    if not cache.enabled:
        return {"status": "unavailable", "message": "Redis cache not installed"}
    
    return await cache.get_stats()


@router.post("/clear-cache", dependencies=[Depends(require_admin)])
async def clear_cache():
    if not cache.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cache not available"
        )
    
    try:
       
        cache.redis_client.flushdb()
        return {"message": "Cache cleared successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing of cache: {str(e)}")