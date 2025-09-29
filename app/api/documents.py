"""
Document management API routes.
"""
import os
import uuid
import hashlib
import time
from typing import Optional
from fastapi import APIRouter, File, UploadFile, Form, HTTPException, status, Depends
from sqlalchemy.orm import Session
from app.core import get_current_active_user, settings, FileValidationMixin
from app.db import get_database
from app.models import Document, User, AuditLog
from app.schemas import DocumentResponse
from app.services import cache, AnalysisService
from datetime import datetime

router = APIRouter(tags=["documents"])

# this api is to get the documents uploaded by the user who is logged in

@router.get("/", response_model=list[DocumentResponse])
async def get_user_documents(
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    
    
    # try to get from cache first (if available)
    if cache.enabled:
        cached_docs = await cache.get_documents_cache(current_user.id, search or "", offset, limit)
        if cached_docs:
            return cached_docs
    
    
    query = db.query(Document).filter(Document.user_id == current_user.id)
    
   
    if search:
        search_term = f"%{search.strip()}%"
        query = query.filter(
            Document.original_filename.ilike(search_term) |
            Document.filename.ilike(search_term)
        )
    
   
    documents = query.order_by(Document.upload_timestamp.desc()).offset(offset).limit(limit).all()
    
    # here we decide the response format
    doc_responses = [DocumentResponse(
        id=doc.id,
        filename=doc.original_filename,
        original_filename=doc.original_filename,
        file_size=doc.file_size,
        mime_type=doc.mime_type,
        upload_timestamp=doc.upload_timestamp,
        user_id=doc.user_id
    ) for doc in documents]
    
    
    if cache.enabled:
        await cache.set_documents_cache(current_user.id, [doc.dict() for doc in doc_responses], search or "", offset, limit)
    
    
    audit_log = AuditLog(
        user_id=current_user.id,
        action="documents_list",
        resource_type="documents",
        details=f"Listed documents with search='{search}', limit={limit}, offset={offset}",
        timestamp=datetime.utcnow()
    )
    db.add(audit_log)
    db.commit()
    
    return doc_responses

# upldoad the document and analyze it

@router.post("/upload", response_model=dict)
async def upload_document(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    
    
    start_time = time.time()
    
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
        
        file_id = str(uuid.uuid4())
        file_path = os.path.join(settings.upload_dir, f"financial_document_{file_id}.pdf")
        
        
        os.makedirs(settings.upload_dir, exist_ok=True)
        
        # file is saved here
        with open(file_path, "wb") as f:
            f.write(content)
        
        
        checksum = hashlib.md5(content).hexdigest()
        
        # save document metadata to database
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
        
        # we validate here, user cache after document upload
        if cache.enabled:
            await cache.invalidate_user_cache(current_user.id)
        
        
        if not query or query.strip() == "":
            query = "Analyze this financial document for investment insights"
            
        
        analysis_service = AnalysisService()
        response = analysis_service.analyze_document(str(content), query.strip())
        
        # final here
        processing_time = int(time.time() - start_time)
        analysis = analysis_service.create_analysis_record(
            db=db,
            document_id=document.id,
            user_id=current_user.id,
            query=query.strip(),
            result=response,
            processing_time=processing_time
        )
        
        return {
            "status": "success",
            "query": query,
            "analysis": response,
            "file_processed": file.filename,
            "document_id": document.id,
            "analysis_id": analysis.id,
            "processing_time": processing_time
        }
        
    except Exception as e:
        
        if 'file_path' in locals() and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass
        
        raise HTTPException(status_code=500, detail=f"Error processing financial document: {str(e)}")

#delete the document

@router.delete("/{document_id}")
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_database)
):
    
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    
    try:
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
    except Exception:
        pass  # continue 
    
    
    db.delete(document)
    db.commit()
    
    
    if cache.enabled:
        await cache.invalidate_user_cache(current_user.id)
    
    return {"message": "Document deleted successfully"}