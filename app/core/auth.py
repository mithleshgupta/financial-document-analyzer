"""
Authentication and authorization services.
"""
import os
import jwt
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import HTTPException, status, Depends, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import logging

logger = logging.getLogger("auth")

#password hashing and JWT configurations

class SimplePasswordHasher:
    
    
    @staticmethod
    def hash_password(password: str) -> str:
        
        # generate a random salt
        salt = secrets.token_hex(16)
        
        pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
       
        return salt + pwd_hash.hex()
    
    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        #veriy the password here
        try:
            
            salt = hashed[:32]
            
            stored_hash = hashed[32:]
            
            pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
            
            return pwd_hash.hex() == stored_hash
        except Exception:
            return False



password_hasher = SimplePasswordHasher()

# JWT Bearer token handler
security = HTTPBearer()

# auth class, here we handle all the auth related operations like verify password , create token , verify token etc

class AuthService:
    
    
    def __init__(self, secret_key: str, algorithm: str = "HS256", expire_minutes: int = 30):
        
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.expire_minutes = expire_minutes
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        
        return password_hasher.verify_password(plain_password, hashed_password)
    
    def get_password_hash(self, password: str) -> str:
        
        try:
            return password_hasher.hash_password(password)
        except Exception as e:
            logger.error(f"Password hashing failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Password hashing failed"
            )
    
    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.expire_minutes)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("Token expired")
            return None
        except jwt.InvalidTokenError:
            logger.warning("Invalid token")
            return None

# user service class to handle user realted things 

class UserService:
    
    
    @staticmethod
    def get_user_by_email(db: Session, email: str):
        
        from app.models import User
        return db.query(User).filter(User.email == email).first()
    
    @staticmethod
    def get_user_by_username(db: Session, username: str):
        
        from app.models import User
        return db.query(User).filter(User.username == username).first()
    
    @staticmethod
    def get_user_by_id(db: Session, user_id: int):
        
        from app.models import User
        return db.query(User).filter(User.id == user_id).first()
    
    @staticmethod
    def create_user(db: Session, email: str, username: str, password: str, 
                   full_name: Optional[str] = None, role=None):
        
        from app.models import User, UserRole
        from app.core.config import settings
        
        auth_service = AuthService(settings.secret_key, expire_minutes=settings.access_token_expire_minutes)
        
        
        if len(password.encode('utf-8')) > 72:
            password = password[:72]
            
        hashed_password = auth_service.get_password_hash(password)
        
       
        if role is None:
            role = UserRole.VIEWER
        elif isinstance(role, str):
            
            role = UserRole(role.lower())
        
        db_user = User(
            email=email,
            username=username,
            hashed_password=hashed_password,
            full_name=full_name,
            role=role
        )
        
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user
    
    @staticmethod
    def authenticate_user(db: Session, email: str, password: str):
        
        from app.core.config import settings
        
        auth_service = AuthService(settings.secret_key, expire_minutes=settings.access_token_expire_minutes)
        user = UserService.get_user_by_email(db, email)
        if not user:
            return None
        if not auth_service.verify_password(password, user.hashed_password):
            return None
        return user