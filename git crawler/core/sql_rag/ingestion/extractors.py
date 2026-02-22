import re
from typing import Dict, List, Set

import sqlglot
from sqlglot import expressions as exp

from ..logging_utils import get_logger


logger = get_logger(__name__)


def extract_tables_columns_regex(sql_text: str) -> Dict[str, List[str]]:
    tables: Set[str] = set()
    columns: Set[str] = set()

    tables.update(re.findall(r"\bfrom\s+([a-zA-Z0-9_.]+)", sql_text, re.I))
    tables.update(re.findall(r"\bjoin\s+([a-zA-Z0-9_.]+)", sql_text, re.I))
    columns.update(re.findall(r"\bselect\s+(.*?)\s+from\b", sql_text, re.I | re.S))

    return {"tables": sorted(tables), "columns": sorted(columns)}


def extract_tables_columns_ast(sql_text: str) -> Dict[str, List[str]]:
    cleaned = re.sub(r"/\*.*?\*/", "", sql_text, flags=re.DOTALL)
    tables: Set[str] = set()
    columns: Set[str] = set()

    try:
        statements = sqlglot.parse(cleaned, read="hive")
        for stmt in statements:
            for table in stmt.find_all(exp.Table):
                if table.name:
                    tables.add(table.name.lower())

            for col in stmt.find_all(exp.Column):
                if col.name:
                    columns.add(col.name.lower())
    except Exception as exc:
        logger.warning("AST schema extraction failed; using regex fallback: %s", exc)
        return extract_tables_columns_regex(cleaned)

    return {"tables": sorted(tables), "columns": sorted(columns)}
