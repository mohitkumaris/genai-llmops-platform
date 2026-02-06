"""
LLMOps FastAPI Application

Main entry point for the LLMOps observability platform.

DESIGN RULES:
- Pure delivery mechanism
- No business logic in routes
- Delegates to stores and analytics
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from llmops.config.settings import get_config
from llmops.store.memory import (
    create_trace_store,
    create_evaluation_store,
    create_cost_store,
    create_policy_store,
    create_sla_store,
)
from llmops.store.file import (
    create_trace_file_store,
    create_evaluation_file_store,
    create_cost_file_store,
    create_policy_file_store,
    create_sla_file_store,
)

from app.api import ingest, query
from llmops.analytics import summaries


# Store instances (initialized at startup)
_stores = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize stores on startup."""
    config = get_config()
    
    if config.storage_type == "file":
        data_dir = config.data_dir
        _stores["trace"] = create_trace_file_store(data_dir / "traces.jsonl")
        _stores["evaluation"] = create_evaluation_file_store(data_dir / "evaluations.jsonl")
        _stores["cost"] = create_cost_file_store(data_dir / "costs.jsonl")
        _stores["policy"] = create_policy_file_store(data_dir / "policies.jsonl")
        _stores["sla"] = create_sla_file_store(data_dir / "slas.jsonl")
    else:
        # Default to in-memory
        _stores["trace"] = create_trace_store()
        _stores["evaluation"] = create_evaluation_store()
        _stores["cost"] = create_cost_store()
        _stores["policy"] = create_policy_store()
        _stores["sla"] = create_sla_store()
    
    # Inject stores into API modules
    ingest.init_stores(
        trace_store=_stores["trace"],
        evaluation_store=_stores["evaluation"],
        cost_store=_stores["cost"],
        policy_store=_stores["policy"],
        sla_store=_stores["sla"],
    )
    query.init_stores(
        trace_store=_stores["trace"],
        evaluation_store=_stores["evaluation"],
        cost_store=_stores["cost"],
        policy_store=_stores["policy"],
        sla_store=_stores["sla"],
    )
    summaries.init_stores(
        trace_store=_stores["trace"],
        evaluation_store=_stores["evaluation"],
        cost_store=_stores["cost"],
        policy_store=_stores["policy"],
        sla_store=_stores["sla"],
    )
    
    yield
    
    # Cleanup (if needed)
    _stores.clear()


# Create FastAPI app
app = FastAPI(
    title="LLMOps Platform",
    description="Observability and operations layer for GenAI platform",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(ingest.router)
app.include_router(query.router)
app.include_router(summaries.router)


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "llmops"}


@app.get("/")
async def root():
    """Root endpoint with service info."""
    return {
        "service": "llmops",
        "version": "0.1.0",
        "description": "Observability and operations layer for GenAI platform",
        "endpoints": {
            "ingest": "/ingest/{trace,evaluation,cost,policy,sla}",
            "query": "/query/{traces,evaluations,costs,policies,slas}",
            "health": "/health",
            "docs": "/docs",
        },
    }
