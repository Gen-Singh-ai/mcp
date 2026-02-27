from dataclasses import asdict, dataclass
import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

from .logging_utils import get_logger


logger = get_logger(__name__)
logger.debug("PipelineConfig module loaded")

load_dotenv()


@dataclass
class PipelineConfig:
    repo: str = "Gen-Singh-ai/Git_crawler"
    branch: str = "main"
    github_access_token: str | None = None
    github_api_url: str = "https://api.github.com"
    file_extension: str = ".hql"
    embedding_model: str = "BAAI/bge-large-en-v1.5"
    cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    llm_model: str = "llama3"
    min_chunk_threshold: int = 1000
    fallback_chunk_size: int = 500
    fallback_chunk_overlap: int = 50
    max_context_tokens: int = 1500
    top_bm25: int = 20
    top_faiss: int = 6
    top_cross_encoder: int = 5
    artifacts_dir: str = "artifacts/embeddings"
    io_max_workers: int = 8
    chunk_process_workers: int = max(1, (os.cpu_count() or 2) - 1)
    schema_process_workers: int = max(1, (os.cpu_count() or 2) - 1)
    chunk_parallel_min_docs: int = 80
    schema_parallel_min_chunks: int = 200

    @classmethod
    def from_yaml(cls, config_path: str | Path) -> "PipelineConfig":
        path = Path(config_path)
        if not path.exists():
            logger.warning("Config file not found at %s. Using defaults.", path)
            return cls()

        with path.open("r", encoding="utf-8") as fp:
            raw = yaml.safe_load(fp) or {}

        if not isinstance(raw, dict):
            logger.warning("Config content is not a mapping at %s. Using defaults.", path)
            return cls()

        defaults = asdict(cls())
        merged = {**defaults, **{k: v for k, v in raw.items() if k in defaults}}

        env_overrides: dict[str, str | None] = {
            "github_access_token": os.getenv("GITHUB_ACCESS_TOKEN") or os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN"),
        }
        for key, value in env_overrides.items():
            if value:
                merged[key] = value

        if not merged.get("github_access_token"):
            merged["github_access_token"] = None
        logger.info("Loaded pipeline config from %s", path)
        return cls(**merged)
