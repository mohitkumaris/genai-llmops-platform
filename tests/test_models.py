"""
Tests for domain models.

Verifies:
- Immutability (frozen dataclasses)
- Serialization (to_dict / from_dict)
- ID generation
"""

import pytest
from datetime import datetime
from dataclasses import FrozenInstanceError

from llmops.models.trace import TraceRecord
from llmops.models.evaluation import EvaluationRecord
from llmops.models.cost import CostRecord
from llmops.models.policy import PolicyOutcome
from llmops.models.sla import SLARecord


class TestTraceRecord:
    """Tests for TraceRecord model."""
    
    def test_create_trace_record(self):
        """Test basic trace record creation."""
        record = TraceRecord(
            request_id="req-123",
            agent_name="general",
            success=True,
            started_at=datetime(2026, 2, 6, 10, 0, 0),
            finished_at=datetime(2026, 2, 6, 10, 0, 1),
            latency_ms=1000,
            metadata={"model": "gpt-4"},
        )
        
        assert record.request_id == "req-123"
        assert record.agent_name == "general"
        assert record.success is True
        assert record.latency_ms == 1000
        assert record.trace_id is not None  # Auto-generated
    
    def test_trace_record_immutable(self):
        """Test that trace records are frozen (immutable)."""
        record = TraceRecord(
            request_id="req-123",
            agent_name="general",
            success=True,
            started_at=datetime.now(),
            finished_at=datetime.now(),
            latency_ms=100,
        )
        
        with pytest.raises(FrozenInstanceError):
            record.request_id = "modified"  # type: ignore
    
    def test_trace_record_serialization(self):
        """Test to_dict and from_dict round-trip."""
        original = TraceRecord(
            request_id="req-123",
            agent_name="general",
            success=True,
            started_at=datetime(2026, 2, 6, 10, 0, 0),
            finished_at=datetime(2026, 2, 6, 10, 0, 1),
            latency_ms=1000,
            metadata={"key": "value"},
            session_id="session-1",
            error=None,
        )
        
        serialized = original.to_dict()
        restored = TraceRecord.from_dict(serialized)
        
        assert restored.request_id == original.request_id
        assert restored.agent_name == original.agent_name
        assert restored.success == original.success
        assert restored.latency_ms == original.latency_ms
        assert restored.metadata == original.metadata


class TestEvaluationRecord:
    """Tests for EvaluationRecord model."""
    
    def test_create_evaluation_record(self):
        """Test basic evaluation record creation."""
        record = EvaluationRecord(
            request_id="req-123",
            score=0.85,
            passed=True,
            evaluator="critic",
            details={"grounding_score": 0.9},
        )
        
        assert record.request_id == "req-123"
        assert record.score == 0.85
        assert record.passed is True
        assert record.evaluator == "critic"
    
    def test_evaluation_record_immutable(self):
        """Test that evaluation records are frozen (immutable)."""
        record = EvaluationRecord(
            request_id="req-123",
            score=0.85,
            passed=True,
            evaluator="critic",
        )
        
        with pytest.raises(FrozenInstanceError):
            record.score = 0.5  # type: ignore


class TestCostRecord:
    """Tests for CostRecord model."""
    
    def test_create_cost_record(self):
        """Test basic cost record creation."""
        record = CostRecord(
            request_id="req-123",
            model="gpt-4",
            input_tokens=500,
            output_tokens=200,
            total_tokens=700,
            estimated_cost_usd=0.0245,
        )
        
        assert record.request_id == "req-123"
        assert record.model == "gpt-4"
        assert record.total_tokens == 700
        assert record.estimated_cost_usd == 0.0245
    
    def test_cost_record_immutable(self):
        """Test that cost records are frozen (immutable)."""
        record = CostRecord(
            request_id="req-123",
            model="gpt-4",
            input_tokens=500,
            output_tokens=200,
            total_tokens=700,
            estimated_cost_usd=0.0245,
        )
        
        with pytest.raises(FrozenInstanceError):
            record.estimated_cost_usd = 0.0  # type: ignore


class TestPolicyOutcome:
    """Tests for PolicyOutcome model."""
    
    def test_create_policy_outcome(self):
        """Test basic policy outcome creation."""
        record = PolicyOutcome(
            request_id="req-123",
            status="pass",
            violations=tuple(),
            warnings=tuple(["elevated_cost"]),
            checked_rules=3,
        )
        
        assert record.request_id == "req-123"
        assert record.status == "pass"
        assert len(record.violations) == 0
        assert len(record.warnings) == 1
    
    def test_policy_outcome_serialization(self):
        """Test that violations/warnings serialize as lists."""
        record = PolicyOutcome(
            request_id="req-123",
            status="fail",
            violations=tuple(["high_cost", "low_score"]),
            warnings=tuple(["elevated_latency"]),
            checked_rules=3,
        )
        
        serialized = record.to_dict()
        
        # Should be lists, not tuples in serialized form
        assert isinstance(serialized["violations"], list)
        assert isinstance(serialized["warnings"], list)
        assert serialized["violations"] == ["high_cost", "low_score"]


class TestSLARecord:
    """Tests for SLARecord model."""
    
    def test_create_sla_record(self):
        """Test basic SLA record creation."""
        record = SLARecord(
            request_id="req-123",
            tier="premium",
            limits={"max_tokens": 10000, "rate_limit": 100},
        )
        
        assert record.request_id == "req-123"
        assert record.tier == "premium"
        assert record.limits["max_tokens"] == 10000
    
    def test_sla_record_immutable(self):
        """Test that SLA records are frozen (immutable)."""
        record = SLARecord(
            request_id="req-123",
            tier="free",
            limits={},
        )
        
        with pytest.raises(FrozenInstanceError):
            record.tier = "premium"  # type: ignore
