from threading import Lock
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from core.sql_rag import PipelineConfig, SQLRAGPipeline
from core.sql_rag.logging_utils import get_logger
from app.tools import RetrievalToolInput, get_tools_catalog


logger = get_logger(__name__)
app = FastAPI(title="Git Crawler API", version="1.0.0")

_pipeline_lock = Lock()
_pipeline: SQLRAGPipeline | None = None


class QueryRequest(BaseModel):
	query: str = Field(min_length=1)


class ToolExecuteRequest(BaseModel):
	name: str = Field(min_length=1)
	arguments: dict[str, Any] = Field(default_factory=dict)


def _get_pipeline() -> SQLRAGPipeline:
	global _pipeline
	with _pipeline_lock:
		if _pipeline is None:
			config = PipelineConfig.from_yaml("configs/pipeline.yaml")
			_pipeline = SQLRAGPipeline(config)
			logger.info("API pipeline instance created")
	return _pipeline


@app.get("/health")
def health() -> dict[str, str]:
	return {"status": "ok"}


@app.post("/refresh")
def refresh() -> dict[str, Any]:
	pipeline = _get_pipeline()
	try:
		with _pipeline_lock:
			info = pipeline.refresh_ingestion_and_store_embeddings()
		return {"status": "success", "data": info}
	except Exception as exc:
		logger.exception("Refresh failed")
		raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/ask")
def ask(request: QueryRequest) -> dict[str, Any]:
	pipeline = _get_pipeline()
	try:
		with _pipeline_lock:
			if pipeline.retriever is None:
				logger.info("Initializing pipeline lazily for /ask")
				pipeline.initialize()
			response = pipeline.ask(request.query.strip())
		return {"status": "success", "data": response}
	except Exception as exc:
		logger.exception("Ask failed")
		raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/retrieve")
def retrieve(request: QueryRequest) -> dict[str, Any]:
	try:
		pipeline = _get_pipeline()
		with _pipeline_lock:
			if pipeline.retriever is None:
				logger.info("Initializing pipeline lazily for /retrieve")
				pipeline.initialize()
			response = pipeline.retrieve(request.query.strip())
		return {"status": "success", "data": response}
	except Exception as exc:
		logger.exception("Retrieve failed")
		raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/tools")
def list_tools() -> dict[str, Any]:
	return {"status": "success", "data": get_tools_catalog()}


@app.post("/tools/execute")
def execute_tool(request: ToolExecuteRequest) -> dict[str, Any]:
	try:
		if request.name != "sql_retrieval_tool":
			raise HTTPException(status_code=404, detail=f"Unknown tool: {request.name}")

		payload = RetrievalToolInput(**request.arguments)
		pipeline = _get_pipeline()
		with _pipeline_lock:
			if pipeline.retriever is None:
				logger.info("Initializing pipeline lazily for /tools/execute")
				pipeline.initialize()
			response = pipeline.retrieve(payload.query.strip())
		return {"status": "success", "data": response}
	except HTTPException:
		raise
	except Exception as exc:
		logger.exception("Tool execution failed")
		raise HTTPException(status_code=500, detail=str(exc)) from exc
