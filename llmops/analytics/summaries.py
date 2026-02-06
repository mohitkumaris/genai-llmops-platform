"""
Analytics Summaries API

Query endpoints for aggregated analytics.

DESIGN RULES:
- GET only (read-only)
- Returns pre-computed summaries
- No mutations
"""

from dataclasses import asdict
from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from llmops.analytics.aggregator import (
    aggregate_costs,
    aggregate_policies,
    aggregate_evaluations,
    aggregate_traces,
    aggregate_slas,
)

router = APIRouter(prefix="/summary", tags=["analytics"])


# --- Response Models ---

class CostSummaryResponse(BaseModel):
    """Cost summary response."""
    total_cost_usd: float
    total_tokens: int
    total_input_tokens: int
    total_output_tokens: int
    request_count: int
    avg_cost_per_request: float
    by_model: Dict[str, float]
    by_agent: Dict[str, float]


class PolicySummaryResponse(BaseModel):
    """Policy summary response."""
    total_checks: int
    pass_count: int
    warn_count: int
    fail_count: int
    pass_rate: float
    violation_counts: Dict[str, int]
    warning_counts: Dict[str, int]


class EvaluationSummaryResponse(BaseModel):
    """Evaluation summary response."""
    total_evaluations: int
    passed_count: int
    failed_count: int
    pass_rate: float
    avg_score: float
    by_evaluator: Dict[str, Dict[str, Any]]


class TraceSummaryResponse(BaseModel):
    """Trace summary response."""
    total_traces: int
    success_count: int
    failure_count: int
    success_rate: float
    avg_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    by_agent: Dict[str, Dict[str, Any]]


class SLASummaryResponse(BaseModel):
    """SLA summary response."""
    total_records: int
    by_tier: Dict[str, int]


# --- Store References ---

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

@router.get("/costs", response_model=CostSummaryResponse)
async def get_cost_summary(
    start_time: Optional[str] = Query(None, description="Start of time range (ISO format)"),
    end_time: Optional[str] = Query(None, description="End of time range (ISO format)"),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
) -> CostSummaryResponse:
    """
    Get aggregated cost summary.
    
    Returns total costs, token counts, and breakdowns by model and agent.
    """
    if _cost_store is None:
        raise HTTPException(status_code=500, detail="Cost store not initialized")
    
    if session_id:
        records = _cost_store.query_by_session_id(session_id)
    elif start_time and end_time:
        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)
        records = _cost_store.query_by_time_range(start, end, limit=10000)
    else:
        records = _cost_store.get_all(limit=10000)
    
    summary = aggregate_costs(records)
    return CostSummaryResponse(**asdict(summary))


@router.get("/policies", response_model=PolicySummaryResponse)
async def get_policy_summary(
    start_time: Optional[str] = Query(None, description="Start of time range (ISO format)"),
    end_time: Optional[str] = Query(None, description="End of time range (ISO format)"),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
) -> PolicySummaryResponse:
    """
    Get aggregated policy summary.
    
    Returns pass/warn/fail counts and violation breakdowns.
    """
    if _policy_store is None:
        raise HTTPException(status_code=500, detail="Policy store not initialized")
    
    if session_id:
        records = _policy_store.query_by_session_id(session_id)
    elif start_time and end_time:
        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)
        records = _policy_store.query_by_time_range(start, end, limit=10000)
    else:
        records = _policy_store.get_all(limit=10000)
    
    summary = aggregate_policies(records)
    return PolicySummaryResponse(**asdict(summary))


@router.get("/evaluations", response_model=EvaluationSummaryResponse)
async def get_evaluation_summary(
    start_time: Optional[str] = Query(None, description="Start of time range (ISO format)"),
    end_time: Optional[str] = Query(None, description="End of time range (ISO format)"),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
) -> EvaluationSummaryResponse:
    """
    Get aggregated evaluation summary.
    
    Returns pass rates, average scores, and breakdowns by evaluator.
    """
    if _evaluation_store is None:
        raise HTTPException(status_code=500, detail="Evaluation store not initialized")
    
    if session_id:
        records = _evaluation_store.query_by_session_id(session_id)
    elif start_time and end_time:
        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)
        records = _evaluation_store.query_by_time_range(start, end, limit=10000)
    else:
        records = _evaluation_store.get_all(limit=10000)
    
    summary = aggregate_evaluations(records)
    return EvaluationSummaryResponse(**asdict(summary))


@router.get("/traces", response_model=TraceSummaryResponse)
async def get_trace_summary(
    start_time: Optional[str] = Query(None, description="Start of time range (ISO format)"),
    end_time: Optional[str] = Query(None, description="End of time range (ISO format)"),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
    agent_name: Optional[str] = Query(None, description="Filter by agent name"),
) -> TraceSummaryResponse:
    """
    Get aggregated trace summary.
    
    Returns success rates, latency percentiles, and breakdowns by agent.
    """
    if _trace_store is None:
        raise HTTPException(status_code=500, detail="Trace store not initialized")
    
    if session_id:
        records = _trace_store.query_by_session_id(session_id)
    elif start_time and end_time:
        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)
        records = _trace_store.query_by_time_range(start, end, limit=10000)
    else:
        records = _trace_store.get_all(limit=10000)
    
    # Apply agent filter if specified
    if agent_name:
        records = [r for r in records if r.agent_name == agent_name]
    
    summary = aggregate_traces(records)
    return TraceSummaryResponse(**asdict(summary))


@router.get("/slas", response_model=SLASummaryResponse)
async def get_sla_summary(
    start_time: Optional[str] = Query(None, description="Start of time range (ISO format)"),
    end_time: Optional[str] = Query(None, description="End of time range (ISO format)"),
    session_id: Optional[str] = Query(None, description="Filter by session ID"),
) -> SLASummaryResponse:
    """
    Get aggregated SLA summary.
    
    Returns tier distribution.
    """
    if _sla_store is None:
        raise HTTPException(status_code=500, detail="SLA store not initialized")
    
    if session_id:
        records = _sla_store.query_by_session_id(session_id)
    elif start_time and end_time:
        start = datetime.fromisoformat(start_time)
        end = datetime.fromisoformat(end_time)
        records = _sla_store.query_by_time_range(start, end, limit=10000)
    else:
        records = _sla_store.get_all(limit=10000)
    
    summary = aggregate_slas(records)
    return SLASummaryResponse(**asdict(summary))
