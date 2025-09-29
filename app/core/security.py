"""
Security utilities for rate limiting, file validation, and input sanitization.
"""
import time
import json
import re
from typing import Dict, Optional
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from collections import defaultdict, deque
import logging

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    
    
    def __init__(self, app, calls: int = 100, period: int = 60):
        
        super().__init__(app)
        self.calls = calls
        self.period = period
        self.clients = defaultdict(lambda: deque())
    
    def is_rate_limited(self, client_ip: str) -> bool:
        
        now = time.time()
        client_calls = self.clients[client_ip]
        
        # Remove old calls outside the time window
        while client_calls and client_calls[0] <= now - self.period:
            client_calls.popleft()
        
        # Check if client has exceeded the limit
        if len(client_calls) >= self.calls:
            return True
        
        
        client_calls.append(now)
        return False
    
    async def dispatch(self, request: Request, call_next):
       
        
        if request.url.path in ["/health", "/", "/docs", "/redoc"]:
            return await call_next(request)
        
        client_ip = request.client.host
        
        if self.is_rate_limited(client_ip):
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "Rate limit exceeded",
                    "detail": f"Maximum {self.calls} requests per {self.period} seconds allowed",
                    "retry_after": self.period
                }
            )
        
        return await call_next(request)


class FileValidationMixin:
    
    
    @staticmethod
    def is_valid_file_type(filename: str, allowed_types: list = [".pdf"]) -> bool:
        
        return any(filename.lower().endswith(ext) for ext in allowed_types)
    
    @staticmethod
    def is_safe_file_size(file_content: bytes, max_size_mb: int = 100) -> bool:
       
        max_size_bytes = max_size_mb * 1024 * 1024
        return len(file_content) <= max_size_bytes
    
    @staticmethod
    def validate_file_type(filename: str, allowed_types: list = [".pdf"]) -> None:
       
        if not FileValidationMixin.is_valid_file_type(filename, allowed_types):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type not allowed. Allowed types: {', '.join(allowed_types)}"
            )
    
    @staticmethod
    def validate_file_size(file_size: int, max_size_mb: int = 100) -> None:
        
        max_size_bytes = max_size_mb * 1024 * 1024
        if file_size > max_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File too large. Maximum size allowed: {max_size_mb}MB"
            )
    
    @staticmethod
    def validate_file_content(file_content: bytes) -> None:
        
        
        if not file_content.startswith(b'%PDF-'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid PDF file format"
            )
        
        
        if len(file_content) < 100:  
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File appears to be empty or corrupted"
            )


# here i have santized and also checked for length

def sanitize_input(input_string: str, max_length: int = 10000) -> str:
    
    if not isinstance(input_string, str):
        return ""
    
    
    if len(input_string) > max_length:
        input_string = input_string[:max_length]
    
    
    input_string = re.sub(r'<[^>]*>', '', input_string)
    
    # Remove null bytes and control characters
    input_string = ''.join(char for char in input_string if ord(char) >= 32 or char in '\n\r\t')
    
    return input_string.strip()


def log_security_event(event_type: str, details: dict, request: Optional[Request] = None):
    """Log security-related events for monitoring."""
    log_entry = {
        "timestamp": time.time(),
        "event_type": event_type,
        "details": details
    }
    
    if request:
        log_entry.update({
            "client_ip": request.client.host,
            "user_agent": request.headers.get("user-agent", ""),
            "path": str(request.url.path),
            "method": request.method
        })
    
    logger.warning(f"SECURITY_EVENT: {json.dumps(log_entry)}")