from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from uuid import UUID

class SOPCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None

class SOPResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class SOPRuleCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    validation_hint: Optional[str] = None
    required: bool = True
    order_index: int = 0
    example_document_id: Optional[UUID] = None
    example_element_id: Optional[UUID] = None
    example_content: Optional[str] = None

class SOPRuleUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=1)
    validation_hint: Optional[str] = None
    required: Optional[bool] = None
    order_index: Optional[int] = None

class SOPRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sop_id: UUID
    name: str
    description: str
    validation_hint: Optional[str] = None
    required: bool
    order_index: int
    example_document_id: Optional[UUID] = None
    example_element_id: Optional[UUID] = None
    example_content: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class SOPWithRules(SOPResponse):
    rules: List[SOPRuleResponse] = []

class SOPRuleMatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sop_id: UUID
    rule_id: UUID
    document_id: UUID
    matched_element_id: Optional[UUID] = None
    status: str
    extracted_value: Optional[str] = None
    confidence: Optional[float] = None
    reasoning: Optional[str] = None
    evaluated_at: datetime

class SOPEvaluateRequest(BaseModel):
    document_id: UUID

class SOPEvaluationResultItem(BaseModel):
    rule: SOPRuleResponse
    match: SOPRuleMatchResponse
