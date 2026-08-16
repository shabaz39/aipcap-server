from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any, List  # <-- ADD List HERE
from datetime import datetime
from uuid import UUID

class LabelBase(BaseModel):
    label: str = Field(..., min_length=1, max_length=200)
    category: str = Field(..., min_length=1, max_length=50)
    instruction: Optional[str] = None

class LabelCreate(LabelBase):
    document_id: UUID
    element_id: UUID
    created_by: Optional[str] = Field(None, max_length=100)
    ai_generated: str = Field("manual", max_length=10)
    confidence_score: Optional[str] = Field(None, max_length=10)
    annotation_data: Optional[Dict[str, Any]] = None

class LabelUpdate(BaseModel):
    label: Optional[str] = Field(None, min_length=1, max_length=200)
    category: Optional[str] = Field(None, min_length=1, max_length=50)
    instruction: Optional[str] = None
    is_validated: Optional[str] = Field(None, max_length=10)
    validated_by: Optional[str] = Field(None, max_length=100)
    annotation_data: Optional[Dict[str, Any]] = None

class LabelResponse(LabelBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    document_id: UUID
    element_id: UUID
    created_by: Optional[str] = None
    ai_generated: str = "manual"
    confidence_score: Optional[str] = None
    annotation_data: Optional[Dict[str, Any]] = None
    is_validated: str = "pending"
    validated_by: Optional[str] = None
    validated_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

class LabelList(BaseModel):
    labels: List[LabelResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

class LabelStats(BaseModel):
    total_labels: int
    category_counts: Dict[str, int]
    validation_status_counts: Dict[str, int]
    ai_generated_count: int
    manual_count: int

class LabelSuggestion(BaseModel):
    suggested_label: str
    category: str
    confidence: float
    reasoning: str
    similar_elements: List[UUID]

# Import fixes for forward references
from .document import DocumentResponse, DocumentWithElements
from .element import ElementResponse, ElementWithLabels

# Update forward references
DocumentWithElements.model_rebuild()
ElementWithLabels.model_rebuild()