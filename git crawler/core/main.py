from .sql_rag import PipelineConfig, SQLRAGPipeline
from .sql_rag.logging_utils import get_logger


logger = get_logger(__name__)


def run() -> None:
	logger.info("Application run started")
	config = PipelineConfig.from_yaml("configs/pipeline.yaml")
	pipeline = SQLRAGPipeline(config)
	pipeline.initialize()

	query = "How many regional_sales customer_id from table repeat_block?"
	response = pipeline.ask(query)

	print("\n=== FINAL ANSWER ===\n")
	print(response["answer"])

	print("\n=== TOP MATCHES ===\n")
	for item in response["results"]:
		print("-" * 80)
		print(f"score: {item['score']}")
		print(f"metadata: {item['metadata']}")
	logger.info("Application run completed")


__all__ = ["run"]
