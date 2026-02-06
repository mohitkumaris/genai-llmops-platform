"""
Ingestion API Endpoints

Append-only ingestion for traces, evaluations, costs, policies, and SLA records.

DESIGN RULES:
- POST only (append-only)
- No updates, no deletes
- Return 201 on success
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from llmops.models.trace import TraceRecord
from llmops.models.evaluation import EvaluationRecord
from llmops.models.cost import CostRecord
from llmops.models.policy import PolicyOutcome
from llmops.models.sla import SLARecord

router = APIRouter(prefix="/ingest", tags=["ingestion"])


# --- Request Models ---

class TraceIngestRequest(BaseModel):
    """Request body for trace ingestion."""
    request_id: str
    agent_name: str
    success: bool
    started_at: str  # ISO format
    finished_at: str  # ISO format
    latency_ms: Optional[int] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    session_id: Optional[str] = None
    error: Optional[str] = None


class EvaluationIngestRequest(BaseModel):
    """Request body for evaluation ingestion."""
    request_id: str
    score: float = Field(ge=0.0, le=1.0)
    passed: bool
    evaluator: str
    details: Dict[str, Any] = Field(default_factory=dict)
    session_id: Optional[str] = None


class CostIngestRequest(BaseModel):
    """Request body for cost ingestion."""
    request_id: str
    model: str
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    total_tokens: int = Field(ge=0)
    estimated_cost_usd: float = Field(ge=0.0)
    session_id: Optional[str] = None
    agent_name: Optional[str] = None


class PolicyIngestRequest(BaseModel):
    """Request body for policy outcome ingestion."""
    request_id: str
    status: str  # "pass" | "warn" | "fail"
    violations: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    checked_rules: int = Field(ge=0)
    session_id: Optional[str] = None


class SLAIngestRequest(BaseModel):
    """Request body for SLA ingestion."""
    request_id: str
    tier: str
    limits: Dict[str, Any] = Field(default_factory=dict)
    session_id: Optional[str] = None


# --- Response Models ---

class IngestResponse(BaseModel):
    """Standard response for ingestion endpoints."""
    id: str
    ingested_at: str
    message: str = "Record ingested successfully"


# --- Store References (injected at startup) ---

_trace_store = None
_evaluation_store = None
_cost_store = None
_policy_store = None
_sla_store = None


def init_stores(trace_store, evaluation_store, cost_store, policy_store, sla_store):
    """Initialize store references. Called at app startup."""
    global _trace_store, _evaluation_store, _cost_store, _policy_store, _sla_store
    _trace_store = trace_store
    _evaluation_store = evaluation_store
    _cost_store = cost_store
    _policy_store = policy_store
    _sla_store = sla_store


# --- Endpoints ---

@router.post("/trace", status_code=status.HTTP_201_CREATED, response_model=IngestResponse)
async def ingest_trace(request: TraceIngestRequest) -> IngestResponse:
    """
    Ingest an execution trace.
    
    This is an append-only operation. No updates or deletes are possible.
    """
    if _trace_store is None:
        raise HTTPException(status_code=500, detail="Trace store not initialized")
    
    started_at = datetime.fromisoformat(request.started_at)
    finished_at = datetime.fromisoformat(request.finished_at)
    
    # Calculate latency if not provided
    latency_ms = request.latency_ms
    if latency_ms is None:
        delta = finished_at - started_at
        latency_ms = int(delta.total_seconds() * 1000)
    
    record = TraceRecord(
        request_id=request.request_id,
        agent_name=request.agent_name,
        success=request.success,
        started_at=started_at,
        finished_at=finished_at,
        latency_ms=latency_ms,
        metadata=request.metadata,
        session_id=request.session_id,
        error=request.error,
    )
    
    _trace_store.append(record)
    
    return IngestResponse(
        id=record.trace_id,
        ingested_at=record.ingested_at.isoformat(),
    )


@router.post("/evaluation", status_code=status.HTTP_201_CREATED, response_model=IngestResponse)
async def ingest_evaluation(request: EvaluationIngestRequest) -> IngestResponse:
    """
    Ingest an evaluation result.
    
    This is an append-only operation. No updates or deletes are possible.
    """
    if _evaluation_store is None:
        raise HTTPException(status_code=500, detail="Evaluation store not initialized")
    
    record = EvaluationRecord(
        request_id=request.request_id,
        score=request.score,
        passed=request.passed,
        evaluator=request.evaluator,
        details=request.details,
        session_id=request.session_id,
    )
    
    _evaluation_store.append(record)
    
    return IngestResponse(
        id=record.evaluation_id,
        ingested_at=record.ingested_at.isoformat(),
    )


@router.post("/cost", status_code=status.HTTP_201_CREATED, response_model=IngestResponse)
async def ingest_cost(request: CostIngestRequest) -> IngestResponse:
    """
    Ingest a cost record.
    
    This is an append-only operation. No updates or deletes are possible.
    """
    if _cost_store is None:
        raise HTTPException(status_code=500, detail="Cost store not initialized")
    
    record = CostRecord(
        request_id=request.request_id,
        model=request.model,
        input_tokens=request.input_tokens,
        output_tokens=request.output_tokens,
        total_tokens=request.total_tokens,
        estimated_cost_usd=request.estimated_cost_usd,
        session_id=request.session_id,
        agent_name=request.agent_name,
    )
    
    _cost_store.append(record)
    
    return IngestResponse(
        id=record.cost_id,
        ingested_at=record.ingested_at.isoformat(),
    )


@router.post("/policy", status_code=status.HTTP_201_CREATED, response_model=IngestResponse)
async def ingest_policy(request: PolicyIngestRequest) -> IngestResponse:
    """
    Ingest a policy outcome.
    
    This is an append-only operation. No updates or deletes are possible.
    """
    if _policy_store is None:
        raise HTTPException(status_code=500, detail="Policy store not initialized")
    
    record = PolicyOutcome(
        request_id=request.request_id,
        status=request.status,
        violations=tuple(request.violations),
        warnings=tuple(request.warnings),
        checked_rules=request.checked_rules,
        session_id=request.session_id,
    )
    
    _policy_store.append(record)
    
    return IngestResponse(
        id=record.outcome_id,
        ingested_at=record.ingested_at.isoformat(),
    )


@router.post("/sla", status_code=status.HTTP_201_CREATED, response_model=IngestResponse)
async def ingest_sla(request: SLAIngestRequest) -> IngestResponse:
    """
    Ingest an SLA classification.
    
    This is an append-only operation. No updates or deletes are possible.
    """
    if _sla_store is None:
        raise HTTPException(status_code=500, detail="SLA store not initialized")
    
    record = SLARecord(
        request_id=request.request_id,
        tier=request.tier,
        limits=request.limits,
        session_id=request.session_id,
    )
    
    _sla_store.append(record)
    
    return IngestResponse(
        id=record.sla_id,
        ingested_at=record.ingested_at.isoformat(),
    )
