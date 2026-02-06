"""
Tests for storage layer.

Verifies:
- Append-only behavior
- Time range queries
- Request/session ID queries
- No update/delete operations exist
"""

import pytest
from datetime import datetime, timedelta
import tempfile
from pathlib import Path

from llmops.models.trace import TraceRecord
from llmops.store.memory import InMemoryStore, create_trace_store
from llmops.store.file import FileStore, create_trace_file_store


class TestInMemoryStore:
    """Tests for InMemoryStore."""
    
    def test_append_and_count(self):
        """Test appending records and counting."""
        store = create_trace_store()
        
        assert store.count() == 0
        
        record = TraceRecord(
            request_id="req-1",
            agent_name="general",
            success=True,
            started_at=datetime.now(),
            finished_at=datetime.now(),
            latency_ms=100,
        )
        store.append(record)
        
        assert store.count() == 1
    
    def test_query_by_request_id(self):
        """Test querying by request ID."""
        store = create_trace_store()
        
        # Add multiple records with different request IDs
        for i in range(5):
            record = TraceRecord(
                request_id=f"req-{i % 2}",  # Will have 3 with req-0, 2 with req-1
                agent_name="general",
                success=True,
                started_at=datetime.now(),
                finished_at=datetime.now(),
                latency_ms=100,
            )
            store.append(record)
        
        results = store.query_by_request_id("req-0")
        assert len(results) == 3
        
        results = store.query_by_request_id("req-1")
        assert len(results) == 2
        
        results = store.query_by_request_id("req-999")
        assert len(results) == 0
    
    def test_query_by_session_id(self):
        """Test querying by session ID."""
        store = create_trace_store()
        
        # Add records with session IDs
        for i in range(3):
            record = TraceRecord(
                request_id=f"req-{i}",
                agent_name="general",
                success=True,
                started_at=datetime.now(),
                finished_at=datetime.now(),
                latency_ms=100,
                session_id="session-A",
            )
            store.append(record)
        
        # Add record without session ID
        record = TraceRecord(
            request_id="req-4",
            agent_name="general",
            success=True,
            started_at=datetime.now(),
            finished_at=datetime.now(),
            latency_ms=100,
            session_id=None,
        )
        store.append(record)
        
        results = store.query_by_session_id("session-A")
        assert len(results) == 3
    
    def test_query_by_time_range(self):
        """Test querying by time range."""
        store = create_trace_store()
        
        base_time = datetime.now()
        
        # Add records at different times
        for i in range(5):
            # Simulate different ingestion times by creating records
            # with different ingested_at values
            record = TraceRecord(
                request_id=f"req-{i}",
                agent_name="general",
                success=True,
                started_at=base_time,
                finished_at=base_time,
                latency_ms=100,
            )
            store.append(record)
        
        # Query all records (they should all be within a small time window)
        results = store.query_by_time_range(
            start=base_time - timedelta(minutes=1),
            end=datetime.now() + timedelta(minutes=1),
        )
        assert len(results) == 5
    
    def test_get_all_with_limit(self):
        """Test get_all respects limit."""
        store = create_trace_store()
        
        for i in range(10):
            record = TraceRecord(
                request_id=f"req-{i}",
                agent_name="general",
                success=True,
                started_at=datetime.now(),
                finished_at=datetime.now(),
                latency_ms=100,
            )
            store.append(record)
        
        results = store.get_all(limit=5)
        assert len(results) == 5
        
        results = store.get_all(limit=100)
        assert len(results) == 10
    
    def test_no_update_or_delete_methods(self):
        """Verify store has no update or delete methods (append-only)."""
        store = create_trace_store()
        
        # These methods should NOT exist
        assert not hasattr(store, "update")
        assert not hasattr(store, "delete")
        assert not hasattr(store, "remove")
        assert not hasattr(store, "clear")


class TestFileStore:
    """Tests for FileStore with JSONL persistence."""
    
    def test_append_and_persist(self):
        """Test that records persist to file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = Path(tmpdir) / "traces.jsonl"
            store = create_trace_file_store(file_path)
            
            record = TraceRecord(
                request_id="req-1",
                agent_name="general",
                success=True,
                started_at=datetime.now(),
                finished_at=datetime.now(),
                latency_ms=100,
            )
            store.append(record)
            
            # File should exist and contain one line
            assert file_path.exists()
            with open(file_path) as f:
                lines = f.readlines()
            assert len(lines) == 1
    
    def test_reload_from_file(self):
        """Test that records can be reloaded from file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = Path(tmpdir) / "traces.jsonl"
            
            # Create store and add records
            store1 = create_trace_file_store(file_path)
            for i in range(3):
                record = TraceRecord(
                    request_id=f"req-{i}",
                    agent_name="general",
                    success=True,
                    started_at=datetime.now(),
                    finished_at=datetime.now(),
                    latency_ms=100,
                )
                store1.append(record)
            
            # Create new store from same file
            store2 = create_trace_file_store(file_path)
            
            # Should load all 3 records
            results = store2.get_all()
            assert len(results) == 3
    
    def test_query_operations(self):
        """Test query operations on file store."""
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = Path(tmpdir) / "traces.jsonl"
            store = create_trace_file_store(file_path)
            
            # Add records
            for i in range(5):
                record = TraceRecord(
                    request_id=f"req-{i % 2}",
                    agent_name="general",
                    success=True,
                    started_at=datetime.now(),
                    finished_at=datetime.now(),
                    latency_ms=100,
                    session_id="session-1",
                )
                store.append(record)
            
            # Test queries
            assert store.count() == 5
            assert len(store.query_by_request_id("req-0")) == 3
            assert len(store.query_by_session_id("session-1")) == 5
