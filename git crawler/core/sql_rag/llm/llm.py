import json
import re
from typing import List, Sequence, Tuple

import ollama

from ..logging_utils import get_logger
from .models import Entities


logger = get_logger(__name__)


def ollama_llm(prompt: str, model: str = "llama3", temperature: float = 0.0) -> str:
    logger.debug("Calling Ollama model for text generation: %s", model)
    response = ollama.chat(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": temperature},
    )
    return response["message"]["content"]


def extract_entities_llm(query: str, model: str = "llama3") -> Entities:
    prompt = f"""
You are a data warehouse query understanding engine.

Extract structured entities from the user query.

Return ONLY valid JSON between <json> and </json>.

<json>
{{
  "tables": [],
  "columns": [],
  "metrics": [],
  "filters": [],
  "time_range": null,
  "intent": "lookup | aggregation | comparison | trend | unknown"
}}
</json>

User query:
"{query}"
"""

    raw = ollama_llm(prompt, model=model, temperature=0)
    match = re.search(r"<json>(.*?)</json>", raw, re.S)
    if not match:
        logger.warning("Entity extraction returned no JSON block")
        return Entities([], [], [], [], None, "unknown")

    try:
        payload = json.loads(match.group(1))
    except json.JSONDecodeError:
        logger.warning("Entity extraction returned invalid JSON")
        return Entities([], [], [], [], None, "unknown")

    return Entities(
        tables=payload.get("tables", []) or [],
        columns=payload.get("columns", []) or [],
        metrics=payload.get("metrics", []) or [],
        filters=payload.get("filters", []) or [],
        time_range=payload.get("time_range"),
        intent=payload.get("intent", "unknown"),
    )


def build_context(hits: Sequence[Tuple[int, float]], texts: List[str], metadatas: List[dict], max_tokens: int) -> str:
    context_parts = []
    token_count = 0

    for idx, _ in hits:
        chunk_text = texts[idx].strip()
        token_count += len(chunk_text) // 4
        if token_count > max_tokens:
            break
        md = metadatas[idx]
        context_parts.append(f"[source: {md.get('filename')} | chunk: {md.get('chunk_id')}]\n{chunk_text}\n")

    return "\n".join(context_parts)


def generate_answer_ollama(
    query: str,
    hits: Sequence[Tuple[int, float]],
    texts: List[str],
    metadatas: List[dict],
    model: str = "llama3",
    max_context_tokens: int = 1500,
    max_new_tokens: int = 300,
) -> str:
    context = build_context(hits, texts, metadatas, max_tokens=max_context_tokens)
    logger.info("Generating answer with %s retrieved hits", len(hits))
    prompt = f"""
You are a SQL/HQL query assistant. Use ONLY the context below to answer the user's question.

CONTEXT:
{context}

QUESTION:
{query}

Answer concisely and clearly.
"""
    response = ollama.chat(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0.0, "max_new_tokens": max_new_tokens},
    )
    return response["message"]["content"].strip()
