# Nexus AI

Multi-tenant RAG platform (ingestion, hybrid pgvector + full-text retrieval, LangGraph, citations, SSE streaming,
evals, observability). Portfolio project, built step by step.

## Status

| Area | State |
|---|---|
| FastAPI app skeleton, typed config (`pydantic-settings`, secrets masked) | **Implemented** |
| `GET /health` (reports which providers are configured, never keys) | **Implemented** |
| Tests (pytest) + lint/format (ruff), `scripts/check.ps1` | **Implemented** |
| Postgres 16 + pgvector 0.6 (runs in WSL2) | Installed, **not yet used by the app** |
| Database layer, migrations | Planned (Step 1.3) |
| Auth, multi-tenancy | Planned (L2) |
| Ingestion, chunking, embeddings | Planned (L3) |
| Hybrid retrieval, reranking, LangGraph agent, citations | Planned (L4+) |
| Evals and measured metrics | Planned. **No numbers reported yet.** |

Nothing is mocked at this point.

## Run it

```powershell
cd backend
uv sync
cp ../.env.example ../.env   # then fill in keys (never commit .env)
.\..\scripts\dev.ps1         # http://localhost:8000/docs
.\..\scripts\check.ps1       # lint + format + tests
```

Manual requests: `api-requests/*.http` (VS Code REST Client).

## Layout

```
backend/app/api/           HTTP routes only
backend/app/services/      business logic (planned)
backend/app/repositories/  SQL only (planned)
backend/app/config.py      the only place that reads configuration
```
