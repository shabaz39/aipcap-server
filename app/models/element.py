from sqlalchemy import Column, String, Integer, DateTime, Text, JSON, Float, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from ..db.database import Base

class Element(Base):
    __tablename__ = "elements"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    
    # Foreign key to document
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False, index=True)
    
    # Element identification
    element_type = Column(String(50), nullable=False, index=True)  # text, table, image, form, header, footer
    element_index = Column(Integer, nullable=False)  # Order within document
    page_number = Column(Integer, nullable=False, index=True)
    
    # Content
    content = Column(Text, nullable=True)
    raw_content = Column(Text, nullable=True)  # Original extracted content
    
    # Positioning and layout
    bbox = Column(JSON, nullable=True)  # Bounding box coordinates
    layout_metadata = Column(JSON, nullable=True)  # Layout-specific data
    
    # Table-specific fields
    table_data = Column(JSON, nullable=True)  # Structured table data
    table_rows = Column(Integer, nullable=True)
    table_columns = Column(Integer, nullable=True)
    has_header = Column(Boolean, default=False)
    
    # Form-specific fields
    form_fields = Column(JSON, nullable=True)  # Form field data
    field_type = Column(String(50), nullable=True)  # checkbox, radio, text, etc.
    field_value = Column(Text, nullable=True)
    
    # Image-specific fields
    image_path = Column(String(500), nullable=True)
    image_metadata = Column(JSON, nullable=True)
    ocr_text = Column(Text, nullable=True)
    
    # Quality and confidence
    extraction_confidence = Column(Float, nullable=True)
    ocr_confidence = Column(Float, nullable=True)
    processing_notes = Column(Text, nullable=True)
    
    # Classification and features
    semantic_type = Column(String(100), nullable=True)  # AI-determined semantic type
    features = Column(JSON, nullable=True)  # Extracted features for ML
    
    # Vector embedding (for semantic search)
    has_embedding = Column(Boolean, default=False)
    embedding_model = Column(String(100), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    document = relationship("Document", back_populates="elements")
    labels = relationship("Label", back_populates="element", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Element(id={self.id}, type={self.element_type}, page={self.page_number})>"

    @property
    def is_table(self) -> bool:
        return self.element_type == "table"

    @property
    def is_form(self) -> bool:
        return self.element_type == "form"

    @property
    def is_image(self) -> bool:
        return self.element_type == "image"

    @property
    def is_text(self) -> bool:
        return self.element_type == "text"

    def to_dict(self):
        return {
            "id": str(self.id),
            "document_id": str(self.document_id),
            "element_type": self.element_type,
            "element_index": self.element_index,
            "page_number": self.page_number,
            "content": self.content,
            "bbox": self.bbox,
            "table_data": self.table_data if self.is_table else None,
            "form_fields": self.form_fields if self.is_form else None,
            "extraction_confidence": self.extraction_confidence,
            "semantic_type": self.semantic_type,
            "has_embedding": self.has_embedding,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }