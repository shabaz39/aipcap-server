from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List, Optional
import structlog

from ...db.database import get_db
from ...models.element import Element
from ...schemas.element import ElementResponse, ElementList, ElementSearch, ElementSearchResult
from ...services.vector_service import VectorSearchService

router = APIRouter()
logger = structlog.get_logger()

vector_search = VectorSearchService()

@router.get("/{element_id}", response_model=ElementResponse)
async def get_element(
    element_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get element by ID"""
    
    try:
        result = await db.execute(select(Element).where(Element.id == element_id))
        element = result.scalar_one_or_none()
        
        if not element:
            raise HTTPException(status_code=404, detail="Element not found")
        
        return ElementResponse.model_validate(element)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get element", element_id=element_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve element")

@router.get("/", response_model=ElementList)
async def list_elements(
    document_id: Optional[str] = Query(None),
    element_type: Optional[str] = Query(None),
    page_number: Optional[int] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """List elements with filtering and pagination"""
    
    try:
        # Build query
        query = select(Element)
        count_query = select(func.count(Element.id))
        
        conditions = []
        if document_id:
            conditions.append(Element.document_id == document_id)
        if element_type:
            conditions.append(Element.element_type == element_type)
        if page_number:
            conditions.append(Element.page_number == page_number)
        
        if conditions:
            query = query.where(and_(*conditions))
            count_query = count_query.where(and_(*conditions))
        
        # Get total count
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        # Get elements
        elements_result = await db.execute(
            query.order_by(Element.page_number, Element.element_index)
            .offset(skip)
            .limit(limit)
        )
        elements = elements_result.scalars().all()
        
        return ElementList(
            elements=[ElementResponse.model_validate(elem) for elem in elements],
            total=total,
            page=skip // limit + 1,
            page_size=limit,
            total_pages=(total + limit - 1) // limit
        )
        
    except Exception as e:
        logger.error("Failed to list elements", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve elements")

@router.post("/search", response_model=List[ElementSearchResult])
async def search_elements(
    search_request: ElementSearch,
    db: AsyncSession = Depends(get_db)
):
    """Search elements using semantic search"""
    
    try:
        # Perform vector search
        results = await vector_search.search_similar_elements(
            query=search_request.query,
            element_types=search_request.element_types,
            document_id=search_request.document_id,
            limit=search_request.limit,
            similarity_threshold=search_request.similarity_threshold
        )
        
        # Get element details from database
        search_results = []
        for result in results:
            element_result = await db.execute(
                select(Element).where(Element.id == result["element_id"])
            )
            element = element_result.scalar_one_or_none()
            
            if element:
                search_results.append(
                    ElementSearchResult(
                        element=ElementResponse.model_validate(element),
                        similarity_score=result["similarity_score"],
                        matching_content=result.get("matching_content")
                    )
                )
        
        return search_results
        
    except Exception as e:
        logger.error("Failed to search elements", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to search elements")
