"""
Redis caching service for frequently accessed data.
"""
import json
import logging
from typing import Optional, Any, Dict, List

logger = logging.getLogger(__name__)

# Cache service for managing Redis caching

class CacheService:
    
    
    def __init__(self):
        """Initialize cache service."""
        try:
            import redis
            from app.core.config import settings
            
            self.redis_client = redis.Redis(
                host=settings.redis_host,
                port=settings.redis_port,
                db=settings.redis_db,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )
            # Test connection
            self.redis_client.ping()
            self.enabled = True
            logger.info("Redis cache started ")
        except Exception as e:
            logger.warning(f"Redis not available,: {e}")
            self.enabled = False
            self.redis_client = None
    
    def _get_key(self, prefix: str, identifier: str) -> str:
       
        return f"finanalyzer:{prefix}:{identifier}"
    
    async def get(self, key: str, prefix: str = "general") -> Optional[Any]:
        
        if not self.enabled:
            return None
            
        try:
            cache_key = self._get_key(prefix, key)
            value = self.redis_client.get(cache_key)
            if value:
                return json.loads(value)
        except Exception as e:
            logger.error(f"Cache get error: {e}")
        return None
    
    async def set(self, key: str, value: Any, prefix: str = "general", ttl: int = 3600) -> bool:
        """Set cached value with TTL."""
        if not self.enabled:
            return False
            
        try:
            cache_key = self._get_key(prefix, key)
            serialized = json.dumps(value, default=str)
            self.redis_client.setex(cache_key, ttl, serialized)
            return True
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False
    
    async def delete(self, key: str, prefix: str = "general") -> bool:
       
        if not self.enabled:
            return False
            
        try:
            cache_key = self._get_key(prefix, key)
            self.redis_client.delete(cache_key)
            return True
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False
    
    async def get_documents_cache(self, user_id: int, search: str = "", offset: int = 0, limit: int = 100) -> Optional[List[Dict]]:
        """Get cached document list for user."""
        cache_key = f"docs:{user_id}:{search}:{offset}:{limit}"
        return await self.get(cache_key, "documents")
    
    async def set_documents_cache(self, user_id: int, documents: List[Dict], search: str = "", offset: int = 0, limit: int = 100, ttl: int = 300) -> bool:
        """Cache document list for user (5 minute TTL)."""
        cache_key = f"docs:{user_id}:{search}:{offset}:{limit}"
        return await self.set(cache_key, documents, "documents", ttl)
    
    async def get_analysis_cache(self, analysis_id: int) -> Optional[Dict]:
        
        return await self.get(str(analysis_id), "analysis")
    
    async def set_analysis_cache(self, analysis_id: int, analysis_data: Dict, ttl: int = 1800) -> bool:
       
        return await self.set(str(analysis_id), analysis_data, "analysis", ttl)
    
    async def invalidate_user_cache(self, user_id: int):
        
        if not self.enabled:
            return
            
        try:
            # delete document cache entries
            pattern = self._get_key("documents", f"docs:{user_id}:*")
            for key in self.redis_client.scan_iter(match=pattern):
                self.redis_client.delete(key)
        except Exception as e:
            logger.error(f"Cache invalidation error: {e}")
    
    async def get_stats(self) -> Dict[str, Any]:
        
        if not self.enabled:
            return {"status": "disabled"}
            
        try:
            info = self.redis_client.info()
            return {
                "status": "enabled",
                "connected": True,
                "memory_used": info.get("used_memory_human", "N/A"),
                "keys": info.get("db0", {}).get("keys", 0) if "db0" in info else 0,
                "hits": info.get("keyspace_hits", 0),
                "misses": info.get("keyspace_misses", 0)
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}



cache = CacheService()