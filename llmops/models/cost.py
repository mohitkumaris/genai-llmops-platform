"""
Cost Record Model

Immutable record of cost metrics ingested from orchestrator.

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
    """Generate a unique cost ID."""
    return str(uuid.uuid4())


@dataclass(frozen=True)
class CostRecord:
    """
    Immutable cost record for persistence.
    
    Captures token usage and estimated costs per request.
    """
    
    request_id: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost_usd: float
    session_id: Optional[str] = None
    agent_name: Optional[str] = None
    cost_id: str = field(default_factory=_generate_id)
    ingested_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for storage/API response."""
        return {
            "cost_id": self.cost_id,
            "request_id": self.request_id,
            "session_id": self.session_id,
            "agent_name": self.agent_name,
            "model": self.model,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "estimated_cost_usd": self.estimated_cost_usd,
            "ingested_at": self.ingested_at.isoformat(),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CostRecord":
        """Deserialize from dictionary."""
        return cls(
            cost_id=data.get("cost_id", _generate_id()),
            request_id=data["request_id"],
            session_id=data.get("session_id"),
            agent_name=data.get("agent_name"),
            model=data["model"],
            input_tokens=data["input_tokens"],
            output_tokens=data["output_tokens"],
            total_tokens=data["total_tokens"],
            estimated_cost_usd=data["estimated_cost_usd"],
            ingested_at=datetime.fromisoformat(data["ingested_at"]) if "ingested_at" in data else datetime.now(),
        )
