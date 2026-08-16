from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

class DocumentBase(BaseModel):
    filename: str = Field(..., min_length=1, max_length=255)
    original_filename: str = Field(..., min_length=1, max_length=255)
    file_type: str = Field(..., min_length=1, max_length=50)
    file_size: int = Field(..., gt=0)

class DocumentCreate(DocumentBase):
    file_path: str = Field(..., min_length=1, max_length=500)
    processing_config: Optional[Dict[str, Any]] = None

class DocumentUpdate(BaseModel):
    filename: Optional[str] = Field(None, min_length=1, max_length=255)
    processing_status: Optional[str] = Field(None, min_length=1, max_length=50)
    total_pages: Optional[int] = Field(None, ge=0)
    total_elements: Optional[int] = Field(None, ge=0)
    word_count: Optional[int] = Field(None, ge=0)
    has_tables: Optional[bool] = None
    has_forms: Optional[bool] = None
    has_images: Optional[bool] = None
    text_content: Optional[str] = None
    layout_analysis: Optional[Dict[str, Any]] = None
    extraction_metadata: Optional[Dict[str, Any]] = None
    processing_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    ocr_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)

class DocumentResponse(DocumentBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    processing_status: str
    processing_started_at: Optional[datetime] = None
    processing_completed_at: Optional[datetime] = None
    processing_error: Optional[str] = None
    total_pages: Optional[int] = None
    total_elements: int = 0
    word_count: Optional[int] = None
    has_tables: bool = False
    has_forms: bool = False
    has_images: bool = False
    layout_analysis: Optional[Dict[str, Any]] = None
    extraction_metadata: Optional[Dict[str, Any]] = None
    processing_confidence: Optional[float] = None
    ocr_confidence: Optional[float] = None
    created_at: datetime
    updated_at: datetime

class DocumentWithElements(DocumentResponse):
    elements: List["ElementResponse"] = []
    labels: List["LabelResponse"] = []

class DocumentList(BaseModel):
    documents: List[DocumentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

class DocumentStats(BaseModel):
    total_documents: int
    processing_status_counts: Dict[str, int]
    file_type_counts: Dict[str, int]
    total_file_size: int
    avg_processing_time: Optional[float] = None
