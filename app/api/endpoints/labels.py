from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import structlog

from ...db.database import get_db
from ...services.label_service import LabelService
from ...schemas.label import LabelCreate, LabelUpdate, LabelResponse, LabelSuggestion

router = APIRouter()
logger = structlog.get_logger()

label_service = LabelService()

@router.post("/", response_model=LabelResponse)
async def create_label(
    label_data: LabelCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new label"""
    
    try:
        return await label_service.create_label(db, label_data)
    except Exception as e:
        logger.error("Failed to create label", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to create label")

@router.get("/document/{document_id}", response_model=List[LabelResponse])
async def get_document_labels(
    document_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """Get all labels for a document"""
    
    try:
        return await label_service.get_labels_for_document(db, document_id, skip, limit)
    except Exception as e:
        logger.error("Failed to get document labels", document_id=document_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve labels")

@router.get("/element/{element_id}", response_model=List[LabelResponse])
async def get_element_labels(
    element_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get all labels for an element"""
    
    try:
        return await label_service.get_labels_for_element(db, element_id)
    except Exception as e:
        logger.error("Failed to get element labels", element_id=element_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve labels")

@router.put("/{label_id}", response_model=LabelResponse)
async def update_label(
    label_id: str,
    label_update: LabelUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a label"""
    
    try:
        return await label_service.update_label(db, label_id, label_update)
    except Exception as e:
        logger.error("Failed to update label", label_id=label_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to update label")

@router.delete("/{label_id}")
async def delete_label(
    label_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete a label"""
    
    try:
        success = await label_service.delete_label(db, label_id)
        if success:
            return {"message": "Label deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail="Label not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete label", label_id=label_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to delete label")

@router.get("/element/{element_id}/suggestions", response_model=List[LabelSuggestion])
async def get_label_suggestions(
    element_id: str,
    limit: int = Query(5, ge=1, le=10),
    db: AsyncSession = Depends(get_db)
):
    """Get label suggestions for an element"""
    
    try:
        return await label_service.suggest_labels(db, element_id, limit)
    except Exception as e:
        logger.error("Failed to get label suggestions", element_id=element_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get suggestions")