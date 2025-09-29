
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles


from app.core import settings, validate_environment, RateLimitMiddleware
from app.db import check_database_connection, create_tables
from app.api import auth_router, documents_router, analysis_router, admin_router

# Import monitoring router
try:
    from monitoring import router as monitoring_router
    MONITORING_AVAILABLE = True
except ImportError:
    MONITORING_AVAILABLE = False
    monitoring_router = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
   
    print("Validating environment configuration...")
    if not validate_environment():
        print("ERROR: Environment validation failed!")
        raise RuntimeError("Environment validation failed")
    
    # Check database connection
    print("Checking database connection...")
    if not check_database_connection():
        print("ERROR: Could not connect to database!")
        raise RuntimeError("Database connection failed")
    
    
    print("Creating database tables...")
    create_tables()
    print("Database tables created successfully!")
    
    # Startup complete
    print("Application startup complete!")
    yield
    
    # Cleanup on off
    print("server shutdown...")



app = FastAPI(
    title="Financial Document Analyzer",
    description="AI-powered financial document analysis system with enterprise security",
    version="1.0.0",
    lifespan=lifespan,
    redirect_slashes=True  # Enable automatic slash redirects
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# rate limiting middleware
app.add_middleware(
    RateLimitMiddleware,
    calls=settings.rate_limit_requests,
    period=settings.rate_limit_window
)

#  routers
app.include_router(auth_router, prefix="/auth", tags=["authentication"])
app.include_router(documents_router, prefix="/documents", tags=["documents"])
app.include_router(analysis_router, prefix="/analysis", tags=["analysis"])  
app.include_router(analysis_router, prefix="/analyses", tags=["analysis"])  
app.include_router(analysis_router, prefix="/analyze", tags=["analysis"])    
app.include_router(admin_router, prefix="/admin", tags=["admin"])

# include monitoring router if available
if MONITORING_AVAILABLE:
    app.include_router(monitoring_router)

# Serve static files for frontend
try:
    app.mount("/static", StaticFiles(directory="frontend/build/static"), name="static")
except Exception:
    print("Warning: Frontend build directory not found.")
    pass


@app.get("/")
async def root():
    
    return {
        "message": "Financial Document Analyzer API",
        "version": "1.0.0",
        "status": "active",
        "docs": "/docs",
        "features": {
            "authentication": True,
            "document_upload": True,
            "ai_analysis": True,
            "caching": True,
            "background_jobs": settings.enable_background_jobs,
            "monitoring": MONITORING_AVAILABLE
        }
    }


@app.get("/health")
async def health_check():
    
    return {
        "status": "healthy",
        "database": check_database_connection(),
        "timestamp": "2025-09-29T00:00:00Z"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8001, reload=True)