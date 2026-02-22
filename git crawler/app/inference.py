from typing import Any

from .config import get_pipeline, get_pipeline_lock
from .tools import run_retrieval_tool


def ask_query(query: str) -> dict[str, Any]:
    pipeline = get_pipeline()
    with get_pipeline_lock():
        if pipeline.retriever is None:
            pipeline.initialize()
        return pipeline.ask(query.strip())


def retrieve_query(query: str) -> dict[str, Any]:
    return run_retrieval_tool(query)
