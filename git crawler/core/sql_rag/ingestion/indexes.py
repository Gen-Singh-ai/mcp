from collections import defaultdict
from typing import Iterable, Tuple

from ..logging_utils import get_logger


logger = get_logger(__name__)


def build_schema_indexes(metadatas: Iterable[dict]) -> Tuple[dict, dict]:
    table_to_chunks = defaultdict(set)
    column_to_chunks = defaultdict(set)

    for idx, md in enumerate(metadatas):
        for table_name in md.get("tables", []):
            table_to_chunks[table_name.lower()].add(idx)
        for column_name in md.get("columns", []):
            column_to_chunks[column_name.lower()].add(idx)

    logger.info("Schema indexes built: tables=%s columns=%s", len(table_to_chunks), len(column_to_chunks))
    return table_to_chunks, column_to_chunks
