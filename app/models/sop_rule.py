from sqlalchemy import Column, String, DateTime, Text, ForeignKey, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from ..db.database import Base

class SOPRule(Base):
    __tablename__ = "sop_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    sop_id = Column(UUID(as_uuid=True), ForeignKey("sops.id"), nullable=False, index=True)

    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    validation_hint = Column(Text, nullable=True)
    required = Column(Boolean, default=True, nullable=False)
    order_index = Column(Integer, default=0, nullable=False)

    # Grounding example — the sample-document field this rule was created from
    example_document_id = Column(UUID(as_uuid=True), nullable=True)
    example_element_id = Column(UUID(as_uuid=True), nullable=True)
    example_content = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    sop = relationship("SOP", back_populates="rules")

    def __repr__(self):
        return f"<SOPRule(id={self.id}, name={self.name})>"

    def to_dict(self):
        return {
            "id": str(self.id),
            "sop_id": str(self.sop_id),
            "name": self.name,
            "description": self.description,
            "validation_hint": self.validation_hint,
            "required": self.required,
            "order_index": self.order_index,
            "example_document_id": str(self.example_document_id) if self.example_document_id else None,
            "example_element_id": str(self.example_element_id) if self.example_element_id else None,
            "example_content": self.example_content,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
