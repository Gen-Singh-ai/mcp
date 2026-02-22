from typing import Any

from pydantic import BaseModel, Field

from .config import get_pipeline, get_pipeline_lock


class RetrievalToolInput(BaseModel):
    query: str = Field(min_length=1, description="Natural language query for SQL/HQL retrieval")


RETRIEVAL_TOOL_SPEC: dict[str, Any] = {
    "name": "sql_retrieval_tool",
    "description": "Retrieves ranked SQL/HQL chunks and metadata relevant to a user query.",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Natural language query for retrieving relevant SQL/HQL context.",
            }
        },
        "required": ["query"],
    },
}


def run_retrieval_tool(query: str) -> dict[str, Any]:
    pipeline = get_pipeline()
    with get_pipeline_lock():
        if pipeline.retriever is None:
            pipeline.initialize()
        return pipeline.retrieve(query.strip())


def get_tools_catalog() -> list[dict[str, Any]]:
    return [RETRIEVAL_TOOL_SPEC]
