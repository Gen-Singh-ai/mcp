from dataclasses import dataclass
from typing import List, Optional

from ..logging_utils import get_logger


logger = get_logger(__name__)
logger.debug("Models module loaded")


@dataclass
class Entities:
    tables: List[str]
    columns: List[str]
    metrics: List[str]
    filters: List[str]
    time_range: Optional[str]
    intent: str


@dataclass
class SearchResult:
    index: int
    score: float
    text: str
    metadata: dict
