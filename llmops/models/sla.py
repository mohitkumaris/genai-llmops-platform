"""
SLA Record Model

Immutable record of SLA classification.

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
    """Generate a unique SLA ID."""
    return str(uuid.uuid4())


@dataclass(frozen=True)
class SLARecord:
    """
    Immutable SLA classification record.
    
    Captures the SLA tier assigned to a request.
    Tier can be: "free", "standard", "premium", etc.
    """
    
    request_id: str
    tier: str  # "free" | "standard" | "premium"
    limits: Dict[str, Any] = field(default_factory=dict)
    session_id: Optional[str] = None
    sla_id: str = field(default_factory=_generate_id)
    ingested_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for storage/API response."""
        return {
            "sla_id": self.sla_id,
            "request_id": self.request_id,
            "session_id": self.session_id,
            "tier": self.tier,
            "limits": self.limits,
            "ingested_at": self.ingested_at.isoformat(),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SLARecord":
        """Deserialize from dictionary."""
        return cls(
            sla_id=data.get("sla_id", _generate_id()),
            request_id=data["request_id"],
            session_id=data.get("session_id"),
            tier=data["tier"],
            limits=data.get("limits", {}),
            ingested_at=datetime.fromisoformat(data["ingested_at"]) if "ingested_at" in data else datetime.now(),
        )
