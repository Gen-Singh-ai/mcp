from typing import List, Sequence, Tuple

from sentence_transformers import SentenceTransformer


def faiss_rerank(
    query: str,
    candidate_indices: Sequence[int],
    embedder: SentenceTransformer,
    embeddings,
    top_n: int,
) -> List[Tuple[int, float]]:
    if not candidate_indices:
        return []

    q_emb = embedder.encode([query], normalize_embeddings=True).astype("float32")
    candidate_embeddings = embeddings[list(candidate_indices)]
    scores = (candidate_embeddings @ q_emb.T).flatten()

    ranked = sorted(zip(candidate_indices, scores), key=lambda item: float(item[1]), reverse=True)
    return [(idx, float(score)) for idx, score in ranked[:top_n]]
