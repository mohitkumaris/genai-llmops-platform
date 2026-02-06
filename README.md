# GenAI LLMOps Platform

**Observability and operations layer for the GenAI platform.**

This service provides visibility, analysis, and insight into GenAI platform operations. It is strictly **READ-ONLY** with respect to execution — it observes first, advises later, and never executes.

## Core Principles

| Principle | Description |
|-----------|-------------|
| **Read-Only** | No request routing, no agent invocation, no LLM calls |
| **Append-Only** | Immutable historical records, no updates or deletes |
| **Push-Based** | Execution systems push data IN; LLMOps never pulls |
| **Observable** | Designed for visibility into GenAI operations |

## Quick Start

### Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -e ".[dev]"
```

### Run the Server

```bash
# Default: in-memory storage
uvicorn app.api.main:app --reload --port 8100

# With file persistence
LLMOPS_STORAGE_TYPE=file LLMOPS_DATA_DIR=./data uvicorn app.api.main:app --reload --port 8100
```

### Run Tests

```bash
pytest tests/ -v
```

## API Endpoints

### Ingestion (POST)

All ingestion endpoints return `201 Created` on success.

| Endpoint | Description |
|----------|-------------|
| `POST /ingest/trace` | Ingest execution trace |
| `POST /ingest/evaluation` | Ingest evaluation result |
| `POST /ingest/cost` | Ingest cost record |
| `POST /ingest/policy` | Ingest policy outcome |
| `POST /ingest/sla` | Ingest SLA classification |

### Query (GET)

| Endpoint | Description |
|----------|-------------|
| `GET /query/traces` | Query traces (filters: request_id, session_id, agent_name, time range) |
| `GET /query/evaluations` | Query evaluations |
| `GET /query/costs` | Query cost records |
| `GET /query/policies` | Query policy outcomes |
| `GET /query/slas` | Query SLA records |

### Analytics Summaries (GET)

| Endpoint | Description |
|----------|-------------|
| `GET /summary/costs` | Aggregated cost summary |
| `GET /summary/policies` | Policy pass/warn/fail counts |
| `GET /summary/evaluations` | Evaluation pass rates and scores |
| `GET /summary/traces` | Success rates and latency percentiles |
| `GET /summary/slas` | SLA tier distribution |

### Health

| Endpoint | Description |
|----------|-------------|
| `GET /health` | Health check |
| `GET /` | Service info |
| `GET /docs` | OpenAPI documentation |

## Example Usage

### Ingest a Trace

```bash
curl -X POST http://localhost:8100/ingest/trace \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "req-123",
    "agent_name": "general",
    "success": true,
    "started_at": "2026-02-06T10:00:00",
    "finished_at": "2026-02-06T10:00:01",
    "metadata": {"model": "gpt-4", "tokens_used": 500}
  }'
```

### Query Traces

```bash
# By request ID
curl "http://localhost:8100/query/traces?request_id=req-123"

# By time range
curl "http://localhost:8100/query/traces?start_time=2026-02-06T00:00:00&end_time=2026-02-07T00:00:00"

# By agent
curl "http://localhost:8100/query/traces?agent_name=general"
```

### Get Cost Summary

```bash
curl http://localhost:8100/summary/costs
```

## Architecture

```
genai-llmops-platform/
├── app/
│   └── api/
│       ├── main.py          # FastAPI application
│       ├── ingest.py        # Ingestion endpoints
│       └── query.py         # Query endpoints
├── llmops/
│   ├── models/              # Domain models (frozen dataclasses)
│   │   ├── trace.py
│   │   ├── evaluation.py
│   │   ├── cost.py
│   │   ├── policy.py
│   │   └── sla.py
│   ├── store/               # Storage layer
│   │   ├── base.py          # Abstract interface
│   │   ├── memory.py        # In-memory store
│   │   └── file.py          # JSONL file store
│   ├── analytics/           # Aggregation and summaries
│   │   ├── aggregator.py
│   │   └── summaries.py
│   └── config/
│       └── settings.py
└── tests/
```

## Integration Model

```
Orchestrator ──────┐
                   │
Memory Service ───►│ LLMOps (this service)
                   │       │
Policy Engine ─────┘       ▼
                     Read-only queries
                           │
                           ▼
                      Frontend
```

**Key invariant**: Execution systems push data INTO LLMOps. LLMOps never calls back.

## Configuration

| Environment Variable | Default | Description |
|---------------------|---------|-------------|
| `LLMOPS_STORAGE_TYPE` | `memory` | Storage backend: `memory` or `file` |
| `LLMOPS_DATA_DIR` | `data` | Directory for JSONL files (when using file storage) |
| `LLMOPS_HOST` | `0.0.0.0` | API host |
| `LLMOPS_PORT` | `8100` | API port |
| `LLMOPS_DEBUG` | `false` | Enable debug mode |

## Design Constraints

### This service will NEVER:
- Route requests
- Invoke agents
- Make LLM calls
- Enforce policies
- Block or throttle requests
- Influence execution in any way

### This service ONLY:
- Ingests data (append-only)
- Stores historical records (immutable)
- Provides read-only queries
- Computes analytics summaries
