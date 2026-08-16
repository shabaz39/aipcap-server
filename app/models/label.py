from sqlalchemy import Column, String, DateTime, Text, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from ..db.database import Base

class Label(Base):
    __tablename__ = "labels"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign keys
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False, index=True)
    element_id = Column(UUID(as_uuid=True), ForeignKey("elements.id"), nullable=False, index=True)
    
    # Label information
    label = Column(String(200), nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)  # extract, validate, compare, analyze
    instruction = Column(Text, nullable=True)
    
    # User information
    created_by = Column(String(100), nullable=True)  # User who created the label
    
    # AI-related fields
    ai_generated = Column(String(10), default="manual")  # manual, ai_suggested, ai_auto
    confidence_score = Column(String(10), nullable=True)  # AI confidence if applicable
    
    # Annotation data
    annotation_data = Column(JSON, nullable=True)  # Additional annotation metadata
    
    # Validation status
    is_validated = Column(String(10), default="pending")  # pending, validated, rejected
    validated_by = Column(String(100), nullable=True)
    validated_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    document = relationship("Document", back_populates="labels")
    element = relationship("Element", back_populates="labels")

    def __repr__(self):
        return f"<Label(id={self.id}, label={self.label}, category={self.category})>"

    @property
    def is_ai_generated(self) -> bool:
        return self.ai_generated in ["ai_suggested", "ai_auto"]

    @property
    def is_validation_complete(self) -> bool:
        return self.is_validated == "validated"

    def to_dict(self):
        return {
            "id": str(self.id),
            "document_id": str(self.document_id),
            "element_id": str(self.element_id),
            "label": self.label,
            "category": self.category,
            "instruction": self.instruction,
            "created_by": self.created_by,
            "ai_generated": self.ai_generated,
            "confidence_score": self.confidence_score,
            "is_validated": self.is_validated,
            "validated_by": self.validated_by,
            "validated_at": self.validated_at.isoformat() if self.validated_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }