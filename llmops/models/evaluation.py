"""
Evaluation Record Model

Immutable record of evaluation signals ingested from orchestrator.

DESIGN RULES:
- Frozen dataclass (immutable after creation)
- No business logic
- Pure data container
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional
import uuid


def _generate_id() -> str:
    """Generate a unique evaluation ID."""
    return str(uuid.uuid4())


@dataclass(frozen=True)
class EvaluationRecord:
    """
    Immutable evaluation record for persistence.
    
    Captures evaluation signals from LLM judges, critics, etc.
    """
    
    request_id: str
    score: float  # 0.0 to 1.0
    passed: bool
    evaluator: str  # e.g., "critic", "llm_judge", "human"
    details: Dict[str, Any] = field(default_factory=dict)
    session_id: Optional[str] = None
    evaluation_id: str = field(default_factory=_generate_id)
    ingested_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for storage/API response."""
        return {
            "evaluation_id": self.evaluation_id,
            "request_id": self.request_id,
            "session_id": self.session_id,
            "score": self.score,
            "passed": self.passed,
            "evaluator": self.evaluator,
            "details": self.details,
            "ingested_at": self.ingested_at.isoformat(),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EvaluationRecord":
        """Deserialize from dictionary."""
        return cls(
            evaluation_id=data.get("evaluation_id", _generate_id()),
            request_id=data["request_id"],
            session_id=data.get("session_id"),
            score=data["score"],
            passed=data["passed"],
            evaluator=data["evaluator"],
            details=data.get("details", {}),
            ingested_at=datetime.fromisoformat(data["ingested_at"]) if "ingested_at" in data else datetime.now(),
        )
