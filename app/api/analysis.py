"""
Analysis API routes.
"""
import os
import uuid
import hashlib
import logging
from typing import Optional
from fastapi import APIRouter, File, UploadFile, Form, HTTPException, status, Depends
from sqlalchemy.orm import Session
from app.core import get_current_active_user, settings, FileValidationMixin
from app.db import get_database
from app.models import Document, User
from app.schemas import AnalysisResponse
from app.services import cache, AnalysisService, BACKGROUND_JOBS_AVAILABLE
from datetime import datetime

logger = logging.getLogger(__name__)

router = APIRouter(tags=["analysis"])

# this api is to get the anaysis history of the user who is logged in 

@router.get("/", response_model=list[AnalysisResponse])
async def get_user_analyses(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database),
    limit: int = 50,
    offset: int = 0
):
    
    analysis_service = AnalysisService()
    analyses = analysis_service.get_user_analyses(db, current_user.id, limit, offset)
    return analyses

# this is to  anaylize the document and return the result

@router.post("/", response_model=dict)
async def analyze_document(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    
    # Validate file type and size
    if not FileValidationMixin.is_valid_file_type(file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Only PDF files are allowed."
        )
    
    # Read and validate file content
    content = await file.read()
    if not FileValidationMixin.is_safe_file_size(content):
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size is {settings.max_file_size_mb}MB"
        )
    
    try:
        # Generate unique file ID and path
        file_id = str(uuid.uuid4())
        file_path = os.path.join(settings.upload_dir, f"financial_document_{file_id}.pdf")
        
        # Ensure data directory exists
        os.makedirs(settings.upload_dir, exist_ok=True)
        
        # Save uploaded file
        with open(file_path, "wb") as f:
            f.write(content)
        
        # Calculate file checksum
        checksum = hashlib.md5(content).hexdigest()
        
        # Save document metadata to database
        document = Document(
            filename=f"financial_document_{file_id}.pdf",
            original_filename=file.filename,
            file_path=file_path,
            file_size=len(content),
            mime_type=file.content_type or "application/pdf",
            checksum=checksum,
            user_id=current_user.id
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # Invalidate user cache after document upload
        if cache.enabled:
            await cache.invalidate_user_cache(current_user.id)
        
        # Process analysis synchronously
        analysis_service = AnalysisService()
        
        analysis_query = query.strip() or f"Analyze this financial document: {file.filename}"
        
        # Extract text from PDF
        try:
            # Try to import PyPDF2, fallback if not available
            try:
                import PyPDF2
                import io
                
                pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
                text_content = ""
                for page in pdf_reader.pages:
                    text_content += page.extract_text() + "\\n"
                
                if not text_content.strip():
                    text_content = f"PDF file: {file.filename} - Unable to extract text content automatically."
                    
            except ImportError:
                text_content = f"PDF file: {file.filename} - PDF text extraction not available (PyPDF2 not installed)."
                
        except Exception as pdf_error:
            logger.warning(f"PDF text extraction failed: {pdf_error}")
            text_content = f"PDF file: {file.filename} - Text extraction failed: {str(pdf_error)}"
        
        # Run analysis
        result = analysis_service.analyze_document(text_content, analysis_query)
        
        # Save analysis to database
        analysis = analysis_service.create_analysis_record(
            db=db,
            document_id=document.id,
            user_id=current_user.id,
            query=analysis_query,
            result=result
        )
        
        return {
            "status": "completed",
            "message": "Document analysis completed successfully",
            "document_id": document.id,
            "analysis_id": analysis.id,
            "result": result,  # Return full result instead of truncated
            "query": analysis_query
        }
            
    except Exception as e:
        # Clean up uploaded file on error
        if 'file_path' in locals() and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass
        
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")

# Get specific analysis by ID

@router.get("/{analysis_id}")
async def get_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
) -> AnalysisResponse:
    
    analysis_service = AnalysisService()
    analysis = analysis_service.get_analysis_by_id(db, analysis_id)
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    
    if analysis.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied")
    
    return AnalysisResponse.model_validate(analysis)

# we can export the analysis in json or txt format

@router.get("/{analysis_id}/export")
async def export_single_analysis(
    analysis_id: int,
    format: str = "json",
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    """Export a single analysis result in specified format."""
    analysis_service = AnalysisService()
    analysis = analysis_service.get_analysis_by_id(db, analysis_id)
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    
    if analysis.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied")
    
    if format.lower() == "json":
        from fastapi.responses import JSONResponse
        return JSONResponse({
            "id": analysis.id,
            "query": analysis.query,
            "analysis_result": analysis.analysis_result,
            "status": analysis.status,
            "created_at": analysis.created_at.isoformat(),
            "processing_time_seconds": analysis.processing_time_seconds,
            "document_id": analysis.document_id,
            "document_name": analysis.document.original_filename if analysis.document else None
        })
    elif format.lower() == "txt":
        from fastapi.responses import PlainTextResponse
        content = f"""Analysis Results
================

ID: {analysis.id}
Query: {analysis.query}
Status: {analysis.status}
Created: {analysis.created_at}
Processing Time: {analysis.processing_time_seconds}s
Document: {analysis.document.original_filename if analysis.document else 'N/A'}

Analysis:
{analysis.analysis_result}
"""
        return PlainTextResponse(
            content,
            headers={"Content-Disposition": f"attachment; filename=analysis_{analysis.id}.txt"}
        )
    else:
        raise HTTPException(status_code=400, detail="Unsupported format. Use 'json' or 'txt'")

# this is for the csv export

@router.get("/export/csv")
async def export_analyses_csv(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    
    from fastapi.responses import StreamingResponse
    import csv
    import io
    
    analysis_service = AnalysisService()
    analyses = analysis_service.get_user_analyses(db, current_user.id, limit=1000)
    
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    
    writer.writerow([
        'ID', 'Document Name', 'Query', 'Status', 'Created At', 
        'Processing Time (s)', 'Result Preview'
    ])
    
    
    for analysis in analyses:
        writer.writerow([
            analysis.id,
            analysis.document.original_filename if analysis.document else 'N/A',
            analysis.query,
            analysis.status,
            analysis.created_at.isoformat(),
            analysis.processing_time_seconds or 0,
            (analysis.analysis_result[:100] + '...') if analysis.analysis_result and len(analysis.analysis_result) > 100 else analysis.analysis_result
        ])
    
    output.seek(0)
    
    
    response = StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=analyses_{current_user.username}.csv"}
    )
    
    return response


@router.post("/sample", response_model=dict)
async def analyze_sample_document(
    path: str = Form(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    """Analyze a sample document that already exists on the server."""
    
    # Validate that this is a safe path (only allow files in data directory)
    if not path.startswith('data/') or '..' in path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file path. Only files in data directory are allowed."
        )
    
    # Check if file exists
    if not os.path.exists(path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sample file not found"
        )
    
    try:
        # Read the existing file
        with open(path, "rb") as f:
            content = f.read()
        
        # Validate file size
        if not FileValidationMixin.is_safe_file_size(content):
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File too large. Maximum size is {settings.max_file_size_mb}MB"
            )
        
        # Calculate file checksum
        checksum = hashlib.md5(content).hexdigest()
        filename = os.path.basename(path)
        
        # Save document metadata to database
        document = Document(
            filename=filename,
            original_filename=filename,
            file_path=path,
            file_size=len(content),
            mime_type="application/pdf",
            checksum=checksum,
            user_id=current_user.id
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # Invalidate user cache
        if cache.enabled:
            await cache.invalidate_user_cache(current_user.id)
        
        # Process analysis
        analysis_service = AnalysisService()
        analysis_query = query.strip() or f"Analyze this financial document: {filename}"
        
        # Extract text from PDF
        try:
            try:
                import PyPDF2
                import io
                
                pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
                text_content = ""
                for page in pdf_reader.pages:
                    text_content += page.extract_text() + "\\n"
                
                if not text_content.strip():
                    text_content = f"PDF file: {filename} - Unable to extract text content automatically."
                    
            except ImportError:
                text_content = f"PDF file: {filename} - PDF text extraction not available (PyPDF2 not installed)."
                
        except Exception as pdf_error:
            logger.warning(f"PDF text extraction failed: {pdf_error}")
            text_content = f"PDF file: {filename} - Text extraction failed: {str(pdf_error)}"
        
        # Run analysis
        result = analysis_service.analyze_document(text_content, analysis_query)
        
        # Save analysis to database
        analysis = analysis_service.create_analysis_record(
            db=db,
            document_id=document.id,
            user_id=current_user.id,
            query=analysis_query,
            result=result
        )
        
        return {
            "status": "completed",
            "message": "Sample document analysis completed successfully",
            "document_id": document.id,
            "analysis_id": analysis.id,
            "result": result,
            "query": analysis_query
        }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing sample document: {str(e)}")