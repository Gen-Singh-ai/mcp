import re
from datetime import datetime

from langchain_core.documents import Document

from .logging_utils import get_logger


logger = get_logger(__name__)


def enrich_basic_metadata(doc: Document, repo_name: str) -> Document:
    path = doc.metadata.get("source", "")
    content = doc.page_content

    header_lines = [line.strip() for line in content.splitlines() if line.strip().startswith("--")]

    metadata_from_header = {}
    for line in header_lines:
        match = re.match(r"--\s*(\w[\w\s]*?)\s*:\s*(.*)", line)
        if match:
            key = match.group(1).strip().lower().replace(" ", "_")
            value = match.group(2).strip()
            metadata_from_header[key] = value

    filename = path.split("/")[-1] if path else None
    file_type = filename.split(".")[-1] if filename and "." in filename else None

    doc.metadata.update(
        {
            "repo": repo_name,
            "path": path,
            "filename": filename,
            "file_type": file_type,
            "ingested_at": datetime.utcnow().isoformat(),
            **metadata_from_header,
        }
    )
    logger.debug("Metadata enriched for file: %s", filename)
    return doc


def strip_top_header(doc: Document) -> Document:
    content_lines = doc.page_content.splitlines()
    stripped_lines = []
    header_ended = False

    for line in content_lines:
        if not header_ended:
            if line.strip().startswith("--") or line.strip() == "":
                continue
            header_ended = True
        stripped_lines.append(line)

    doc.page_content = "\n".join(stripped_lines)
    logger.debug("Top header stripped for file: %s", doc.metadata.get("filename"))
    return doc
