from typing import List, Sequence

import numpy as np
from rank_bm25 import BM25Okapi


def bm25_candidates(texts: List[str], query: str, candidate_indices: Sequence[int], k_bm25: int) -> List[int]:
    local_texts = [texts[i] for i in candidate_indices]
    local_tokens = [text.lower().split() for text in local_texts]
    bm25_local = BM25Okapi(local_tokens)

    bm25_scores = bm25_local.get_scores(query.lower().split())
    top_local = np.argsort(bm25_scores)[::-1][:k_bm25]
    return [candidate_indices[i] for i in top_local]
