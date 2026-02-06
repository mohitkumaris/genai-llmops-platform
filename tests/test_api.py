"""
Tests for API endpoints.

Verifies:
- Ingestion endpoints return 201
- Query endpoints return correct data
- Append-only behavior via API
"""

import pytest
from datetime import datetime
from httpx import AsyncClient

# Note: client fixture is in conftest.py


class TestHealthEndpoint:
    """Tests for health check endpoint."""
    
    @pytest.mark.asyncio
    async def test_health(self, client):
        """Test health endpoint returns healthy status."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "llmops"


class TestIngestEndpoints:
    """Tests for ingestion endpoints."""
    
    @pytest.mark.asyncio
    async def test_ingest_trace(self, client):
        """Test trace ingestion returns 201."""
        payload = {
            "request_id": "test-req-1",
            "agent_name": "general",
            "success": True,
            "started_at": "2026-02-06T10:00:00",
            "finished_at": "2026-02-06T10:00:01",
            "metadata": {"model": "gpt-4"},
        }
        
        response = await client.post("/ingest/trace", json=payload)
        assert response.status_code == 201
        
        data = response.json()
        assert "id" in data
        assert "ingested_at" in data
        assert data["message"] == "Record ingested successfully"
    
    @pytest.mark.asyncio
    async def test_ingest_evaluation(self, client):
        """Test evaluation ingestion returns 201."""
        payload = {
            "request_id": "test-req-1",
            "score": 0.85,
            "passed": True,
            "evaluator": "critic",
            "details": {"grounding_score": 0.9},
        }
        
        response = await client.post("/ingest/evaluation", json=payload)
        assert response.status_code == 201
    
    @pytest.mark.asyncio
    async def test_ingest_cost(self, client):
        """Test cost ingestion returns 201."""
        payload = {
            "request_id": "test-req-1",
            "model": "gpt-4",
            "input_tokens": 500,
            "output_tokens": 200,
            "total_tokens": 700,
            "estimated_cost_usd": 0.0245,
        }
        
        response = await client.post("/ingest/cost", json=payload)
        assert response.status_code == 201
    
    @pytest.mark.asyncio
    async def test_ingest_policy(self, client):
        """Test policy ingestion returns 201."""
        payload = {
            "request_id": "test-req-1",
            "status": "pass",
            "violations": [],
            "warnings": ["elevated_cost"],
            "checked_rules": 3,
        }
        
        response = await client.post("/ingest/policy", json=payload)
        assert response.status_code == 201
    
    @pytest.mark.asyncio
    async def test_ingest_sla(self, client):
        """Test SLA ingestion returns 201."""
        payload = {
            "request_id": "test-req-1",
            "tier": "premium",
            "limits": {"max_tokens": 10000},
        }
        
        response = await client.post("/ingest/sla", json=payload)
        assert response.status_code == 201


class TestQueryEndpoints:
    """Tests for query endpoints."""
    
    @pytest.mark.asyncio
    async def test_query_traces(self, client):
        """Test trace query returns data."""
        # First ingest a trace
        await client.post("/ingest/trace", json={
            "request_id": "query-test-1",
            "agent_name": "general",
            "success": True,
            "started_at": "2026-02-06T10:00:00",
            "finished_at": "2026-02-06T10:00:01",
            "metadata": {},
        })
        
        # Query by request_id
        response = await client.get("/query/traces", params={"request_id": "query-test-1"})
        assert response.status_code == 200
        
        data = response.json()
        assert "meta" in data
        assert "data" in data
        assert data["meta"]["count"] >= 1
    
    @pytest.mark.asyncio
    async def test_query_traces_empty(self, client):
        """Test trace query with no results."""
        response = await client.get("/query/traces", params={"request_id": "nonexistent-id"})
        assert response.status_code == 200
        
        data = response.json()
        assert data["meta"]["count"] == 0
        assert data["data"] == []


class TestSummaryEndpoints:
    """Tests for summary/analytics endpoints."""
    
    @pytest.mark.asyncio
    async def test_cost_summary(self, client):
        """Test cost summary returns aggregated data."""
        # Ingest some cost records
        for i in range(3):
            await client.post("/ingest/cost", json={
                "request_id": f"summary-test-{i}",
                "model": "gpt-4",
                "input_tokens": 100,
                "output_tokens": 50,
                "total_tokens": 150,
                "estimated_cost_usd": 0.01,
            })
        
        response = await client.get("/summary/costs")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_cost_usd" in data
        assert "request_count" in data
        assert data["request_count"] >= 3
    
    @pytest.mark.asyncio
    async def test_policy_summary(self, client):
        """Test policy summary returns aggregated data."""
        response = await client.get("/summary/policies")
        assert response.status_code == 200
        
        data = response.json()
        assert "pass_count" in data
        assert "warn_count" in data
        assert "fail_count" in data
        assert "pass_rate" in data


class TestAppendOnlyBehavior:
    """Tests verifying append-only behavior."""
    
    @pytest.mark.asyncio
    async def test_no_update_endpoint(self, client):
        """Verify there are no PUT/PATCH endpoints for updating records."""
        # Attempt to call PUT on ingest endpoints - should return 405 Method Not Allowed
        response = await client.put("/ingest/trace", json={})
        assert response.status_code == 405
        
        response = await client.patch("/ingest/trace", json={})
        assert response.status_code == 405
    
    @pytest.mark.asyncio
    async def test_no_delete_endpoint(self, client):
        """Verify there are no DELETE endpoints for removing records."""
        response = await client.delete("/ingest/trace")
        assert response.status_code == 405
        
        response = await client.delete("/query/traces")
        assert response.status_code == 405
