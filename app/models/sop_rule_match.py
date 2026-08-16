from sqlalchemy import Column, String, DateTime, Text, ForeignKey, Float
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid
from ..db.database import Base

class SOPRuleMatch(Base):
    """Persisted result of evaluating one SOPRule against one document."""

    __tablename__ = "sop_rule_matches"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    sop_id = Column(UUID(as_uuid=True), ForeignKey("sops.id"), nullable=False, index=True)
    rule_id = Column(UUID(as_uuid=True), ForeignKey("sop_rules.id"), nullable=False, index=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False, index=True)

    matched_element_id = Column(UUID(as_uuid=True), nullable=True)
    status = Column(String(20), nullable=False)  # found | warning | missing
    extracted_value = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)
    reasoning = Column(Text, nullable=True)

    evaluated_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    def __repr__(self):
        return f"<SOPRuleMatch(rule_id={self.rule_id}, document_id={self.document_id}, status={self.status})>"

    def to_dict(self):
        return {
            "id": str(self.id),
            "sop_id": str(self.sop_id),
            "rule_id": str(self.rule_id),
            "document_id": str(self.document_id),
            "matched_element_id": str(self.matched_element_id) if self.matched_element_id else None,
            "status": self.status,
            "extracted_value": self.extracted_value,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "evaluated_at": self.evaluated_at.isoformat() if self.evaluated_at else None,
        }
