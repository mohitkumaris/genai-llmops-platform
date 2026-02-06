"""
In-Memory Observability Store

Thread-safe in-memory implementation for testing and development.

DESIGN RULES:
- Append-only (no update/delete)
- Simple list-based storage
- Thread-safe with locks
"""

from datetime import datetime
from threading import Lock
from typing import Any, Callable, Dict, List, Optional, TypeVar

from llmops.store.base import ObservabilityStore

T = TypeVar("T")


class InMemoryStore(ObservabilityStore[T]):
    """
    In-memory store implementation.
    
    Uses a simple list with thread-safe append.
    Suitable for testing and development.
    """
    
    def __init__(
        self,
        get_ingested_at: Callable[[T], datetime],
        get_request_id: Callable[[T], str],
        get_session_id: Callable[[T], Optional[str]],
    ):
        """
        Initialize the in-memory store.
        
        Args:
            get_ingested_at: Function to extract ingested_at from record
            get_request_id: Function to extract request_id from record
            get_session_id: Function to extract session_id from record
        """
        self._records: List[T] = []
        self._lock = Lock()
        self._get_ingested_at = get_ingested_at
        self._get_request_id = get_request_id
        self._get_session_id = get_session_id
    
    def append(self, record: T) -> None:
        """Append a record to the store."""
        with self._lock:
            self._records.append(record)
    
    def query_by_time_range(
        self,
        start: datetime,
        end: datetime,
        limit: int = 100,
    ) -> List[T]:
        """Query records within a time range."""
        with self._lock:
            results = [
                r for r in self._records
                if start <= self._get_ingested_at(r) <= end
            ]
            return results[:limit]
    
    def query_by_request_id(self, request_id: str) -> List[T]:
        """Query all records for a specific request."""
        with self._lock:
            return [
                r for r in self._records
                if self._get_request_id(r) == request_id
            ]
    
    def query_by_session_id(self, session_id: str) -> List[T]:
        """Query all records for a specific session."""
        with self._lock:
            return [
                r for r in self._records
                if self._get_session_id(r) == session_id
            ]
    
    def get_all(self, limit: int = 1000) -> List[T]:
        """Get all records up to limit."""
        with self._lock:
            return self._records[:limit]
    
    def count(self) -> int:
        """Get the total number of records."""
        with self._lock:
            return len(self._records)


# Type-specific factory functions for convenience

def create_trace_store() -> InMemoryStore:
    """Create an in-memory store for TraceRecords."""
    from llmops.models.trace import TraceRecord
    return InMemoryStore[TraceRecord](
        get_ingested_at=lambda r: r.ingested_at,
        get_request_id=lambda r: r.request_id,
        get_session_id=lambda r: r.session_id,
    )


def create_evaluation_store() -> InMemoryStore:
    """Create an in-memory store for EvaluationRecords."""
    from llmops.models.evaluation import EvaluationRecord
    return InMemoryStore[EvaluationRecord](
        get_ingested_at=lambda r: r.ingested_at,
        get_request_id=lambda r: r.request_id,
        get_session_id=lambda r: r.session_id,
    )


def create_cost_store() -> InMemoryStore:
    """Create an in-memory store for CostRecords."""
    from llmops.models.cost import CostRecord
    return InMemoryStore[CostRecord](
        get_ingested_at=lambda r: r.ingested_at,
        get_request_id=lambda r: r.request_id,
        get_session_id=lambda r: r.session_id,
    )


def create_policy_store() -> InMemoryStore:
    """Create an in-memory store for PolicyOutcomes."""
    from llmops.models.policy import PolicyOutcome
    return InMemoryStore[PolicyOutcome](
        get_ingested_at=lambda r: r.ingested_at,
        get_request_id=lambda r: r.request_id,
        get_session_id=lambda r: r.session_id,
    )


def create_sla_store() -> InMemoryStore:
    """Create an in-memory store for SLARecords."""
    from llmops.models.sla import SLARecord
    return InMemoryStore[SLARecord](
        get_ingested_at=lambda r: r.ingested_at,
        get_request_id=lambda r: r.request_id,
        get_session_id=lambda r: r.session_id,
    )
