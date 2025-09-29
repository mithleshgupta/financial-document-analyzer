"""
Authentication API routes.
"""
from datetime import timedelta
from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session
from app.core import AuthService, UserService, settings, get_optional_user, sanitize_input
from app.core.security import log_security_event
from app.db import get_database
from app.models import User, UserRole
from app.schemas import UserCreate, UserLogin, UserResponse, Token

router = APIRouter(tags=["authentication"])

# this is registration of the user, the first admin can be created without authentication
# then the admin which was created for the first time will create the other users of admin , keeping in the mind that the first admin is the super admin

@router.post("/register", response_model=UserResponse)
async def register(
    user_data: UserCreate,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_optional_user)
):
    
    # Check if registration is allowed and determine user role
    total_users = db.query(User).count()
    admin_users = db.query(User).filter(User.role == UserRole.ADMIN).count()
    
    # Allow registration without authentication only for first admin setup
    if total_users > 0 and admin_users > 0 and not settings.bootstrap_enabled:
        if not current_user or current_user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bootstrap is disabled. Only authenticated admins can create users."
            )
    
    
    username = sanitize_input(user_data.username, max_length=50)
    email = sanitize_input(user_data.email, max_length=100)
    full_name = sanitize_input(user_data.full_name, max_length=200) if user_data.full_name else None
    
    
    if UserService.get_user_by_email(db, email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    if UserService.get_user_by_username(db, username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already have in the database"
        )

    if total_users == 0:
        # First user in the system becomes admin
        role = UserRole.ADMIN
    elif admin_users == 0 and settings.bootstrap_enabled:
        # No admin exists yet and bootstrap is enabled - allow first admin creation
        role = UserRole.ADMIN
    else:
        # System has users and/or admins - require authentication for any registration
        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required. First admin setup is complete."
            )
        
        requested_role = user_data.role.lower() if user_data.role else "viewer"
        
        if requested_role not in ["admin", "viewer", "analyst"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid role. Must be one of: admin, viewer, analyst"
            )
        
        if requested_role == "admin":
            if current_user.role != UserRole.ADMIN:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only admins can create admin users"
                )
        
        role = UserRole(requested_role)
    
    try:
        user = UserService.create_user(
            db=db,
            email=email,
            username=username,
            password=user_data.password,
            full_name=full_name,
            role=role
        )
        
        # Log successful registration
        log_security_event(
            "user_registered", 
            {"user_id": user.id, "username": username, "role": role.value}
        )
        
        return user
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}"
        )

# if successful in login the JWT token will be returned

@router.post("/login", response_model=Token)
async def login(
    user_credentials: UserLogin,
    db: Session = Depends(get_database)
):
    
    # Sanitize inputs coming from the user
    email = sanitize_input(user_credentials.email, max_length=100)
    
    # Authenticate user
    user = UserService.authenticate_user(db, email, user_credentials.password)
    if not user:
        
        log_security_event(
            "login_failed", 
            {"email": email, "reason": "invalid_credentials"}
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    
    if not user.is_active:
        log_security_event(
            "login_failed", 
            {"user_id": user.id, "reason": "inactive_account"}
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive"
        )
    
    
    auth_service = AuthService(settings.secret_key, expire_minutes=settings.access_token_expire_minutes)
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = auth_service.create_access_token(
        data={"sub": str(user.id)}, 
        expires_delta=access_token_expires
    )
    
    # Log successful login
    log_security_event(
        "login_success", 
        {"user_id": user.id, "username": user.username}
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": settings.access_token_expire_minutes * 60,  
        "user": user
    }


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_optional_user)
):
    """Get current user information."""
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    return current_user