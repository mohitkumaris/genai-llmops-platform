"""
Analytics Aggregator

Aggregation functions for observability data.

DESIGN RULES:
- Pure functions (no side effects)
- Read-only (never modifies data)
- Time-series friendly
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from llmops.models.trace import TraceRecord
from llmops.models.evaluation import EvaluationRecord
from llmops.models.cost import CostRecord
from llmops.models.policy import PolicyOutcome
from llmops.models.sla import SLARecord


@dataclass(frozen=True)
class CostSummary:
    """Aggregated cost summary."""
    total_cost_usd: float
    total_tokens: int
    total_input_tokens: int
    total_output_tokens: int
    request_count: int
    avg_cost_per_request: float
    by_model: Dict[str, float]
    by_agent: Dict[str, float]


@dataclass(frozen=True)
class PolicySummary:
    """Aggregated policy summary."""
    total_checks: int
    pass_count: int
    warn_count: int
    fail_count: int
    pass_rate: float
    violation_counts: Dict[str, int]
    warning_counts: Dict[str, int]


@dataclass(frozen=True)
class EvaluationSummary:
    """Aggregated evaluation summary."""
    total_evaluations: int
    passed_count: int
    failed_count: int
    pass_rate: float
    avg_score: float
    by_evaluator: Dict[str, Dict[str, Any]]


@dataclass(frozen=True)
class TraceSummary:
    """Aggregated trace summary."""
    total_traces: int
    success_count: int
    failure_count: int
    success_rate: float
    avg_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    by_agent: Dict[str, Dict[str, Any]]


@dataclass(frozen=True)
class SLASummary:
    """Aggregated SLA summary."""
    total_records: int
    by_tier: Dict[str, int]


def aggregate_costs(records: List[CostRecord]) -> CostSummary:
    """
    Aggregate cost records into a summary.
    
    Args:
        records: List of cost records to aggregate
        
    Returns:
        CostSummary with totals and breakdowns
    """
    if not records:
        return CostSummary(
            total_cost_usd=0.0,
            total_tokens=0,
            total_input_tokens=0,
            total_output_tokens=0,
            request_count=0,
            avg_cost_per_request=0.0,
            by_model={},
            by_agent={},
        )
    
    total_cost = sum(r.estimated_cost_usd for r in records)
    total_tokens = sum(r.total_tokens for r in records)
    total_input = sum(r.input_tokens for r in records)
    total_output = sum(r.output_tokens for r in records)
    count = len(records)
    
    by_model: Dict[str, float] = defaultdict(float)
    by_agent: Dict[str, float] = defaultdict(float)
    
    for r in records:
        by_model[r.model] += r.estimated_cost_usd
        if r.agent_name:
            by_agent[r.agent_name] += r.estimated_cost_usd
    
    return CostSummary(
        total_cost_usd=round(total_cost, 6),
        total_tokens=total_tokens,
        total_input_tokens=total_input,
        total_output_tokens=total_output,
        request_count=count,
        avg_cost_per_request=round(total_cost / count, 6) if count > 0 else 0.0,
        by_model=dict(by_model),
        by_agent=dict(by_agent),
    )


def aggregate_policies(records: List[PolicyOutcome]) -> PolicySummary:
    """
    Aggregate policy outcomes into a summary.
    
    Args:
        records: List of policy outcomes to aggregate
        
    Returns:
        PolicySummary with status counts and breakdowns
    """
    if not records:
        return PolicySummary(
            total_checks=0,
            pass_count=0,
            warn_count=0,
            fail_count=0,
            pass_rate=0.0,
            violation_counts={},
            warning_counts={},
        )
    
    pass_count = sum(1 for r in records if r.status == "pass")
    warn_count = sum(1 for r in records if r.status == "warn")
    fail_count = sum(1 for r in records if r.status == "fail")
    total = len(records)
    
    violation_counts: Dict[str, int] = defaultdict(int)
    warning_counts: Dict[str, int] = defaultdict(int)
    
    for r in records:
        for v in r.violations:
            violation_counts[v] += 1
        for w in r.warnings:
            warning_counts[w] += 1
    
    return PolicySummary(
        total_checks=total,
        pass_count=pass_count,
        warn_count=warn_count,
        fail_count=fail_count,
        pass_rate=round(pass_count / total, 4) if total > 0 else 0.0,
        violation_counts=dict(violation_counts),
        warning_counts=dict(warning_counts),
    )


def aggregate_evaluations(records: List[EvaluationRecord]) -> EvaluationSummary:
    """
    Aggregate evaluation records into a summary.
    
    Args:
        records: List of evaluation records to aggregate
        
    Returns:
        EvaluationSummary with pass rates and score averages
    """
    if not records:
        return EvaluationSummary(
            total_evaluations=0,
            passed_count=0,
            failed_count=0,
            pass_rate=0.0,
            avg_score=0.0,
            by_evaluator={},
        )
    
    passed = sum(1 for r in records if r.passed)
    failed = len(records) - passed
    total = len(records)
    avg_score = sum(r.score for r in records) / total
    
    by_evaluator: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"count": 0, "passed": 0, "total_score": 0.0}
    )
    
    for r in records:
        by_evaluator[r.evaluator]["count"] += 1
        by_evaluator[r.evaluator]["total_score"] += r.score
        if r.passed:
            by_evaluator[r.evaluator]["passed"] += 1
    
    # Calculate averages per evaluator
    for evaluator, data in by_evaluator.items():
        data["avg_score"] = round(data["total_score"] / data["count"], 4)
        data["pass_rate"] = round(data["passed"] / data["count"], 4)
        del data["total_score"]
    
    return EvaluationSummary(
        total_evaluations=total,
        passed_count=passed,
        failed_count=failed,
        pass_rate=round(passed / total, 4) if total > 0 else 0.0,
        avg_score=round(avg_score, 4),
        by_evaluator=dict(by_evaluator),
    )


def aggregate_traces(records: List[TraceRecord]) -> TraceSummary:
    """
    Aggregate trace records into a summary.
    
    Args:
        records: List of trace records to aggregate
        
    Returns:
        TraceSummary with success rates and latency percentiles
    """
    if not records:
        return TraceSummary(
            total_traces=0,
            success_count=0,
            failure_count=0,
            success_rate=0.0,
            avg_latency_ms=0.0,
            p50_latency_ms=0.0,
            p95_latency_ms=0.0,
            p99_latency_ms=0.0,
            by_agent={},
        )
    
    success = sum(1 for r in records if r.success)
    failure = len(records) - success
    total = len(records)
    
    latencies = sorted(r.latency_ms for r in records)
    avg_latency = sum(latencies) / total
    
    def percentile(lst: List[int], p: float) -> float:
        if not lst:
            return 0.0
        k = (len(lst) - 1) * p
        f = int(k)
        c = f + 1 if f + 1 < len(lst) else f
        return lst[f] + (k - f) * (lst[c] - lst[f])
    
    by_agent: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"count": 0, "success": 0, "total_latency": 0}
    )
    
    for r in records:
        by_agent[r.agent_name]["count"] += 1
        by_agent[r.agent_name]["total_latency"] += r.latency_ms
        if r.success:
            by_agent[r.agent_name]["success"] += 1
    
    # Calculate averages per agent
    for agent, data in by_agent.items():
        data["avg_latency_ms"] = round(data["total_latency"] / data["count"], 2)
        data["success_rate"] = round(data["success"] / data["count"], 4)
        del data["total_latency"]
    
    return TraceSummary(
        total_traces=total,
        success_count=success,
        failure_count=failure,
        success_rate=round(success / total, 4) if total > 0 else 0.0,
        avg_latency_ms=round(avg_latency, 2),
        p50_latency_ms=round(percentile(latencies, 0.50), 2),
        p95_latency_ms=round(percentile(latencies, 0.95), 2),
        p99_latency_ms=round(percentile(latencies, 0.99), 2),
        by_agent=dict(by_agent),
    )


def aggregate_slas(records: List[SLARecord]) -> SLASummary:
    """
    Aggregate SLA records into a summary.
    
    Args:
        records: List of SLA records to aggregate
        
    Returns:
        SLASummary with tier distribution
    """
    if not records:
        return SLASummary(total_records=0, by_tier={})
    
    by_tier: Dict[str, int] = defaultdict(int)
    for r in records:
        by_tier[r.tier] += 1
    
    return SLASummary(
        total_records=len(records),
        by_tier=dict(by_tier),
    )
