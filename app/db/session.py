"""
Database engine and session management.
"""
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from ..core.config import settings


# Create the SQLAlchemy with connection 
engine = create_engine(
    settings.database_url,
    pool_size=20,           # Number of persistent connections to maintain
    max_overflow=30,        # Additional connections that can be created on demand
    pool_pre_ping=True,     # Verify connections before use
    pool_recycle=3600,      # Recycle connections every hour
    echo=False,             # Set to True for SQL debugging
    connect_args={
        "connect_timeout": 30,
        "application_name": "financial_analyzer"
    }
)

# create the database session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_database():
    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()



def get_db():
    """Legacy database dependency."""
    return get_database()


#testing

def check_database_connection():
    """Check database connection."""
    try:
        db = SessionLocal()
       
        db.execute(text("SELECT 1"))
        db.close()
        return True
    except Exception as e:
        print(f"Database connection failed: {e}")
        return False


def create_tables():
    """Initialize database tables."""
    from app.models import Base
    Base.metadata.create_all(bind=engine)