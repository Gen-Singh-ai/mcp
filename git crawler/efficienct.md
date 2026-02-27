# Efficiency Upgrade Report

Date: 2026-02-27

## Goal
Enable async, multi-threading, and multi-processing where safe and beneficial, while keeping existing API contracts unchanged.

## What changed

### 1) Async API endpoints (non-blocking FastAPI event loop)
- Converted `/refresh`, `/ask`, `/retrieve`, `/tools/execute` to `async def`.
- Offloaded blocking pipeline work using `await asyncio.to_thread(...)`.
- Preserved lock-based thread safety for singleton pipeline state.

**Before (sync endpoint):**
```python
@app.post("/ask")
def ask(request: QueryRequest) -> dict[str, Any]:
    pipeline = _get_pipeline()
    with _pipeline_lock:
        if pipeline.retriever is None:
            pipeline.initialize()
        response = pipeline.ask(request.query.strip())
    return {"status": "success", "data": response}
```

**After (async endpoint with thread offload):**
```python
@app.post("/ask")
async def ask(request: QueryRequest) -> dict[str, Any]:
    pipeline = _get_pipeline()

    def _do_ask() -> dict[str, Any]:
        with _pipeline_lock:
            if pipeline.retriever is None:
                pipeline.initialize()
            return pipeline.ask(request.query.strip())

    response = await asyncio.to_thread(_do_ask)
    return {"status": "success", "data": response}
```

---

### 2) Multi-threaded local file ingestion
- Local fallback loading now reads files in parallel using `ThreadPoolExecutor`.
- This targets I/O-bound file reads.

**Before:**
```python
docs = []
for file_path in data_root.rglob(f"*{self.config.file_extension}"):
    text = file_path.read_text(encoding="utf-8")
    docs.append(Document(page_content=text, metadata={...}))
self.documents = docs
```

**After:**
```python
files = list(data_root.rglob(f"*{self.config.file_extension}"))
with ThreadPoolExecutor(max_workers=max_workers) as executor:
    self.documents = list(
        executor.map(
            lambda file_path: _read_local_document(file_path, self.config.repo, self.config.branch),
            files,
        )
    )
```

---

### 3) Parallel document preparation (thread pool)
- Metadata enrichment + header stripping now parallelized for larger document sets.

**Before:**
```python
self.enriched_documents = [enrich_basic_metadata(doc, self.config.repo) for doc in self.documents]
self.enriched_documents = [strip_top_header(doc) for doc in self.enriched_documents]
```

**After:**
```python
with ThreadPoolExecutor(max_workers=max_workers) as executor:
    self.enriched_documents = list(
        executor.map(lambda doc: _prepare_single_document(doc, self.config.repo), self.documents)
    )
```

---

### 4) Multi-processing for CPU-heavy stages (with smart thresholds)
- `chunk_documents()` can fan out per-document chunking via `ProcessPoolExecutor`.
- `enrich_chunk_metadata_schema()` can fan out SQL AST extraction via `ProcessPoolExecutor`.
- Added guardrails so process pools activate only on large workloads (to avoid overhead on small datasets).

**Before (chunking):**
```python
all_chunks = []
for doc in self.enriched_documents:
    all_chunks.extend(dynamic_sql_chunker(doc, ...))
```

**After (chunking):**
```python
if len(payloads) < max(1, int(self.config.chunk_parallel_min_docs)):
    chunk_groups = [_chunk_single_document(payload) for payload in payloads]
else:
    with ProcessPoolExecutor(max_workers=worker_count) as executor:
        chunk_groups = list(executor.map(_chunk_single_document, payloads, chunksize=2))
```

**Before (schema metadata):**
```python
for idx, text in enumerate(texts):
    metadatas[idx].update(extract_tables_columns_ast(text))
```

**After (schema metadata):**
```python
if len(texts) < max(1, int(min_chunks_for_parallel)):
    extracted = [extract_tables_columns_ast(text) for text in texts]
else:
    with ProcessPoolExecutor(max_workers=max(1, int(worker_count))) as executor:
        extracted = list(executor.map(extract_tables_columns_ast, texts, chunksize=8))
```

---

### 5) Async pipeline API additions
Added async wrappers while preserving existing sync methods:
- `ask_async()`
- `retrieve_async()`
- `refresh_ingestion_and_store_embeddings_async()`

These call sync methods through `asyncio.to_thread(...)` for compatibility.

---

## New tunable config knobs
Added in `configs/pipeline.yaml` and `PipelineConfig`:
- `io_max_workers`
- `chunk_process_workers`
- `schema_process_workers`
- `chunk_parallel_min_docs`
- `schema_parallel_min_chunks`

## Impact and efficiency

### Compile/syntax validation
- `python -m compileall core api scripts app` passed.

### Measured local preprocessing benchmark (your current dataset)
Dataset observed: 27 files, 30 chunks.

- Sequential baseline total: **0.113s**
- Current implementation total: **0.097s**
- Relative improvement: **~14.2% faster** for this run

Breakdown:
- Load: 0.014s -> 0.009s
- Prepare: 0.001s -> 0.005s
- Chunk: 0.001s -> 0.003s
- Schema: 0.097s -> 0.080s

### Important note
- On very small datasets, multiprocessing can be slower due to process startup cost.
- The new threshold controls (`chunk_parallel_min_docs`, `schema_parallel_min_chunks`) prevent that regression and only enable process fan-out when workload size is large enough.

## Files changed
- `api/app.py`
- `core/sql_rag/pipeline.py`
- `core/sql_rag/ingestion/enrichment.py`
- `core/sql_rag/config.py`
- `configs/pipeline.yaml`
- `efficienct.md`
