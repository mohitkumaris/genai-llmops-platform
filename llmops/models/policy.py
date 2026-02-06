"""
Policy Outcome Model

Immutable record of policy evaluation outcomes.

DESIGN RULES:
- Frozen dataclass (immutable after creation)
- No business logic
- Pure data container
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid


def _generate_id() -> str:
    """Generate a unique outcome ID."""
    return str(uuid.uuid4())


@dataclass(frozen=True)
class PolicyOutcome:
    """
    Immutable policy evaluation outcome.
    
    Captures the result of policy evaluation for a request.
    Status can be: "pass", "warn", or "fail".
    """
    
    request_id: str
    status: str  # "pass" | "warn" | "fail"
    violations: tuple  # Using tuple for immutability
    warnings: tuple  # Using tuple for immutability
    checked_rules: int
    session_id: Optional[str] = None
    outcome_id: str = field(default_factory=_generate_id)
    ingested_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for storage/API response."""
        return {
            "outcome_id": self.outcome_id,
            "request_id": self.request_id,
            "session_id": self.session_id,
            "status": self.status,
            "violations": list(self.violations),
            "warnings": list(self.warnings),
            "checked_rules": self.checked_rules,
            "ingested_at": self.ingested_at.isoformat(),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PolicyOutcome":
        """Deserialize from dictionary."""
        return cls(
            outcome_id=data.get("outcome_id", _generate_id()),
            request_id=data["request_id"],
            session_id=data.get("session_id"),
            status=data["status"],
            violations=tuple(data.get("violations", [])),
            warnings=tuple(data.get("warnings", [])),
            checked_rules=data["checked_rules"],
            ingested_at=datetime.fromisoformat(data["ingested_at"]) if "ingested_at" in data else datetime.now(),
        )
