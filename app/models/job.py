from sqlalchemy import Column, String, Integer, DateTime, Text, JSON, Float, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from ..db.database import Base

class ProcessingJob(Base):
    __tablename__ = "processing_jobs"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign key to document
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False, index=True)
    
    # Job information
    job_type = Column(String(50), nullable=False, index=True)  # upload, reprocess, extract, etc.
    status = Column(String(50), nullable=False, default="pending", index=True)  # pending, processing, completed, failed
    progress = Column(Integer, default=0)  # 0-100
    
    # Processing details
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    processing_time = Column(Float, nullable=True)  # in seconds
    
    # Results and errors
    result = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    error_details = Column(JSON, nullable=True)
    
    # Processing configuration
    processing_config = Column(JSON, nullable=True)  # Configuration used for processing
    
    # Worker information
    worker_id = Column(String(100), nullable=True)
    queue_name = Column(String(50), nullable=True)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    document = relationship("Document", back_populates="processing_jobs")

    def __repr__(self):
        return f"<ProcessingJob(id={self.id}, type={self.job_type}, status={self.status})>"

    @property
    def is_completed(self) -> bool:
        return self.status == "completed"

    @property
    def is_processing(self) -> bool:
        return self.status in ["pending", "processing"]

    @property
    def has_failed(self) -> bool:
        return self.status == "failed"

    @property
    def can_retry(self) -> bool:
        return self.has_failed and self.retry_count < self.max_retries

    def to_dict(self):
        return {
            "id": str(self.id),
            "document_id": str(self.document_id),
            "job_type": self.job_type,
            "status": self.status,
            "progress": self.progress,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "processing_time": self.processing_time,
            "error_message": self.error_message,
            "retry_count": self.retry_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
