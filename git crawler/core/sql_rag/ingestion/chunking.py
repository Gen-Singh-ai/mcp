import re
from typing import List

import sqlglot
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from ..logging_utils import get_logger


logger = get_logger(__name__)


def count_tokens(text: str) -> int:
    return len(text) // 4


def ast_chunker(
    query_text: str,
    doc_metadata: dict,
    fallback_chunk_size: int = 500,
    fallback_chunk_overlap: int = 50,
) -> List[Document]:
    chunks: List[Document] = []
    cleaned = re.sub(r"/\*.*?\*/", "", query_text, flags=re.DOTALL)

    try:
        statements = sqlglot.parse(cleaned, read="hive")
        logger.debug("AST parse success for query chunking")
        for idx, stmt in enumerate(statements):
            chunks.append(
                Document(
                    page_content=stmt.sql(dialect="hive"),
                    metadata={**doc_metadata, "chunk_id": f"ast_{idx}", "chunk_type": "sql_ast_statement"},
                )
            )
    except Exception as exc:
        logger.warning("AST parse failed. Using fallback splitter: %s", exc)
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=fallback_chunk_size,
            chunk_overlap=fallback_chunk_overlap,
            separators=["\n\n", "\n", " "],
        )
        for idx, subchunk in enumerate(splitter.split_text(query_text)):
            chunks.append(
                Document(
                    page_content=subchunk,
                    metadata={**doc_metadata, "chunk_id": f"fallback_{idx}", "chunk_type": "sql_fallback"},
                )
            )

    return chunks


def dynamic_sql_chunker(
    doc: Document,
    min_threshold: int = 1000,
    fallback_chunk_size: int = 500,
    fallback_chunk_overlap: int = 50,
) -> List[Document]:
    queries = re.split(r";\s*\n", doc.page_content)
    all_chunks: List[Document] = []

    for query_idx, query_text in enumerate(queries):
        query_text = query_text.strip()
        if not query_text:
            continue

        tokens = count_tokens(query_text)
        token_threshold = max(min_threshold, tokens // 3)

        if tokens < token_threshold:
            all_chunks.append(
                Document(
                    page_content=query_text,
                    metadata={**doc.metadata, "chunk_id": f"{query_idx}_0", "chunk_type": "sql_full_query"},
                )
            )
            continue

        chunks = ast_chunker(
            query_text,
            doc.metadata,
            fallback_chunk_size=fallback_chunk_size,
            fallback_chunk_overlap=fallback_chunk_overlap,
        )
        for chunk in chunks:
            chunk.metadata["chunk_id"] = f"{query_idx}_{chunk.metadata['chunk_id']}"
        all_chunks.extend(chunks)

    logger.info("Generated %s chunks for file: %s", len(all_chunks), doc.metadata.get("filename"))
    return all_chunks
