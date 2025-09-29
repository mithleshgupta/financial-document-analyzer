"""
FastAPI dependencies for authentication and authorization.
"""
from typing import Optional
from fastapi import HTTPException, status, Depends, Header
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from .auth import AuthService, UserService, security
from .config import settings
from ..db.session import get_database

# get the user from the token 

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_database)
):
    
    from app.models import User
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        token = credentials.credentials
        auth_service = AuthService(settings.secret_key, expire_minutes=settings.access_token_expire_minutes)
        payload = auth_service.verify_token(token)
        
        if payload is None:
            raise credentials_exception
        
        user_id: int = payload.get("sub")
        if user_id is None:
            raise credentials_exception
            
    except Exception:
        raise credentials_exception
    
    user = UserService.get_user_by_id(db, user_id=int(user_id))
    if user is None:
        raise credentials_exception
    
    return user


def get_current_active_user(current_user = Depends(get_current_user)):
    
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


def get_optional_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_database)
):
   
    if not authorization:
        return None
    
    try:
        
        if not authorization.startswith("Bearer "):
            return None
        
        token = authorization.split(" ")[1]
        auth_service = AuthService(settings.secret_key, expire_minutes=settings.access_token_expire_minutes)
        payload = auth_service.verify_token(token)
        
        if payload is None:
            return None
        
        user_id: int = payload.get("sub")
        if user_id is None:
            return None
            
        user = UserService.get_user_by_id(db, user_id=int(user_id))
        return user
        
    except Exception:
        return None

# it checks if admin roles are required or not

def require_admin(current_user = Depends(get_current_active_user)):
    
    from app.models import UserRole
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user