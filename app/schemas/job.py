from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any, List  # <-- ADD List HERE
from datetime import datetime
from uuid import UUID

class JobBase(BaseModel):
    job_type: str = Field(..., min_length=1, max_length=50)
    processing_config: Optional[Dict[str, Any]] = None

class JobCreate(JobBase):
    document_id: UUID
    queue_name: Optional[str] = Field(None, max_length=50)
    max_retries: int = Field(3, ge=0, le=10)

class JobUpdate(BaseModel):
    status: Optional[str] = Field(None, min_length=1, max_length=50)
    progress: Optional[int] = Field(None, ge=0, le=100)
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None
    worker_id: Optional[str] = Field(None, max_length=100)
    processing_time: Optional[float] = Field(None, ge=0.0)

class JobResponse(JobBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    document_id: UUID
    status: str
    progress: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    processing_time: Optional[float] = None
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None
    worker_id: Optional[str] = None
    queue_name: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    created_at: datetime
    updated_at: datetime

class JobList(BaseModel):
    jobs: List[JobResponse]
    total: int
    page: int
    page_size: int
    total_pages: int

class JobStats(BaseModel):
    total_jobs: int
    status_counts: Dict[str, int]
    avg_processing_time: Optional[float] = None
    success_rate: float
    failed_jobs_today: int
