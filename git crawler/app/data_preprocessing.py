from typing import Any

from .config import get_pipeline, get_pipeline_lock


def refresh_ingestion() -> dict[str, Any]:
    pipeline = get_pipeline()
    with get_pipeline_lock():
        return pipeline.refresh_ingestion_and_store_embeddings()
