from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

class ElementBase(BaseModel):
    element_type: str = Field(..., min_length=1, max_length=50)
    element_index: int = Field(..., ge=0)
    page_number: int = Field(..., ge=1)
    content: Optional[str] = None

class ElementCreate(ElementBase):
    document_id: UUID
    raw_content: Optional[str] = None
    bbox: Optional[Dict[str, float]] = None
    layout_metadata: Optional[Dict[str, Any]] = None
    table_data: Optional[List[Dict[str, Any]]] = None
    table_rows: Optional[int] = Field(None, ge=0)
    table_columns: Optional[int] = Field(None, ge=0)
    has_header: bool = False
    form_fields: Optional[Dict[str, Any]] = None
    field_type: Optional[str] = Field(None, max_length=50)
    field_value: Optional[str] = None
    image_path: Optional[str] = Field(None, max_length=500)
    image_metadata: Optional[Dict[str, Any]] = None
    ocr_text: Optional[str] = None
    extraction_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    ocr_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    processing_notes: Optional[str] = None
    semantic_type: Optional[str] = Field(None, max_length=100)
    features: Optional[Dict[str, Any]] = None

class ElementUpdate(BaseModel):
    content: Optional[str] = None
    bbox: Optional[Dict[str, float]] = None
    layout_metadata: Optional[Dict[str, Any]] = None
    table_data: Optional[List[Dict[str, Any]]] = None
    form_fields: Optional[Dict[str, Any]] = None
    field_value: Optional[str] = None
    ocr_text: Optional[str] = None
    extraction_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    ocr_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    semantic_type: Optional[str] = Field(None, max_length=100)
    features: Optional[Dict[str, Any]] = None
    has_embedding: Optional[bool] = None
    embedding_model: Optional[str] = Field(None, max_length=100)

class ElementResponse(ElementBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    document_id: UUID
    raw_content: Optional[str] = None
    bbox: Optional[Dict[str, float]] = None
    layout_metadata: Optional[Dict[str, Any]] = None
    table_data: Optional[List[Dict[str, Any]]] = None
    table_rows: Optional[int] = None
    table_columns: Optional[int] = None
    has_header: bool = False
    form_fields: Optional[Dict[str, Any]] = None
    field_type: Optional[str] = None
    field_value: Optional[str] = None
    image_path: Optional[str] = None
    image_metadata: Optional[Dict[str, Any]] = None
    ocr_text: Optional[str] = None
    extraction_confidence: Optional[float] = None
    ocr_confidence: Optional[float] = None
    processing_notes: Optional[str] = None
    semantic_type: Optional[str] = None
    features: Optional[Dict[str, Any]] = None
    has_embedding: bool = False
    embedding_model: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class ElementWithLabels(ElementResponse):
    labels: List["LabelResponse"] = []

class ElementList(BaseModel):
    elements: List[ElementResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

class ElementSearch(BaseModel):
    query: str = Field(..., min_length=1)
    element_types: Optional[List[str]] = None
    document_id: Optional[UUID] = None
    page_numbers: Optional[List[int]] = None
    limit: int = Field(10, ge=1, le=100)
    similarity_threshold: float = Field(0.7, ge=0.0, le=1.0)

class ElementSearchResult(BaseModel):
    element: ElementResponse
    similarity_score: float
    matching_content: Optional[str] = None
