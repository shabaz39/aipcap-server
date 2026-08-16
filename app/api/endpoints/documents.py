from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
import structlog

from ...db.database import get_db
from ...models.document import Document
from ...models.element import Element
from ...schemas.document import DocumentResponse, DocumentList, DocumentWithElements
from ...schemas.element import ElementResponse
from ...services.file_handler import FileHandlerService

router = APIRouter()
logger = structlog.get_logger()

file_handler = FileHandlerService()

@router.get("/{document_id}", response_model=DocumentWithElements)
async def get_document(
    document_id: str,
    include_elements: bool = Query(True),
    db: AsyncSession = Depends(get_db)
):
    """Get document by ID with optional elements"""
    
    try:
        # Get document
        result = await db.execute(select(Document).where(Document.id == document_id))
        document = result.scalar_one_or_none()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        document_response = DocumentResponse.model_validate(document)
        
        if include_elements:
            # Get elements
            elements_result = await db.execute(
                select(Element)
                .where(Element.document_id == document_id)
                .order_by(Element.page_number, Element.element_index)
            )
            elements = elements_result.scalars().all()
            
            return DocumentWithElements(
                **document_response.model_dump(),
                elements=[ElementResponse.model_validate(elem) for elem in elements],
                labels=[]  # Labels would be loaded separately if needed
            )
        
        return DocumentWithElements(**document_response.model_dump())
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get document", document_id=document_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve document")

@router.get("/", response_model=DocumentList)
async def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None),
    file_type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """List documents with pagination and filtering"""
    
    try:
        # Build query
        query = select(Document)
        
        if status:
            query = query.where(Document.processing_status == status)
        
        if file_type:
            query = query.where(Document.file_type.ilike(f"%{file_type}%"))
        
        # Get total count
        count_query = select(func.count(Document.id))
        if status:
            count_query = count_query.where(Document.processing_status == status)
        if file_type:
            count_query = count_query.where(Document.file_type.ilike(f"%{file_type}%"))
        
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        # Get documents
        documents_result = await db.execute(
            query.order_by(Document.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        documents = documents_result.scalars().all()
        
        return DocumentList(
            documents=[DocumentResponse.model_validate(doc) for doc in documents],
            total=total,
            page=skip // limit + 1,
            page_size=limit,
            total_pages=(total + limit - 1) // limit
        )
        
    except Exception as e:
        logger.error("Failed to list documents", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve documents")

@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete a document and all related data"""
    
    try:
        # Get document
        result = await db.execute(select(Document).where(Document.id == document_id))
        document = result.scalar_one_or_none()
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Delete file
        await file_handler.delete_file(document.file_path)
        
        # Delete database record (cascades to elements, labels, jobs)
        await db.delete(document)
        await db.commit()
        
        logger.info("Document deleted successfully", document_id=document_id)
        return {"message": "Document deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete document", document_id=document_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to delete document")
