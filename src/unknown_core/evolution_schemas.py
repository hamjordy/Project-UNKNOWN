from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class EvolutionProposalCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=10, max_length=3000)
    rationale: str = Field(min_length=10, max_length=2000)
    expected_benefit: str = Field(min_length=5, max_length=1000)
    risk_level: Literal["low", "medium", "high", "critical"]


class EvolutionEvaluationCreate(BaseModel):
    tests_passed: bool
    score: int = Field(ge=0, le=100)
    test_summary: str = Field(min_length=5, max_length=2000)


class EvolutionReviewCreate(BaseModel):
    approve: bool


class EvolutionProposalResponse(BaseModel):
    proposal_id: str
    title: str
    description: str
    rationale: str
    expected_benefit: str
    risk_level: str
    status: str
    test_passed: bool | None = None
    evaluation_score: int | None = None
    test_summary: str | None = None
    created_at: datetime
    reviewed_at: datetime | None = None


class EvolutionAuditResponse(BaseModel):
    audit_id: str
    proposal_id: str
    event: str
    details: str
    created_at: datetime
