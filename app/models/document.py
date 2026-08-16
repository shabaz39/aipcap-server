from sqlalchemy import Column, String, Integer, DateTime, Text, Boolean, JSON, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from ..db.database import Base

class Document(Base):
    __tablename__ = "documents"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Basic information
    filename = Column(String(255), nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False, index=True)
    file_size = Column(Integer, nullable=False)
    file_path = Column(String(500), nullable=False)
    
    # Processing information
    processing_status = Column(String(50), nullable=False, default="pending", index=True)
    processing_started_at = Column(DateTime, nullable=True)
    processing_completed_at = Column(DateTime, nullable=True)
    processing_error = Column(Text, nullable=True)
    
    # Document analysis results
    total_pages = Column(Integer, nullable=True)
    total_elements = Column(Integer, nullable=True, default=0)
    word_count = Column(Integer, nullable=True)
    has_tables = Column(Boolean, default=False)
    has_forms = Column(Boolean, default=False)
    has_images = Column(Boolean, default=False)
    
    # Content and metadata
    text_content = Column(Text, nullable=True)
    layout_analysis = Column(JSON, nullable=True)
    extraction_metadata = Column(JSON, nullable=True)
    
    # Quality metrics
    processing_confidence = Column(Float, nullable=True)
    ocr_confidence = Column(Float, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    elements = relationship("Element", back_populates="document", cascade="all, delete-orphan")
    labels = relationship("Label", back_populates="document", cascade="all, delete-orphan")
    processing_jobs = relationship("ProcessingJob", back_populates="document", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Document(id={self.id}, filename={self.filename}, status={self.processing_status})>"

    @property
    def is_processed(self) -> bool:
        return self.processing_status == "completed"

    @property
    def is_processing(self) -> bool:
        return self.processing_status in ["pending", "processing"]

    @property
    def has_error(self) -> bool:
        return self.processing_status == "failed"

    def to_dict(self):
        return {
            "id": str(self.id),
            "filename": self.filename,
            "original_filename": self.original_filename,
            "file_type": self.file_type,
            "file_size": self.file_size,
            "processing_status": self.processing_status,
            "total_pages": self.total_pages,
            "total_elements": self.total_elements,
            "word_count": self.word_count,
            "has_tables": self.has_tables,
            "has_forms": self.has_forms,
            "has_images": self.has_images,
            "processing_confidence": self.processing_confidence,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
