from concurrent.futures import ProcessPoolExecutor
from typing import List

from ..logging_utils import get_logger
from .extractors import extract_tables_columns_ast


logger = get_logger(__name__)


def enrich_chunk_metadata_schema(
    texts: List[str],
    metadatas: List[dict],
    max_workers: int | None = None,
    min_chunks_for_parallel: int = 200,
) -> None:
    if not texts:
        logger.info("Schema metadata enriched for 0 chunks")
        return

    if len(texts) < max(1, int(min_chunks_for_parallel)):
        extracted = [extract_tables_columns_ast(text) for text in texts]
    else:
        worker_count = max_workers
        if worker_count is None:
            worker_count = 1
            try:
                import os

                worker_count = max(1, (os.cpu_count() or 2) - 1)
            except Exception:
                worker_count = 1

        with ProcessPoolExecutor(max_workers=max(1, int(worker_count))) as executor:
            extracted = list(executor.map(extract_tables_columns_ast, texts, chunksize=8))

    for idx, extracted_schema in enumerate(extracted):
        metadatas[idx].update(extracted_schema)
    logger.info("Schema metadata enriched for %s chunks", len(texts))
