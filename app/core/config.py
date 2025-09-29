"""
Application configuration and environment variable management.
"""
import os
from typing import Optional, List
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# here we set various settings for the application

class Settings:
   
    
    def __init__(self):
        
        self.database_url = os.getenv("DATABASE_URL", "postgresql://finuser:finpass@localhost:5433/financial_analyzer")
        
       
        self.secret_key = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
        self.algorithm = "HS256"
        self.access_token_expire_minutes = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
        
        
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.llm_model = os.getenv("LLM_MODEL", "gpt-3.5-turbo")
        self.llm_temperature = float(os.getenv("LLM_TEMPERATURE", "0.1"))
        
        # file upload security as adked in assignment
        self.max_file_size_mb = int(os.getenv("MAX_FILE_SIZE_MB", "100"))
        self.allowed_file_types = [".pdf"]
        self.upload_dir = os.getenv("UPLOAD_DIR", "data")
        
        # Rate limit i have set to 100/ per minture
        self.rate_limit_requests = int(os.getenv("RATE_LIMIT_REQUESTS", "100"))
        self.rate_limit_window = int(os.getenv("RATE_LIMIT_WINDOW", "60"))
        
       
        self.bootstrap_enabled = os.getenv("BOOTSTRAP_ENABLED", "true").lower() == "true"
        
        
        self.enable_monitoring = os.getenv("ENABLE_MONITORING", "false").lower() == "true"
        self.log_level = os.getenv("LOG_LEVEL", "INFO")
        
        # Redis settings, you have to do it in your environment to make it run , i have set default values
        self.redis_host = os.getenv("REDIS_HOST", "localhost")
        self.redis_port = int(os.getenv("REDIS_PORT", "6379"))
        self.redis_db = int(os.getenv("REDIS_DB", "0"))
        self.redis_url = os.getenv("REDIS_URL", f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}")
        
        
        self.celery_broker_url = os.getenv("CELERY_BROKER_URL", f"redis://{self.redis_host}:{self.redis_port}/1")
        self.enable_background_jobs = os.getenv("ENABLE_BACKGROUND_JOBS", "true").lower() == "true"
        
        
        self._validate()
    
    def _validate(self):
        
        if self.secret_key == "your-secret-key-change-in-production":
            print("⚠️  WARNING: Using default secret key. Change SECRET_KEY in production!")
        
        if len(self.secret_key) < 32:
            print("⚠️  WARNING: SECRET_KEY should be at least 32 characters long for security")
        
        if not self.openai_api_key:
            print("⚠️  WARNING: OPENAI_API_KEY not set. AI features may not work.")
        
        if self.max_file_size_mb > 500:
            print("⚠️  WARNING: max_file_size_mb is very large (>500MB)")


# Global settings instance
settings = Settings()


def validate_environment():
    """Validate all required environment variables at startup."""
    required_vars = []
    warnings = []
    
    # Check critical settings
    if settings.secret_key == "your-secret-key-change-in-production":
        warnings.append("SECRET_KEY is using default value")
    
    if not settings.openai_api_key:
        warnings.append("OPENAI_API_KEY is not set")
    
    # Print warnings
    for warning in warnings:
        print(f"⚠️  WARNING: {warning}")
    
    # Print configuration summary
    print("🔧 Configuration loaded:")
    print(f"   Database: {settings.database_url[:50]}...")
    print(f"   Max file size: {settings.max_file_size_mb}MB")
    print(f"   Rate limit: {settings.rate_limit_requests} req/{settings.rate_limit_window}s")
    print(f"   Bootstrap enabled: {settings.bootstrap_enabled}")
    
    return len(required_vars) == 0