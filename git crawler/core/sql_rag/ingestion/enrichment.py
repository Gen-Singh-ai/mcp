from typing import List

from ..logging_utils import get_logger
from .extractors import extract_tables_columns_ast


logger = get_logger(__name__)


def enrich_chunk_metadata_schema(texts: List[str], metadatas: List[dict]) -> None:
    for idx, text in enumerate(texts):
        metadatas[idx].update(extract_tables_columns_ast(text))
    logger.info("Schema metadata enriched for %s chunks", len(texts))
