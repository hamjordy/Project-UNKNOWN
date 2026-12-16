from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str = "unknown-core"
    version: str = "0.1.0"
    mode: str


class EventCreate(BaseModel):
    event_type: str = Field(min_length=1, max_length=80)
    summary: str = Field(min_length=1, max_length=1000)
    source: str = Field(default="local", max_length=80)


class EventResponse(BaseModel):
    id: int
    event_type: str
    summary: str
    source: str
    created_at: datetime


class ActionProposal(BaseModel):
    action_type: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=1000)
    risk: Literal["low", "medium", "high", "critical"]
    requests_external_effect: bool = False


class PolicyDecision(BaseModel):
    allowed: bool
    requires_approval: bool
    reason: str


class AgentResponse(BaseModel):
    agent_id: str
    name: str
    purpose: str
    capabilities: list[str]
    execution_mode: Literal["planning_only"] = "planning_only"


class TaskCreate(BaseModel):
    objective: str = Field(min_length=5, max_length=1000)
    context: str = Field(default="", max_length=3000)


class TaskStep(BaseModel):
    step_id: str
    title: str
    description: str
    status: Literal["pending", "in_progress", "completed", "blocked"] = "pending"


class TaskStepUpdate(BaseModel):
    status: Literal["pending", "in_progress", "completed", "blocked"]


class TaskResponse(BaseModel):
    task_id: str
    objective: str
    status: Literal["planned", "in_progress", "completed", "blocked"]
    steps: list[TaskStep]
    created_at: datetime


class IntelligenceRequest(BaseModel):
    objective: str = Field(min_length=5, max_length=1000)
    context: str = Field(default="", max_length=3000)


class IntelligenceAnalysis(BaseModel):
    intent: Literal["research", "creation", "planning", "general"]
    summary: str
    risk_level: Literal["low", "medium", "high"]
    risk_flags: list[str]
    requires_human_approval: bool
    proposed_steps: list[str]
    execution_status: Literal["not_executed"] = "not_executed"
    engine: str


class AIProviderStatus(BaseModel):
    provider: Literal["disabled", "ollama", "openai_compatible"]
    configured: bool
    model: str
    base_url: str
    execution_status: Literal["not_executed"] = "not_executed"


class AIGenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)


class AIGenerateResponse(BaseModel):
    provider: str
    model: str
    output: str
    execution_status: Literal["not_executed"] = "not_executed"


class MemoryCreate(BaseModel):
    category: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=160)
    content: str = Field(min_length=1, max_length=10000)
    source: str = Field(min_length=1, max_length=300)
    trust_level: Literal["user_provided", "observed", "generated", "external"] = "user_provided"
    tags: list[str] = Field(default_factory=list, max_length=20)


class MemoryResponse(BaseModel):
    memory_id: str
    category: str
    title: str
    content: str
    source: str
    trust_level: Literal["user_provided", "observed", "generated", "external"]
    tags: list[str]
    created_at: datetime


class CreatorFile(BaseModel):
    path: str = Field(min_length=1, max_length=180)
    content: str = Field(min_length=1, max_length=20000)


class CreatorDraftCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    purpose: str = Field(min_length=5, max_length=1000)
    files: list[CreatorFile] = Field(min_length=1, max_length=10)


class CreatorDraftResponse(BaseModel):
    draft_id: str
    name: str
    purpose: str
    files: list[CreatorFile]
    status: Literal["draft"] = "draft"
    created_at: datetime


class LabFinding(BaseModel):
    path: str
    severity: Literal["error", "warning"]
    message: str
    line: int | None = None


class LabValidationResponse(BaseModel):
    run_id: str
    draft_id: str
    result: Literal["passed", "failed"]
    files_checked: int
    error_count: int
    warning_count: int
    findings: list[LabFinding]
    validator: str
    execution_status: Literal["not_executed"] = "not_executed"
    created_at: datetime


class SandboxStatusResponse(BaseModel):
    status: Literal["disabled", "not_configured", "unavailable", "image_missing", "ready"]
    enabled: bool
    docker_available: bool
    image_available: bool
    detail: str
