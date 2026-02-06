"""
Pytest configuration and fixtures for API tests.
"""

import pytest
from httpx import AsyncClient, ASGITransport

from app.api.main import app
from llmops.store.memory import (
    create_trace_store,
    create_evaluation_store,
    create_cost_store,
    create_policy_store,
    create_sla_store,
)
from app.api import ingest, query
from llmops.analytics import summaries


@pytest.fixture(autouse=True)
def setup_stores():
    """Initialize stores before each test."""
    # Create fresh stores for each test
    trace_store = create_trace_store()
    evaluation_store = create_evaluation_store()
    cost_store = create_cost_store()
    policy_store = create_policy_store()
    sla_store = create_sla_store()
    
    # Inject into API modules
    ingest.init_stores(
        trace_store=trace_store,
        evaluation_store=evaluation_store,
        cost_store=cost_store,
        policy_store=policy_store,
        sla_store=sla_store,
    )
    query.init_stores(
        trace_store=trace_store,
        evaluation_store=evaluation_store,
        cost_store=cost_store,
        policy_store=policy_store,
        sla_store=sla_store,
    )
    summaries.init_stores(
        trace_store=trace_store,
        evaluation_store=evaluation_store,
        cost_store=cost_store,
        policy_store=policy_store,
        sla_store=sla_store,
    )
    
    yield
    
    # Cleanup: reset store references
    ingest._trace_store = None
    ingest._evaluation_store = None
    ingest._cost_store = None
    ingest._policy_store = None
    ingest._sla_store = None
    
    query._trace_store = None
    query._evaluation_store = None
    query._cost_store = None
    query._policy_store = None
    query._sla_store = None
    
    summaries._trace_store = None
    summaries._evaluation_store = None
    summaries._cost_store = None
    summaries._policy_store = None
    summaries._sla_store = None


@pytest.fixture
async def client():
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
