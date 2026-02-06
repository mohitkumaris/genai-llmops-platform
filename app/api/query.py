"""
Query API Endpoints

Read-only query endpoints for traces, evaluations, costs, policies, and SLA records.

DESIGN RULES:
- GET only (read-only)
- Filter by time range, request_id, session_id, agent
- Pagination with limit
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

router = APIRouter(prefix="/query", tags=["query"])


# --- Response Models ---

class TraceResponse(BaseModel):
    """Response model for trace records."""
    trace_id: str
    request_id: str
    session_id: Optional[str]
    agent_name: str
    success: bool
    started_at: str
    finished_at: str
    latency_ms: int
    metadata: Dict[str, Any]
    error: Optional[str]
    ingested_at: str


class EvaluationResponse(BaseModel):
    """Response model for evaluation records."""
    evaluation_id: str
    request_id: str
    session_id: Optional[str]
    score: float
    passed: bool
    evaluator: str
    details: Dict[str, Any]
    ingested_at: str


class CostResponse(BaseModel):
    """Response model for cost records."""
    cost_id: str
    request_id: str
    session_id: Optional[str]
    agent_name: Optional[str]
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost_usd: float
    ingested_at: str


class PolicyResponse(BaseModel):
    """Response model for policy outcomes."""
    outcome_id: str
    request_id: str
    session_id: Optional[str]
    status: str
    violations: List[str]
    warnings: List[str]
    checked_rules: int
    ingested_at: str


class SLAResponse(BaseModel):
    """Response model for SLA records."""
    sla_id: str
    request_id: str
    session_id: Optional[str]
    tier: str
    limits: Dict[str, Any]
    ingested_at: str


class QueryResultMeta(BaseModel):
    """Metadata for query results."""
    count: int
    limit: int
    has_more: bool


class TracesQueryResult(BaseModel):
    """Result of traces query."""
    meta: QueryResultMeta
    data: List[TraceResponse]


class EvaluationsQueryResult(BaseModel):
    """Result of evaluations query."""
    meta: QueryResultMeta
    data: List[EvaluationResponse]


class CostsQueryResult(BaseModel):
    """Result of costs query."""
    meta: QueryResultMeta
    data: List[CostResponse]


class PoliciesQueryResult(BaseModel):
    """Result of policies query."""
    meta: QueryResultMeta
    data: List[PolicyResponse]


class SLAsQueryResult(BaseModel):
    """Result of SLAs query."""
    meta: QueryResultMeta
    data: List[SLAResponse]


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

@router.get("/traces", response_model=TracesQueryResult)
async def query_traces(
    request_id: Optional[str] = Query(None, description="Filter by request ID"),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
    agent_name: Optional[str] = Query(None, description="Filter by agent name"),
    start_time: Optional[str] = Query(None, description="Start of time range (ISO format)"),
    end_time: Optional[str] = Query(None, description="End of time range (ISO format)"),
    success: Optional[bool] = Query(None, description="Filter by success status"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results"),
) -> TracesQueryResult:
    """
    Query execution traces.
    
    Supports filtering by request_id, session_id, agent_name, time range, and success status.
    """
    if _trace_store is None:
        raise HTTPException(status_code=500, detail="Trace store not initialized")
    
    # Get base results
    if request_id:
        records = _trace_store.query_by_request_id(request_id)
    elif session_id:
        records = _trace_store.query_by_session_id(session_id)
    elif start_time and end_time:
        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)
        records = _trace_store.query_by_time_range(start, end, limit=limit + 1)
    else:
        records = _trace_store.get_all(limit=limit + 1)
    
    # Apply additional filters
    if agent_name:
        records = [r for r in records if r.agent_name == agent_name]
    if success is not None:
        records = [r for r in records if r.success == success]
    
    # Check for more results
    has_more = len(records) > limit
    records = records[:limit]
    
    return TracesQueryResult(
        meta=QueryResultMeta(count=len(records), limit=limit, has_more=has_more),
        data=[TraceResponse(**r.to_dict()) for r in records],
    )


@router.get("/evaluations", response_model=EvaluationsQueryResult)
async def query_evaluations(
    request_id: Optional[str] = Query(None, description="Filter by request ID"),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
    evaluator: Optional[str] = Query(None, description="Filter by evaluator"),
    passed: Optional[bool] = Query(None, description="Filter by pass status"),
    min_score: Optional[float] = Query(None, ge=0.0, le=1.0, description="Minimum score"),
    start_time: Optional[str] = Query(None, description="Start of time range (ISO format)"),
    end_time: Optional[str] = Query(None, description="End of time range (ISO format)"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results"),
) -> EvaluationsQueryResult:
    """
    Query evaluation records.
    
    Supports filtering by request_id, session_id, evaluator, pass status, and score.
    """
    if _evaluation_store is None:
        raise HTTPException(status_code=500, detail="Evaluation store not initialized")
    
    # Get base results
    if request_id:
        records = _evaluation_store.query_by_request_id(request_id)
    elif session_id:
        records = _evaluation_store.query_by_session_id(session_id)
    elif start_time and end_time:
        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)
        records = _evaluation_store.query_by_time_range(start, end, limit=limit + 1)
    else:
        records = _evaluation_store.get_all(limit=limit + 1)
    
    # Apply additional filters
    if evaluator:
        records = [r for r in records if r.evaluator == evaluator]
    if passed is not None:
        records = [r for r in records if r.passed == passed]
    if min_score is not None:
        records = [r for r in records if r.score >= min_score]
    
    # Check for more results
    has_more = len(records) > limit
    records = records[:limit]
    
    return EvaluationsQueryResult(
        meta=QueryResultMeta(count=len(records), limit=limit, has_more=has_more),
        data=[EvaluationResponse(**r.to_dict()) for r in records],
    )


@router.get("/costs", response_model=CostsQueryResult)
async def query_costs(
    request_id: Optional[str] = Query(None, description="Filter by request ID"),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
    agent_name: Optional[str] = Query(None, description="Filter by agent name"),
    model: Optional[str] = Query(None, description="Filter by model"),
    start_time: Optional[str] = Query(None, description="Start of time range (ISO format)"),
    end_time: Optional[str] = Query(None, description="End of time range (ISO format)"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results"),
) -> CostsQueryResult:
    """
    Query cost records.
    
    Supports filtering by request_id, session_id, agent_name, and model.
    """
    if _cost_store is None:
        raise HTTPException(status_code=500, detail="Cost store not initialized")
    
    # Get base results
    if request_id:
        records = _cost_store.query_by_request_id(request_id)
    elif session_id:
        records = _cost_store.query_by_session_id(session_id)
    elif start_time and end_time:
        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)
        records = _cost_store.query_by_time_range(start, end, limit=limit + 1)
    else:
        records = _cost_store.get_all(limit=limit + 1)
    
    # Apply additional filters
    if agent_name:
        records = [r for r in records if r.agent_name == agent_name]
    if model:
        records = [r for r in records if r.model == model]
    
    # Check for more results
    has_more = len(records) > limit
    records = records[:limit]
    
    return CostsQueryResult(
        meta=QueryResultMeta(count=len(records), limit=limit, has_more=has_more),
        data=[CostResponse(**r.to_dict()) for r in records],
    )


@router.get("/policies", response_model=PoliciesQueryResult)
async def query_policies(
    request_id: Optional[str] = Query(None, description="Filter by request ID"),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
    status: Optional[str] = Query(None, description="Filter by status (pass/warn/fail)"),
    start_time: Optional[str] = Query(None, description="Start of time range (ISO format)"),
    end_time: Optional[str] = Query(None, description="End of time range (ISO format)"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results"),
) -> PoliciesQueryResult:
    """
    Query policy outcomes.
    
    Supports filtering by request_id, session_id, and status.
    """
    if _policy_store is None:
        raise HTTPException(status_code=500, detail="Policy store not initialized")
    
    # Get base results
    if request_id:
        records = _policy_store.query_by_request_id(request_id)
    elif session_id:
        records = _policy_store.query_by_session_id(session_id)
    elif start_time and end_time:
        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)
        records = _policy_store.query_by_time_range(start, end, limit=limit + 1)
    else:
        records = _policy_store.get_all(limit=limit + 1)
    
    # Apply additional filters
    if status:
        records = [r for r in records if r.status == status]
    
    # Check for more results
    has_more = len(records) > limit
    records = records[:limit]
    
    return PoliciesQueryResult(
        meta=QueryResultMeta(count=len(records), limit=limit, has_more=has_more),
        data=[PolicyResponse(**r.to_dict()) for r in records],
    )


@router.get("/slas", response_model=SLAsQueryResult)
async def query_slas(
    request_id: Optional[str] = Query(None, description="Filter by request ID"),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
    tier: Optional[str] = Query(None, description="Filter by tier"),
    start_time: Optional[str] = Query(None, description="Start of time range (ISO format)"),
    end_time: Optional[str] = Query(None, description="End of time range (ISO format)"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results"),
) -> SLAsQueryResult:
    """
    Query SLA records.
    
    Supports filtering by request_id, session_id, and tier.
    """
    if _sla_store is None:
        raise HTTPException(status_code=500, detail="SLA store not initialized")
    
    # Get base results
    if request_id:
        records = _sla_store.query_by_request_id(request_id)
    elif session_id:
        records = _sla_store.query_by_session_id(session_id)
    elif start_time and end_time:
        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)
        records = _sla_store.query_by_time_range(start, end, limit=limit + 1)
    else:
        records = _sla_store.get_all(limit=limit + 1)
    
    # Apply additional filters
    if tier:
        records = [r for r in records if r.tier == tier]
    
    # Check for more results
    has_more = len(records) > limit
    records = records[:limit]
    
    return SLAsQueryResult(
        meta=QueryResultMeta(count=len(records), limit=limit, has_more=has_more),
        data=[SLAResponse(**r.to_dict()) for r in records],
    )
