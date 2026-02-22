from typing import List, Sequence, Tuple

from sentence_transformers import CrossEncoder


def cross_encoder_rerank(
    query: str,
    candidate_hits: Sequence[Tuple[int, float]],
    texts: List[str],
    reranker: CrossEncoder,
    top_k: int,
) -> List[Tuple[int, float]]:
    indices = [idx for idx, _ in candidate_hits]
    if not indices:
        return []

    pairs = [[query, texts[idx]] for idx in indices]
    scores = reranker.predict(pairs)
    ranked = sorted(zip(indices, scores), key=lambda item: float(item[1]), reverse=True)
    return [(idx, float(score)) for idx, score in ranked[:top_k]]
