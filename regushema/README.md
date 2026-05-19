# ReguSchema

**Deterministic Agentic Compliance Parser & Schema Engine**

Upload regulatory PDFs, configure JSON rule schemas, and watch AI agents evaluate compliance in real time — with violations highlighted directly in the rendered PDF via pixel-precise bounding boxes, backed by a cryptographic Proof Matrix for audit-trail defensibility.

---

## Quick Start

```bash
cp .env.example .env
# Add your OPENAI_API_KEY or ANTHROPIC_API_KEY to .env
docker compose up --build
```

Open **http://localhost:80**

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                          Browser (React)                          │
│   Dashboard │ WorkspacePage │ RulebookPage                        │
│   PDFViewer + BBoxOverlay │ ViolationFeed │ ProofMatrixModal       │
└────────────────────────────────┬─────────────────────────────────┘
                                 │ HTTP / SSE
┌────────────────────────────────▼─────────────────────────────────┐
│                          nginx:80                                  │
│    /api/ → backend:8000       /  → frontend:80                    │
└──────────────────┬────────────────────────────────────────────────┘
                   │
┌──────────────────▼────────────────────────────────────────────────┐
│              FastAPI Backend (uvicorn, 2 workers)                  │
│                                                                    │
│  POST /api/documents/upload    → saves PDF, enqueues Celery task  │
│  GET  /api/stream/{id}         → SSE, subscribes Redis pub/sub    │
│  GET  /api/violations/         → filtered violation list          │
│  POST /api/violations/{id}/verify → re-verify HMAC signature     │
│  GET  /api/rulebooks/          → list/CRUD rulebooks              │
└──────────┬──────────────────────────────────┬─────────────────────┘
           │                                  │
┌──────────▼──────────┐            ┌──────────▼──────────────────┐
│  PostgreSQL 16       │            │  Redis 7                     │
│  - documents         │            │  - Celery broker/backend     │
│  - schema_rulebooks  │            │  - eval:{docId} pub/sub      │
│  - violations        │            │  - LLM response cache (1h)   │
│  - proof_matrices    │            └──────────────────────────────┘
└─────────────────────┘
           │
┌──────────▼──────────────────────────────────────────────────────┐
│  Celery Worker (4 concurrency)                                    │
│                                                                   │
│  run_document_evaluation:                                         │
│    1. PDFParser (PyMuPDF) → pages with bounding boxes            │
│    2. HierarchicalChunker → 2048/512/128 token chunks            │
│    3. AgentRunner → for each rule × chunk:                       │
│       - LLMClient (OpenAI/Anthropic) → EvaluationResult         │
│       - find offending_phrase → precise BBox                      │
│       - ProofMatrixService → HMAC-SHA256 proof                   │
│    4. Publish AgentEvents → Redis pub/sub                        │
└──────────────────────────────────────────────────────────────────┘
```

---

## Features

- **PDF Upload** — Drag-and-drop up to 200MB PDFs with upload progress
- **Real-time Streaming** — Violations stream to the UI via SSE as they're detected
- **Pixel-precise Highlights** — Click any violation → PDF auto-scrolls and highlights the exact bounding box with a glow animation
- **Hierarchical Chunking** — Documents chunked at 2048/512/128 tokens with TOC-aware section labeling
- **Dual LLM Support** — OpenAI GPT-4o-mini or Anthropic Claude Haiku (configurable via `LLM_PROVIDER`)
- **LLM Result Caching** — Redis cache (1 hour TTL) prevents redundant LLM calls
- **Proof Matrix** — Every violation gets a cryptographic HMAC-SHA256-v1 proof chain covering document hash, chunk hash, rule snapshot, bbox, and page image hash
- **Proof Verification** — Re-verify any proof signature via UI or API
- **Built-in Rulebooks** — SEC 10-K (12 rules), FINRA Suitability (8 rules), Generic Compliance (6 rules)
- **Monaco Editor** — Full JSON editor with schema validation for custom rulebooks
- **Rulebook Import/Export** — Share rulebooks as JSON files

---

## API Reference

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/documents/upload` | Upload PDF (multipart/form-data) |
| `GET` | `/api/documents/` | List all documents |
| `GET` | `/api/documents/{id}` | Document detail with violation counts |
| `DELETE` | `/api/documents/{id}` | Delete document and all violations |
| `GET` | `/api/stream/{id}` | SSE stream of evaluation events |
| `GET` | `/api/violations/?document_id=&severity=&rule_id=` | Filtered violations |
| `GET` | `/api/violations/{id}` | Violation with proof matrix |
| `GET` | `/api/violations/{id}/proof` | Proof matrix detail |
| `POST` | `/api/violations/{id}/verify` | Re-verify HMAC signature |
| `GET` | `/api/rulebooks/` | List rulebooks |
| `POST` | `/api/rulebooks/` | Create rulebook |
| `GET` | `/api/rulebooks/{id}` | Rulebook with rules |
| `PUT` | `/api/rulebooks/{id}` | Update rulebook (bumps version) |
| `DELETE` | `/api/rulebooks/{id}` | Delete rulebook |
| `GET` | `/api/rulebooks/{id}/export` | Download rulebook JSON |
| `POST` | `/api/rulebooks/import` | Import rulebook from JSON file |
| `GET` | `/api/health` | Health check (DB + Redis status) |
| `GET` | `/api/docs` | Swagger UI |

---

## How the Proof Matrix Works

Every detected violation produces a `ProofMatrix` record. The chain:

```
document_hash      = SHA256(raw PDF bytes)
chunk_hash         = SHA256(violation.raw_text)
rule_snapshot_hash = SHA256(JSON.stringify(rule, sorted))
bbox_snapshot_hash = SHA256(JSON.stringify(bbox, sorted))
page_snapshot_hash = SHA256(rendered page PNG at DPI=150)

composite_parts = join("|",
  document_hash, chunk_hash,
  rule_snapshot_hash, bbox_snapshot_hash,
  page_snapshot_hash
)
composite_hash = SHA256(composite_parts)

nonce     = CSPRNG(32 bytes)
signature = HMAC-SHA256(PROOF_MATRIX_SECRET, composite_hash + nonce)
```

**Verification** re-derives the full chain and uses `hmac.compare_digest` for timing-safe comparison.

The `PROOF_MATRIX_SECRET` in `.env` is the signing key — keep it safe and rotate it periodically.

---

## Adding Custom Rules

Rules are JSON objects in a `SchemaRulebook`. Required fields:

```json
{
  "id": "MY-001",
  "name": "My Custom Rule",
  "description": "What this rule checks",
  "severity": "high",
  "rule_type": "must_contain",
  "detection_prompt": "Your natural-language detection instruction for the LLM",
  "applies_to_sections": ["*"],
  "auto_remediation_hint": "How to fix this violation",
  "tags": ["custom"]
}
```

**`severity`**: `critical | high | medium | low | info`

**`rule_type`**: `must_contain | must_not_contain | format_check | cross_reference | completeness`

**`applies_to_sections`**: Array of section name substrings to match from the document TOC, or `["*"]` for all sections.

**`detection_prompt`**: The instruction injected into the LLM evaluation. Be specific — describe exactly what constitutes a violation.

---

## Running Tests

```bash
# Backend tests
docker compose exec backend pytest --cov=app --cov-report=term-missing

# Frontend tests
docker compose exec frontend npm test
```

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `POSTGRES_PASSWORD` | Yes | PostgreSQL password |
| `DATABASE_URL` | Yes | Full async PostgreSQL URL |
| `REDIS_URL` | Yes | Redis connection URL |
| `OPENAI_API_KEY` | Conditional | Required if `LLM_PROVIDER=openai` |
| `ANTHROPIC_API_KEY` | Conditional | Required if `LLM_PROVIDER=anthropic` |
| `LLM_PROVIDER` | No | `openai` (default) or `anthropic` |
| `PROOF_MATRIX_SECRET` | Yes | Secret key for HMAC signing |
| `UPLOAD_DIR` | No | PDF storage path (default: `/app/uploads`) |
| `MAX_PDF_SIZE_MB` | No | Max upload size (default: 200) |
| `CORS_ORIGINS` | No | Comma-separated allowed origins |
