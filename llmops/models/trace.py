"""
Trace Record Model

Immutable record of execution traces ingested from orchestrator.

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
    """Generate a unique trace ID."""
    return str(uuid.uuid4())


@dataclass(frozen=True)
class TraceRecord:
    """
    Immutable trace record for persistence.
    
    Captures the full lifecycle of a single request execution.
    Ingested from orchestrator's ExecutionTrace.
    """
    
    request_id: str
    agent_name: str
    success: bool
    started_at: datetime
    finished_at: datetime
    latency_ms: int
    metadata: Dict[str, Any] = field(default_factory=dict)
    session_id: Optional[str] = None
    error: Optional[str] = None
    trace_id: str = field(default_factory=_generate_id)
    ingested_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for storage/API response."""
        return {
            "trace_id": self.trace_id,
            "request_id": self.request_id,
            "session_id": self.session_id,
            "agent_name": self.agent_name,
            "success": self.success,
            "started_at": self.started_at.isoformat(),
            "finished_at": self.finished_at.isoformat(),
            "latency_ms": self.latency_ms,
            "metadata": self.metadata,
            "error": self.error,
            "ingested_at": self.ingested_at.isoformat(),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TraceRecord":
        """Deserialize from dictionary."""
        return cls(
            trace_id=data.get("trace_id", _generate_id()),
            request_id=data["request_id"],
            session_id=data.get("session_id"),
            agent_name=data["agent_name"],
            success=data["success"],
            started_at=datetime.fromisoformat(data["started_at"]),
            finished_at=datetime.fromisoformat(data["finished_at"]),
            latency_ms=data["latency_ms"],
            metadata=data.get("metadata", {}),
            error=data.get("error"),
            ingested_at=datetime.fromisoformat(data["ingested_at"]) if "ingested_at" in data else datetime.now(),
        )
