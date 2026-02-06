"""
File-Based Observability Store

JSONL-based persistent storage implementation.

DESIGN RULES:
- Append-only (JSONL format)
- One file per record type
- No updates, no deletes
"""

import json
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar

from llmops.store.base import ObservabilityStore

T = TypeVar("T")


class FileStore(ObservabilityStore[T]):
    """
    File-based store implementation using JSONL format.
    
    Appends records as JSON lines for simple persistence.
    Reads entire file into memory for queries (suitable for moderate data volumes).
    """
    
    def __init__(
        self,
        file_path: Path,
        to_dict: Callable[[T], Dict[str, Any]],
        from_dict: Callable[[Dict[str, Any]], T],
        get_ingested_at: Callable[[T], datetime],
        get_request_id: Callable[[T], str],
        get_session_id: Callable[[T], Optional[str]],
    ):
        """
        Initialize the file store.
        
        Args:
            file_path: Path to the JSONL file
            to_dict: Function to serialize record to dict
            from_dict: Function to deserialize dict to record
            get_ingested_at: Function to extract ingested_at from record
            get_request_id: Function to extract request_id from record
            get_session_id: Function to extract session_id from record
        """
        self._file_path = file_path
        self._to_dict = to_dict
        self._from_dict = from_dict
        self._get_ingested_at = get_ingested_at
        self._get_request_id = get_request_id
        self._get_session_id = get_session_id
        self._lock = Lock()
        
        # Ensure parent directory exists
        self._file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create file if it doesn't exist
        if not self._file_path.exists():
            self._file_path.touch()
    
    def append(self, record: T) -> None:
        """Append a record to the JSONL file."""
        with self._lock:
            with open(self._file_path, "a") as f:
                json_line = json.dumps(self._to_dict(record))
                f.write(json_line + "\n")
    
    def _load_all(self) -> List[T]:
        """Load all records from file."""
        records = []
        if not self._file_path.exists():
            return records
        
        with open(self._file_path, "r") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        data = json.loads(line)
                        records.append(self._from_dict(data))
                    except json.JSONDecodeError:
                        # Skip malformed lines
                        continue
        return records
    
    def query_by_time_range(
        self,
        start: datetime,
        end: datetime,
        limit: int = 100,
    ) -> List[T]:
        """Query records within a time range."""
        with self._lock:
            records = self._load_all()
            results = [
                r for r in records
                if start <= self._get_ingested_at(r) <= end
            ]
            return results[:limit]
    
    def query_by_request_id(self, request_id: str) -> List[T]:
        """Query all records for a specific request."""
        with self._lock:
            records = self._load_all()
            return [
                r for r in records
                if self._get_request_id(r) == request_id
            ]
    
    def query_by_session_id(self, session_id: str) -> List[T]:
        """Query all records for a specific session."""
        with self._lock:
            records = self._load_all()
            return [
                r for r in records
                if self._get_session_id(r) == session_id
            ]
    
    def get_all(self, limit: int = 1000) -> List[T]:
        """Get all records up to limit."""
        with self._lock:
            records = self._load_all()
            return records[:limit]
    
    def count(self) -> int:
        """Get the total number of records."""
        with self._lock:
            return len(self._load_all())


# Type-specific factory functions

def create_trace_file_store(file_path: Path) -> FileStore:
    """Create a file store for TraceRecords."""
    from llmops.models.trace import TraceRecord
    return FileStore[TraceRecord](
        file_path=file_path,
        to_dict=lambda r: r.to_dict(),
        from_dict=TraceRecord.from_dict,
        get_ingested_at=lambda r: r.ingested_at,
        get_request_id=lambda r: r.request_id,
        get_session_id=lambda r: r.session_id,
    )


def create_evaluation_file_store(file_path: Path) -> FileStore:
    """Create a file store for EvaluationRecords."""
    from llmops.models.evaluation import EvaluationRecord
    return FileStore[EvaluationRecord](
        file_path=file_path,
        to_dict=lambda r: r.to_dict(),
        from_dict=EvaluationRecord.from_dict,
        get_ingested_at=lambda r: r.ingested_at,
        get_request_id=lambda r: r.request_id,
        get_session_id=lambda r: r.session_id,
    )


def create_cost_file_store(file_path: Path) -> FileStore:
    """Create a file store for CostRecords."""
    from llmops.models.cost import CostRecord
    return FileStore[CostRecord](
        file_path=file_path,
        to_dict=lambda r: r.to_dict(),
        from_dict=CostRecord.from_dict,
        get_ingested_at=lambda r: r.ingested_at,
        get_request_id=lambda r: r.request_id,
        get_session_id=lambda r: r.session_id,
    )


def create_policy_file_store(file_path: Path) -> FileStore:
    """Create a file store for PolicyOutcomes."""
    from llmops.models.policy import PolicyOutcome
    return FileStore[PolicyOutcome](
        file_path=file_path,
        to_dict=lambda r: r.to_dict(),
        from_dict=PolicyOutcome.from_dict,
        get_ingested_at=lambda r: r.ingested_at,
        get_request_id=lambda r: r.request_id,
        get_session_id=lambda r: r.session_id,
    )


def create_sla_file_store(file_path: Path) -> FileStore:
    """Create a file store for SLARecords."""
    from llmops.models.sla import SLARecord
    return FileStore[SLARecord](
        file_path=file_path,
        to_dict=lambda r: r.to_dict(),
        from_dict=SLARecord.from_dict,
        get_ingested_at=lambda r: r.ingested_at,
        get_request_id=lambda r: r.request_id,
        get_session_id=lambda r: r.session_id,
    )
