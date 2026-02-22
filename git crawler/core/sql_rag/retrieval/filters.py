from typing import List, Sequence


def schema_filter_candidates(
    tables: Sequence[str],
    columns: Sequence[str],
    table_to_chunks: dict,
    column_to_chunks: dict,
) -> List[int]:
    candidates = set()
    for table_name in tables:
        candidates |= table_to_chunks.get(table_name.lower(), set())
    for column_name in columns:
        candidates |= column_to_chunks.get(column_name.lower(), set())
    return list(candidates)
