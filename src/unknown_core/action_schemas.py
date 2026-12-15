from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class ActionProposalCreate(BaseModel):
    action_type: Literal["create_workspace"] = "create_workspace"
    workspace_name: str = Field(min_length=1, max_length=60)


class ActionReviewCreate(BaseModel):
    approve: bool


class ActionProposalResponse(BaseModel):
    action_id: str
    action_type: str
    workspace_name: str
    status: Literal["pending_approval", "approved", "rejected", "executed"]
    created_at: datetime
    updated_at: datetime
    result: dict | None = None
