from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
import structlog

from ...db.database import get_db
from ...services.sop_service import SOPService
from ...schemas.sop import (
    SOPCreate, SOPResponse, SOPWithRules,
    SOPRuleCreate, SOPRuleUpdate, SOPRuleResponse,
    SOPEvaluateRequest, SOPRuleMatchResponse,
)
from ...core.exceptions import SOPMatchingError

router = APIRouter()
logger = structlog.get_logger()

sop_service = SOPService()

@router.post("/", response_model=SOPResponse)
async def create_sop(sop_data: SOPCreate, db: AsyncSession = Depends(get_db)):
    """Create a new SOP"""

    try:
        return await sop_service.create_sop(db, sop_data)
    except Exception as e:
        logger.error("Failed to create SOP", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to create SOP")

@router.get("/", response_model=List[SOPResponse])
async def list_sops(db: AsyncSession = Depends(get_db)):
    """List all SOPs"""

    try:
        return await sop_service.list_sops(db)
    except Exception as e:
        logger.error("Failed to list SOPs", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to list SOPs")

@router.get("/{sop_id}", response_model=SOPWithRules)
async def get_sop(sop_id: str, db: AsyncSession = Depends(get_db)):
    """Get an SOP with its rules"""

    try:
        sop = await sop_service.get_sop_with_rules(db, sop_id)
        if not sop:
            raise HTTPException(status_code=404, detail="SOP not found")
        return sop
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get SOP", sop_id=sop_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve SOP")

@router.delete("/{sop_id}")
async def delete_sop(sop_id: str, db: AsyncSession = Depends(get_db)):
    """Delete an SOP and all its rules"""

    try:
        deleted = await sop_service.delete_sop(db, sop_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="SOP not found")
        return {"message": "SOP deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete SOP", sop_id=sop_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to delete SOP")

@router.post("/{sop_id}/rules", response_model=SOPRuleResponse)
async def create_rule(sop_id: str, rule_data: SOPRuleCreate, db: AsyncSession = Depends(get_db)):
    """Add a rule to an SOP"""

    try:
        return await sop_service.create_rule(db, sop_id, rule_data)
    except Exception as e:
        logger.error("Failed to create SOP rule", sop_id=sop_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to create rule")

@router.put("/{sop_id}/rules/{rule_id}", response_model=SOPRuleResponse)
async def update_rule(sop_id: str, rule_id: str, rule_update: SOPRuleUpdate, db: AsyncSession = Depends(get_db)):
    """Update a rule"""

    try:
        rule = await sop_service.update_rule(db, rule_id, rule_update)
        if not rule:
            raise HTTPException(status_code=404, detail="Rule not found")
        return rule
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update SOP rule", rule_id=rule_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to update rule")

@router.delete("/{sop_id}/rules/{rule_id}")
async def delete_rule(sop_id: str, rule_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a rule"""

    try:
        deleted = await sop_service.delete_rule(db, rule_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Rule not found")
        return {"message": "Rule deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete SOP rule", rule_id=rule_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to delete rule")

@router.post("/{sop_id}/evaluate", response_model=List[SOPRuleMatchResponse])
async def evaluate_sop(sop_id: str, request: SOPEvaluateRequest, db: AsyncSession = Depends(get_db)):
    """Evaluate every rule in an SOP against a document's extracted elements"""

    try:
        return await sop_service.evaluate(db, sop_id, str(request.document_id))
    except SOPMatchingError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error("Failed to evaluate SOP", sop_id=sop_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to evaluate SOP")

@router.get("/{sop_id}/evaluations/{document_id}", response_model=List[SOPRuleMatchResponse])
async def get_evaluation(sop_id: str, document_id: str, db: AsyncSession = Depends(get_db)):
    """Get the latest persisted evaluation results for an SOP/document pair"""

    try:
        return await sop_service.get_latest_evaluation(db, sop_id, document_id)
    except Exception as e:
        logger.error("Failed to get SOP evaluation", sop_id=sop_id, document_id=document_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve evaluation")
