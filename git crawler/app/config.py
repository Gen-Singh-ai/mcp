from threading import Lock

from core.sql_rag import PipelineConfig, SQLRAGPipeline
from core.sql_rag.logging_utils import get_logger


logger = get_logger(__name__)
_pipeline_lock = Lock()
_pipeline: SQLRAGPipeline | None = None


def get_pipeline() -> SQLRAGPipeline:
    global _pipeline
    with _pipeline_lock:
        if _pipeline is None:
            config = PipelineConfig.from_yaml("configs/pipeline.yaml")
            _pipeline = SQLRAGPipeline(config)
            logger.info("App pipeline instance created")
    return _pipeline


def get_pipeline_lock() -> Lock:
    return _pipeline_lock
