#!/usr/bin/env python3
"""
Quick database check script to see analysis results
"""
import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings
from sqlalchemy import create_engine, text

def check_analysis_results():
    """Check analysis results in database."""
    try:
        engine = create_engine(settings.database_url)
        
        with engine.connect() as conn:
            # Get the latest analysis
            result = conn.execute(text("""
                SELECT 
                    a.id,
                    a.status,
                    a.query,
                    LENGTH(a.analysis_result) as result_length,
                    SUBSTR(a.analysis_result, 1, 200) as result_preview,
                    a.created_at,
                    d.original_filename
                FROM analyses a 
                LEFT JOIN documents d ON a.document_id = d.id 
                ORDER BY a.id DESC 
                LIMIT 3
            """))
            
            analyses = result.fetchall()
            
            if not analyses:
                print("❌ No analyses found in database")
                return
            
            print("📊 Recent Analysis Results:")
            print("=" * 80)
            
            for analysis in analyses:
                print(f"ID: {analysis[0]}")
                print(f"Status: {analysis[1]}")
                print(f"Query: {analysis[2]}")
                print(f"Result Length: {analysis[3]} characters")
                print(f"Document: {analysis[6] or 'N/A'}")
                print(f"Created: {analysis[5]}")
                print(f"Result Preview: {analysis[4] if analysis[4] else 'EMPTY'}")
                print("-" * 80)
    
    except Exception as e:
        print(f"❌ Database check failed: {e}")

if __name__ == "__main__":
    check_analysis_results()