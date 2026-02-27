import asyncio
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import Any, List, TypedDict

from langchain_community.document_loaders import GithubFileLoader
from langchain_core.documents import Document
from langgraph.graph import END, START, StateGraph

from .config import PipelineConfig
from .ingestion import build_schema_indexes, dynamic_sql_chunker, enrich_chunk_metadata_schema
from .llm import generate_answer_ollama
from .logging_utils import get_logger
from .metadata import enrich_basic_metadata, strip_top_header
from .retrieval import HybridRetriever


logger = get_logger(__name__)


class _InitState(TypedDict, total=False):
    documents: list
    enriched_documents: list
    chunks: list
    texts: list[str]
    metadatas: list[dict]


class _RetrieveState(TypedDict, total=False):
    query: str
    cleaned_query: str
    hits: list[tuple[int, float]]
    results: list[dict[str, Any]]
    total_hits: int


class _AskState(TypedDict, total=False):
    query: str
    cleaned_query: str
    hits: list[tuple[int, float]]
    answer: str
    results: list[dict[str, Any]]


def _read_local_document(file_path: Path, repo: str, branch: str) -> Document:
    try:
        text = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = file_path.read_text(encoding="latin-1")

    return Document(
        page_content=text,
        metadata={
            "source": str(file_path),
            "file_name": file_path.name,
            "path": str(file_path),
            "repo": repo,
            "branch": branch,
        },
    )


def _prepare_single_document(doc: Document, repo: str) -> Document:
    enriched = enrich_basic_metadata(doc, repo)
    return strip_top_header(enriched)


def _chunk_single_document(payload: tuple[str, dict, int, int, int]) -> list[Document]:
    page_content, metadata, min_threshold, fallback_chunk_size, fallback_chunk_overlap = payload
    source_doc = Document(page_content=page_content, metadata=metadata)
    return dynamic_sql_chunker(
        source_doc,
        min_threshold=min_threshold,
        fallback_chunk_size=fallback_chunk_size,
        fallback_chunk_overlap=fallback_chunk_overlap,
    )


class SQLRAGPipeline:
    def __init__(self, config: PipelineConfig, access_token: str | None = None):
        self.config = config
        token_candidate = access_token if access_token is not None else self.config.github_access_token
        self.access_token = token_candidate.strip() if isinstance(token_candidate, str) else token_candidate
        if self.access_token == "":
            self.access_token = None

        self.documents = []
        self.enriched_documents = []
        self.chunks = []
        self.texts: List[str] = []
        self.metadatas: List[dict] = []
        self.retriever: HybridRetriever | None = None

        self._init_graph = self._build_init_graph()
        self._retrieve_graph = self._build_retrieve_graph()
        self._ask_graph = self._build_ask_graph()

    def _build_init_graph(self):
        graph = StateGraph(_InitState)
        graph.add_node("load_documents", self._node_load_documents)
        graph.add_node("prepare_documents", self._node_prepare_documents)
        graph.add_node("chunk_documents", self._node_chunk_documents)
        graph.add_node("build_indexes", self._node_build_indexes)

        graph.add_edge(START, "load_documents")
        graph.add_edge("load_documents", "prepare_documents")
        graph.add_edge("prepare_documents", "chunk_documents")
        graph.add_edge("chunk_documents", "build_indexes")
        graph.add_edge("build_indexes", END)
        return graph.compile()

    def _build_retrieve_graph(self):
        graph = StateGraph(_RetrieveState)
        graph.add_node("prepare_query", self._node_prepare_query)
        graph.add_node("retrieve_hits", self._node_retrieve_hits)
        graph.add_node("format_retrieve_results", self._node_format_retrieve_results)

        graph.add_edge(START, "prepare_query")
        graph.add_edge("prepare_query", "retrieve_hits")
        graph.add_edge("retrieve_hits", "format_retrieve_results")
        graph.add_edge("format_retrieve_results", END)
        return graph.compile()

    def _build_ask_graph(self):
        graph = StateGraph(_AskState)
        graph.add_node("prepare_query", self._node_prepare_query)
        graph.add_node("retrieve_hits", self._node_retrieve_hits)
        graph.add_node("generate_answer", self._node_generate_answer)
        graph.add_node("format_ask_results", self._node_format_ask_results)

        graph.add_edge(START, "prepare_query")
        graph.add_edge("prepare_query", "retrieve_hits")
        graph.add_edge("retrieve_hits", "generate_answer")
        graph.add_edge("generate_answer", "format_ask_results")
        graph.add_edge("format_ask_results", END)
        return graph.compile()

    def _node_load_documents(self, _: _InitState) -> _InitState:
        self.load_documents()
        return {"documents": self.documents}

    def _node_prepare_documents(self, _: _InitState) -> _InitState:
        self.prepare_documents()
        return {"enriched_documents": self.enriched_documents}

    def _node_chunk_documents(self, _: _InitState) -> _InitState:
        self.chunk_documents()
        return {
            "chunks": self.chunks,
            "texts": self.texts,
            "metadatas": self.metadatas,
        }

    def _node_build_indexes(self, _: _InitState) -> _InitState:
        self.build_indexes()
        return {}

    def _node_prepare_query(self, state: _RetrieveState | _AskState) -> dict[str, Any]:
        query = state.get("query", "")
        cleaned_query = query.strip()
        return {"query": query, "cleaned_query": cleaned_query}

    def _node_retrieve_hits(self, state: _RetrieveState | _AskState) -> dict[str, Any]:
        if self.retriever is None:
            raise RuntimeError("Pipeline not initialized. Call initialize() first.")

        cleaned_query = state["cleaned_query"]
        hits = self.retriever.search(
            query=cleaned_query,
            entity_model=self.config.llm_model,
            k_bm25=self.config.top_bm25,
            k_faiss=self.config.top_faiss,
            k_cross=self.config.top_cross_encoder,
        )
        return {"hits": hits}

    def _node_format_retrieve_results(self, state: _RetrieveState) -> _RetrieveState:
        hits = state["hits"]
        results = [
            {
                "rank": rank,
                "score": score,
                "text": self.texts[idx],
                "metadata": self.metadatas[idx],
            }
            for rank, (idx, score) in enumerate(hits, start=1)
        ]

        return {
            "total_hits": len(results),
            "results": results,
        }

    def _node_generate_answer(self, state: _AskState) -> _AskState:
        hits = state["hits"]
        answer = generate_answer_ollama(
            query=state["cleaned_query"],
            hits=hits,
            texts=self.texts,
            metadatas=self.metadatas,
            model=self.config.llm_model,
            max_context_tokens=self.config.max_context_tokens,
        )
        return {"answer": answer}

    def _node_format_ask_results(self, state: _AskState) -> _AskState:
        hits = state["hits"]
        results = [
            {
                "score": score,
                "text": self.texts[idx],
                "metadata": self.metadatas[idx],
            }
            for idx, score in hits
        ]
        return {"results": results}

    def load_documents(self) -> None:
        if self.access_token:
            loader = GithubFileLoader(
                repo=self.config.repo,
                branch=self.config.branch,
                access_token=self.access_token,
                github_api_url=self.config.github_api_url,
                file_filter=lambda file_path: file_path.endswith(self.config.file_extension),
            )
            self.documents = loader.load()
            logger.info("Loaded %s documents from repo %s", len(self.documents), self.config.repo)
            return

        fallback_root = "data"
        data_root = Path(fallback_root)
        files = list(data_root.rglob(f"*{self.config.file_extension}"))
        if not files:
            self.documents = []
            logger.info("No documents found in local data directory %s", fallback_root)
            return

        max_workers = max(1, int(self.config.io_max_workers))
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            self.documents = list(
                executor.map(
                    lambda file_path: _read_local_document(file_path, self.config.repo, self.config.branch),
                    files,
                )
            )

        logger.info(
            "Loaded %s documents from local data directory %s (no GitHub token provided)",
            len(self.documents),
            fallback_root,
        )

    def prepare_documents(self) -> None:
        if not self.documents:
            self.enriched_documents = []
            logger.info("Prepared 0 enriched documents")
            return

        if len(self.documents) < 4:
            self.enriched_documents = [_prepare_single_document(doc, self.config.repo) for doc in self.documents]
        else:
            max_workers = max(1, int(self.config.io_max_workers))
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                self.enriched_documents = list(
                    executor.map(
                        lambda doc: _prepare_single_document(doc, self.config.repo),
                        self.documents,
                    )
                )
        logger.info("Prepared %s enriched documents", len(self.enriched_documents))

    def chunk_documents(self) -> None:
        if not self.enriched_documents:
            self.chunks = []
            self.texts = []
            self.metadatas = []
            logger.info("Chunking complete. Total chunks: 0")
            return

        payloads = [
            (
                doc.page_content,
                doc.metadata,
                self.config.min_chunk_threshold,
                self.config.fallback_chunk_size,
                self.config.fallback_chunk_overlap,
            )
            for doc in self.enriched_documents
        ]

        if len(payloads) < max(1, int(self.config.chunk_parallel_min_docs)):
            chunk_groups = [_chunk_single_document(payload) for payload in payloads]
        else:
            worker_count = max(1, int(self.config.chunk_process_workers))
            with ProcessPoolExecutor(max_workers=worker_count) as executor:
                chunk_groups = list(executor.map(_chunk_single_document, payloads, chunksize=2))

        all_chunks = []
        for chunk_list in chunk_groups:
            all_chunks.extend(chunk_list)

        self.chunks = all_chunks
        self.texts = [chunk.page_content for chunk in self.chunks]
        self.metadatas = [chunk.metadata for chunk in self.chunks]
        logger.info("Chunking complete. Total chunks: %s", len(self.chunks))

    def build_indexes(self) -> None:
        enrich_chunk_metadata_schema(
            self.texts,
            self.metadatas,
            max_workers=self.config.schema_process_workers,
            min_chunks_for_parallel=self.config.schema_parallel_min_chunks,
        )
        table_to_chunks, column_to_chunks = build_schema_indexes(self.metadatas)

        self.retriever = HybridRetriever(
            texts=self.texts,
            metadatas=self.metadatas,
            table_to_chunks=table_to_chunks,
            column_to_chunks=column_to_chunks,
            embedding_model=self.config.embedding_model,
            cross_encoder_model=self.config.cross_encoder_model,
        )
        logger.info("Index build complete")

    def initialize(self) -> None:
        logger.info("Pipeline initialization started")
        self._init_graph.invoke({})
        logger.info("Pipeline initialization finished")

    def ask(self, query: str) -> dict:
        if self.retriever is None:
            raise RuntimeError("Pipeline not initialized. Call initialize() first.")

        logger.info("Processing query through pipeline")
        final_state = self._ask_graph.invoke({"query": query})
        return {
            "query": final_state["cleaned_query"],
            "answer": final_state["answer"],
            "results": final_state["results"],
        }

    async def ask_async(self, query: str) -> dict:
        return await asyncio.to_thread(self.ask, query)

    def retrieve(self, query: str) -> dict:
        if self.retriever is None:
            raise RuntimeError("Pipeline not initialized. Call initialize() first.")
        final_state = self._retrieve_graph.invoke({"query": query})
        return {
            "query": final_state["cleaned_query"],
            "total_hits": final_state["total_hits"],
            "hits": final_state["hits"],
            "results": final_state["results"],
        }

    async def retrieve_async(self, query: str) -> dict:
        return await asyncio.to_thread(self.retrieve, query)

    def refresh_ingestion_and_store_embeddings(self) -> dict:
        logger.info("Refresh requested: rebuilding ingestion and embeddings")
        self.initialize()

        if self.retriever is None:
            raise RuntimeError("Retriever is not initialized after refresh.")

        artifact_info = self.retriever.save_artifacts(self.config.artifacts_dir)
        return {
            "documents": len(self.documents),
            "chunks": len(self.chunks),
            **artifact_info,
        }

    async def refresh_ingestion_and_store_embeddings_async(self) -> dict:
        return await asyncio.to_thread(self.refresh_ingestion_and_store_embeddings)
