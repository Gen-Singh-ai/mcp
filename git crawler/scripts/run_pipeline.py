import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.main import run
from core.sql_rag.logging_utils import get_logger


logger = get_logger(__name__)


if __name__ == "__main__":
    logger.info("Launching modular pipeline entrypoint")
    run()
