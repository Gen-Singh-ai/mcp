from typing import List, Tuple
import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import CrossEncoder, SentenceTransformer

from ..llm import extract_entities_llm
from ..logging_utils import get_logger
from .bm25 import bm25_candidates
from .cross_encoder import cross_encoder_rerank
from .faiss_rerank import faiss_rerank
from .filters import schema_filter_candidates


logger = get_logger(__name__)


class HybridRetriever:
    def __init__(
        self,
        texts: List[str],
        metadatas: List[dict],
        table_to_chunks: dict,
        column_to_chunks: dict,
        embedding_model: str,
        cross_encoder_model: str,
    ) -> None:
        self.texts = texts
        self.metadatas = metadatas
        self.table_to_chunks = table_to_chunks
        self.column_to_chunks = column_to_chunks

        self.embedder = SentenceTransformer(embedding_model)
        self.embeddings = self.embedder.encode(
            self.texts,
            batch_size=32,
            show_progress_bar=True,
            normalize_embeddings=True,
        ).astype("float32")

        self.faiss_index = faiss.IndexFlatIP(self.embeddings.shape[1])
        self.faiss_index.add(self.embeddings)
        self.reranker = CrossEncoder(cross_encoder_model)
        logger.info("Retriever initialized with %s chunks", len(self.texts))

    def search(
        self,
        query: str,
        entity_model: str,
        k_bm25: int = 20,
        k_faiss: int = 6,
        k_cross: int = 5,
    ) -> List[Tuple[int, float]]:
        query = query.strip()
        entities = extract_entities_llm(query, model=entity_model)
        logger.info("Retrieval started for query: %s", query)

        candidates = schema_filter_candidates(
            tables=entities.tables,
            columns=entities.columns,
            table_to_chunks=self.table_to_chunks,
            column_to_chunks=self.column_to_chunks,
        )

        if not candidates:
            logger.info("No schema candidates matched; using full corpus")
            candidates = list(range(len(self.texts)))

        bm25_top = bm25_candidates(self.texts, query, candidates, k_bm25=k_bm25)
        faiss_hits = faiss_rerank(
            query=query,
            candidate_indices=bm25_top,
            embedder=self.embedder,
            embeddings=self.embeddings,
            top_n=k_faiss,
        )
        final_hits = cross_encoder_rerank(
            query=query,
            candidate_hits=faiss_hits,
            texts=self.texts,
            reranker=self.reranker,
            top_k=k_cross,
        )

        logger.info("Retrieval complete. BM25=%s FAISS=%s FINAL=%s", len(bm25_top), len(faiss_hits), len(final_hits))
        return final_hits

    def save_artifacts(self, artifacts_dir: str) -> dict:
        artifact_path = Path(artifacts_dir)
        artifact_path.mkdir(parents=True, exist_ok=True)

        embeddings_file = artifact_path / "embeddings.npy"
        faiss_file = artifact_path / "faiss.index"
        chunks_file = artifact_path / "chunks.json"

        np.save(embeddings_file, self.embeddings)
        faiss.write_index(self.faiss_index, str(faiss_file))

        with chunks_file.open("w", encoding="utf-8") as fp:
            json.dump(
                {
                    "texts": self.texts,
                    "metadatas": self.metadatas,
                },
                fp,
                ensure_ascii=False,
                indent=2,
                default=str,
            )

        logger.info("Saved embedding artifacts to %s", artifact_path)
        return {
            "artifacts_dir": str(artifact_path),
            "embeddings_file": str(embeddings_file),
            "faiss_file": str(faiss_file),
            "chunks_file": str(chunks_file),
            "chunk_count": len(self.texts),
        }
