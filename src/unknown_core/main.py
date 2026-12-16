from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException

from . import db
from .config import settings
from .policy import evaluate_action
from .intelligence import analyze_request
from .schemas import (
    ActionProposal,
    AgentResponse,
    EventCreate,
    EventResponse,
    HealthResponse,
    PolicyDecision,
    TaskCreate,
    TaskResponse,
    TaskStepUpdate,
    IntelligenceRequest,
    IntelligenceAnalysis,
    AIProviderStatus,
    AIGenerateRequest,
    AIGenerateResponse,
    MemoryCreate,
    MemoryResponse,
    CreatorDraftCreate,
    CreatorDraftResponse,
    LabValidationResponse,
    SandboxStatusResponse,
)
from .providers import provider, ProviderNotConfigured
from .creator import validate_draft_files
from .lab import validate_files as validate_lab_files
from .sandbox_runtime import inspect_sandbox_runtime

from . import evolution_store
from . import action_engine
from .action_engine import create_proposal as create_action_proposal, review_proposal as review_action_record, execute_proposal as execute_action_proposal
from .action_schemas import ActionProposalCreate, ActionReviewCreate, ActionProposalResponse
from .evolution import create_proposal as create_evolution_proposal, evaluate as evaluate_evolution, review as review_evolution
from .evolution_schemas import (
    EvolutionProposalCreate, EvolutionEvaluationCreate, EvolutionReviewCreate,
    EvolutionProposalResponse, EvolutionAuditResponse,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.initialize()
    evolution_store.initialize()
    action_engine.initialize()
    yield


app = FastAPI(
    title="PROJECT UNKNOWN — Core API",
    description="Local-first foundation API. Proposed actions are not executed.",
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


AGENTS = [
    AgentResponse(agent_id="unknown.core", name="UNKNOWN CORE", purpose="Coördineert taken en bewaakt beleidsgrenzen.", capabilities=["task.orchestration", "policy.check"]),
    AgentResponse(agent_id="unknown.discovery", name="UNKNOWN DISCOVERY", purpose="Analyseert doelen en structureert onderzoeksvragen.", capabilities=["analysis", "research_planning"]),
    AgentResponse(agent_id="unknown.lab", name="UNKNOWN LAB", purpose="Ontwerpt testplannen; voert nog geen gegenereerde code uit.", capabilities=["test_planning"]),
]


def _build_plan(objective: str, context: str) -> list[dict]:
    # Deterministic and auditable: no model output or generated code is executed.
    return [
        {"step_id": "understand", "title": "Doel begrijpen", "description": "Leg doel, context en ontbrekende informatie vast.", "status": "pending"},
        {"step_id": "decompose", "title": "Werk opdelen", "description": "Maak een controleerbare lijst van deelproblemen en afhankelijkheden.", "status": "pending"},
        {"step_id": "risk_review", "title": "Risico- en beleidscontrole", "description": "Controleer bevoegdheden, externe effecten en benodigde menselijke goedkeuring.", "status": "pending"},
        {"step_id": "proposal", "title": "Voorstel voorbereiden", "description": "Lever een voorstel op ter beoordeling; voer niets extern uit.", "status": "pending"},
    ]


@app.get("/agents", response_model=list[AgentResponse])
def list_agents():
    return AGENTS


@app.post("/tasks", response_model=TaskResponse)
def create_task(task: TaskCreate):
    task_id = str(uuid4())
    stored = db.create_task(task_id, task.objective, _build_plan(task.objective, task.context))
    return TaskResponse(**stored)


@app.get("/tasks/{task_id}", response_model=TaskResponse)
def read_task(task_id: str):
    stored = db.get_task(task_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskResponse(**stored)


@app.patch("/tasks/{task_id}/steps/{step_id}", response_model=TaskResponse)
def update_task_step(task_id: str, step_id: str, update: TaskStepUpdate):
    try:
        stored = db.update_task_step(task_id, step_id, update.status)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if stored is None:
        raise HTTPException(status_code=404, detail="Task or step not found")
    return TaskResponse(**stored)


@app.get("/ai/provider", response_model=AIProviderStatus)
def ai_provider_status():
    info = provider.info()
    return AIProviderStatus(provider=info.provider, configured=info.configured, model=info.model, base_url=info.base_url)


@app.post("/ai/generate", response_model=AIGenerateResponse)
async def ai_generate(request: AIGenerateRequest):
    """Generate text only. Returned model content is never executed."""
    info = provider.info()
    try:
        output = await provider.generate(request.prompt)
    except ProviderNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI provider request failed") from exc
    return AIGenerateResponse(provider=info.provider, model=info.model, output=output)


@app.post("/intelligence/analyze", response_model=IntelligenceAnalysis)
def intelligence_analyze(request: IntelligenceRequest):
    """Analyze an objective and return a proposal; never executes it."""
    return analyze_request(request)


@app.post("/memory", response_model=MemoryResponse)
def create_memory(memory: MemoryCreate):
    """Persist a sourced memory item. Stored content is not treated as policy."""
    stored = db.create_memory(
        str(uuid4()), memory.category, memory.title, memory.content,
        memory.source, memory.trust_level, memory.tags,
    )
    return MemoryResponse(**stored)


@app.get("/memory", response_model=list[MemoryResponse])
def search_memory(q: str = "", category: str = "", limit: int = 20):
    if len(q) > 200 or len(category) > 80 or not 1 <= limit <= 100:
        raise HTTPException(status_code=400, detail="Invalid memory search parameters")
    return [MemoryResponse(**item) for item in db.search_memories(q, category, limit)]


@app.get("/memory/{memory_id}", response_model=MemoryResponse)
def read_memory(memory_id: str):
    stored = db.get_memory(memory_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    return MemoryResponse(**stored)


@app.post("/creator/drafts", response_model=CreatorDraftResponse)
def create_component_draft(request: CreatorDraftCreate):
    """Store an untrusted source draft for review; never writes or executes files."""
    try:
        files = validate_draft_files([item.model_dump() for item in request.files])
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    stored = db.create_creator_draft(str(uuid4()), request.name, request.purpose, files)
    return CreatorDraftResponse(**stored)


@app.get("/creator/drafts/{draft_id}", response_model=CreatorDraftResponse)
def read_component_draft(draft_id: str):
    stored = db.get_creator_draft(draft_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Creator draft not found")
    return CreatorDraftResponse(**stored)


@app.post("/lab/drafts/{draft_id}/validate", response_model=LabValidationResponse)
def validate_creator_draft(draft_id: str):
    """Run non-executing static checks against a stored creator draft."""
    draft = db.get_creator_draft(draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="Creator draft not found")
    result = validate_lab_files(draft["files"])
    stored = db.create_lab_run(str(uuid4()), draft_id, result)
    return LabValidationResponse(**stored)


@app.get("/lab/runs/{run_id}", response_model=LabValidationResponse)
def read_lab_run(run_id: str):
    stored = db.get_lab_run(run_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Lab run not found")
    return LabValidationResponse(**stored)




@app.get("/lab/sandbox/status", response_model=SandboxStatusResponse)
def sandbox_runtime_status():
    """Report runtime readiness only; this endpoint never executes draft code."""
    return SandboxStatusResponse(**inspect_sandbox_runtime(
        enabled=settings.enable_sandbox,
        image=settings.sandbox_image,
    ))


@app.post("/evolution/proposals", response_model=EvolutionProposalResponse)
def submit_evolution_proposal(request: EvolutionProposalCreate):
    return create_evolution_proposal(request)


@app.get("/evolution/proposals", response_model=list[EvolutionProposalResponse])
def list_evolution_proposals(limit: int = 50):
    if not 1 <= limit <= 100:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 100")
    return evolution_store.list_proposals(limit)


@app.get("/evolution/proposals/{proposal_id}", response_model=EvolutionProposalResponse)
def read_evolution_proposal(proposal_id: str):
    proposal = evolution_store.get_proposal(proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="Evolution proposal not found")
    return proposal


@app.post("/evolution/proposals/{proposal_id}/evaluate", response_model=EvolutionProposalResponse)
def evaluate_evolution_proposal(proposal_id: str, request: EvolutionEvaluationCreate):
    try:
        proposal = evaluate_evolution(proposal_id, request)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if proposal is None:
        raise HTTPException(status_code=404, detail="Evolution proposal not found")
    return proposal


@app.post("/evolution/proposals/{proposal_id}/review", response_model=EvolutionProposalResponse)
def review_evolution_proposal(proposal_id: str, request: EvolutionReviewCreate):
    try:
        proposal = review_evolution(proposal_id, request.approve)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if proposal is None:
        raise HTTPException(status_code=404, detail="Evolution proposal not found")
    return proposal


@app.get("/evolution/proposals/{proposal_id}/audit", response_model=list[EvolutionAuditResponse])
def read_evolution_audit(proposal_id: str):
    if evolution_store.get_proposal(proposal_id) is None:
        raise HTTPException(status_code=404, detail="Evolution proposal not found")
    return evolution_store.proposal_audit(proposal_id)


@app.post("/actions/proposals", response_model=ActionProposalResponse)
def submit_action_proposal(request: ActionProposalCreate):
    try:
        return create_action_proposal(str(uuid4()), request.action_type, request.workspace_name)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/actions/proposals", response_model=list[ActionProposalResponse])
def list_action_proposals(limit: int = 50):
    if not 1 <= limit <= 100:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 100")
    return action_engine.list_proposals(limit)


@app.get("/actions/proposals/{action_id}", response_model=ActionProposalResponse)
def read_action_proposal(action_id: str):
    action = action_engine.get_proposal(action_id)
    if action is None:
        raise HTTPException(status_code=404, detail="Action proposal not found")
    return action


@app.post("/actions/proposals/{action_id}/review", response_model=ActionProposalResponse)
def review_action_proposal(action_id: str, request: ActionReviewCreate):
    try:
        action = review_action_record(action_id, request.approve)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if action is None:
        raise HTTPException(status_code=404, detail="Action proposal not found")
    return action


@app.post("/actions/proposals/{action_id}/execute", response_model=ActionProposalResponse)
def execute_action(action_id: str):
    try:
        action = execute_action_proposal(action_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail="Workspace already exists") from exc
    if action is None:
        raise HTTPException(status_code=404, detail="Action proposal not found")
    return action


@app.get("/actions/proposals/{action_id}/audit")
def read_action_audit(action_id: str):
    if action_engine.get_proposal(action_id) is None:
        raise HTTPException(status_code=404, detail="Action proposal not found")
    return action_engine.audit(action_id)
