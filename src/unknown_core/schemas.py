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
