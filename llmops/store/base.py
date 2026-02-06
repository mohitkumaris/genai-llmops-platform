"""
Observability Store Interface

Abstract interface for append-only persistence.

DESIGN RULES:
- Append-only: no updates, no deletes
- Immutable records
- Query by time and request_id
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Generic, List, TypeVar

T = TypeVar("T")


class ObservabilityStore(ABC, Generic[T]):
    """
    Abstract base for observability persistence.
    
    CRITICAL: This is an append-only store.
    - No update methods
    - No delete methods
    - Records are immutable once stored
    
    Implementations:
    - InMemoryStore (testing/development)
    - FileStore (JSONL persistence)
    - DatabaseStore (future - Postgres/SQLite)
    """
    
    @abstractmethod
    def append(self, record: T) -> None:
        """
        Append a record to the store.
        
        Args:
            record: The record to append
            
        Note: This is the ONLY mutation operation.
        """
        pass
    
    @abstractmethod
    def query_by_time_range(
        self,
        start: datetime,
        end: datetime,
        limit: int = 100,
    ) -> List[T]:
        """
        Query records within a time range.
        
        Args:
            start: Start of time range (inclusive)
            end: End of time range (inclusive)
            limit: Maximum number of records to return
            
        Returns:
            List of records within the time range
        """
        pass
    
    @abstractmethod
    def query_by_request_id(self, request_id: str) -> List[T]:
        """
        Query all records for a specific request.
        
        Args:
            request_id: The request ID to query
            
        Returns:
            List of records for the request
        """
        pass
    
    @abstractmethod
    def query_by_session_id(self, session_id: str) -> List[T]:
        """
        Query all records for a specific session.
        
        Args:
            session_id: The session ID to query
            
        Returns:
            List of records for the session
        """
        pass
    
    @abstractmethod
    def get_all(self, limit: int = 1000) -> List[T]:
        """
        Get all records (with limit).
        
        Args:
            limit: Maximum number of records to return
            
        Returns:
            List of all records up to limit
        """
        pass
    
    @abstractmethod
    def count(self) -> int:
        """
        Get the total number of records.
        
        Returns:
            Total count of records
        """
        pass
