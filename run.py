"""
Main entry point for the Financial Document Analyzer application.
This file imports and runs the FastAPI app from the app package.
"""
import sys
import os



sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import app

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)