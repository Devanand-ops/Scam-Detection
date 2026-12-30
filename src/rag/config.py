
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

KNOWLEDGE_FOLDER = (
    PROJECT_ROOT / "data" / "knowledge_base"
)

DATABASE_FOLDER = Path(
    os.getenv("CHROMA_DB_PATH")
    or (PROJECT_ROOT / "data" / "chroma_db")
)

COLLECTION_NAME = "scam_knowledge_v2"

UPLOADED_COLLECTION_NAME = "uploaded_scam_dataset"

CHUNK_SIZE = 85

CHUNK_OVERLAP = 15

TOP_K = 3

SEARCH_CANDIDATES = 12

MAX_DISTANCE = 0.78

MIN_RELEVANCE_SCORE = 0.25

SEMANTIC_WEIGHT = 0.65

KEYWORD_WEIGHT = 0.35

MAX_CONTEXT_TOKENS = 600
