# Git_crawler
RAG system build on top of GIT

Orchestration is implemented with LangGraph in `core/sql_rag/pipeline.py`.

## Modular pipeline

Current structure (case-study style):

- `app/` - application service layer (`main.py`, `inference.py`, `data_preprocessing.py`, `config.py`, `utils.py`)
- `api/` - API compatibility entry (`app.py`)
- `core/` - core pipeline package access layer
- `ui/` - Streamlit frontend
- `scripts/` - run helpers (`run_api.py`, `run_ui.py`, `run_pipeline.py`, `run_all.py`)
- `notebooks/` - notebook and backup scripts
- `saved_models/` - saved embedding/model artifacts
- `tools/debug_archive/` - debug/test archive area
- `data/` - source HQL dataset

Run pipeline:

`python scripts/run_pipeline.py`

Run Streamlit app:

`python scripts/run_ui.py`

Run FastAPI backend:

`python scripts/run_api.py`

## Retrieval tool API (MCP-ready)

You can use the retrieval capability as a standalone tool over HTTP before creating your MCP server.

- Tool catalog endpoint: `GET /tools`
- Tool execution endpoint: `POST /tools/execute`
- Direct retrieval endpoint: `POST /retrieve`

Example execute payload:

```json
{
	"name": "sql_retrieval_tool",
	"arguments": {
		"query": "customer_id in repeat_block"
	}
}
```

Example PowerShell call:

`$body = @{ name = "sql_retrieval_tool"; arguments = @{ query = "customer_id in repeat_block" } } | ConvertTo-Json -Depth 6; Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/tools/execute" -ContentType "application/json" -Body $body`

When you later create your MCP server, map MCP `tools/list` and `tools/call` to these same handlers so no retrieval logic needs to change.

Run both FastAPI + Streamlit together:

`python scripts/run_all.py`

Flow:

- Start FastAPI first.
- Then start Streamlit; Streamlit calls FastAPI `/ask` and `/refresh` endpoints.

Note:

- `notebooks/loader.ipynb` is the notebook backup copy.

Config:

- Runtime config is in `configs/pipeline.yaml`.
- Startup loads this file via `PipelineConfig.from_yaml(...)`.
- Set `github_access_token` in config to avoid interactive token prompt.
- `artifacts_dir` controls where refreshed embeddings/index/chunks are stored (default: `saved_models/embeddings`).
