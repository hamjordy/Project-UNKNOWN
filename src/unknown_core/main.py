from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from . import db
from .config import settings
from .policy import evaluate_action
from .schemas import (
    ActionProposal,
    EventCreate,
    EventResponse,
    HealthResponse,
    PolicyDecision,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.initialize()
    yield


app = FastAPI(
    title="PROJECT UNKNOWN — Core API",
    description="Local-first foundation API. Phase 1 does not execute proposed actions.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok", mode=settings.env)


@app.post("/events", response_model=EventResponse)
def create_event(event: EventCreate):
    return db.add_event(event.event_type, event.summary, event.source)


@app.get("/events", response_model=list[EventResponse])
def list_events(limit: int = 50):
    if not 1 <= limit <= 200:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 200")
    return db.recent_events(limit)


@app.post("/policy/evaluate", response_model=PolicyDecision)
def policy_evaluate(proposal: ActionProposal):
    return evaluate_action(proposal, settings.allow_external_actions)
