# LangGraph Migration Summary

## Scope
This migration converts the core SQL RAG orchestration from imperative method chaining to LangGraph state-machine execution while keeping existing API contracts unchanged.

## Files Changed
- `core/sql_rag/pipeline.py`
- `requirement.txt`
- `README.md`
- `api/app.py`

## What Changed

### 1) Core pipeline orchestration moved to LangGraph
In `core/sql_rag/pipeline.py`, the `SQLRAGPipeline` class now builds and uses compiled LangGraph workflows:

- Initialization graph (`_init_graph`)
  - `load_documents` -> `prepare_documents` -> `chunk_documents` -> `build_indexes`
- Retrieval graph (`_retrieve_graph`)
  - `prepare_query` -> `retrieve_hits` -> `format_retrieve_results`
- Ask graph (`_ask_graph`)
  - `prepare_query` -> `retrieve_hits` -> `generate_answer` -> `format_ask_results`

### 2) Public interfaces preserved
The following methods keep the same external behavior and return structure:

- `initialize()`
- `retrieve(query: str) -> dict`
- `ask(query: str) -> dict`
- `refresh_ingestion_and_store_embeddings() -> dict`

This ensures FastAPI endpoints and Streamlit/UI integrations continue to work without API-level changes.

### 3) LangGraph state types added
Typed state models were introduced:

- `_InitState`
- `_RetrieveState`
- `_AskState`

These define the data passed across LangGraph nodes and keep graph transitions explicit.

### 4) Dependency update
`langgraph` was added to `requirement.txt`.

### 5) README update
README now explicitly states that orchestration uses LangGraph.

### 6) Runtime hardening for API testing and non-interactive execution
To support end-to-end API testing without interactive prompts and avoid duplicate initialization work:

- `core/sql_rag/pipeline.py`
  - Removed interactive `getpass(...)` token prompt behavior.
  - Added local fallback ingestion from `data/**/*.hql` when no GitHub token is configured.
- `api/app.py`
  - Updated `/retrieve` endpoint to reuse the same API singleton pipeline (`_get_pipeline`) instead of a separate app-level singleton.

These changes keep endpoint contracts unchanged while making runtime behavior deterministic in local/dev environments.

## Why This Design
- Keeps migration focused on orchestration only (no unnecessary changes to ingestion/retrieval/LLM internals).
- Preserves existing method contracts to avoid downstream breakage.
- Makes workflow steps explicit and extensible for future multi-agent routing.

## Validation Performed
- Structural validation by importing and compiling LangGraph flows in the pipeline module.
- Syntax/compile checks on modified Python modules.
- End-to-end API smoke checks:
  - `GET /health` returned `200`.
  - `POST /refresh` completed successfully with local ingestion fallback and saved embedding artifacts.
  - `POST /retrieve` returned `200` with ranked hits after initialization.
  - `POST /ask` reached retrieval + LLM generation flow (Ollama chat requests logged with HTTP 200).

## Notes
- Runtime behavior still depends on existing external services/resources (GitHub access token, embedding models, and Ollama model availability).
- If `langgraph` is not installed in the active environment, install dependencies from `requirement.txt`.
