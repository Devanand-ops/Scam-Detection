
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from src.core.rate_limiter import limiter
from src.api.routes import router

logger = logging.getLogger(__name__)


def _parse_allowed_origins():
    raw = os.getenv("ALLOWED_ORIGINS", "")
    origins = [
        origin.strip().rstrip("/")
        for origin in raw.split(",")
        if origin.strip()
    ]
    if os.getenv("ENVIRONMENT", "development").lower() != "production":
        for dev_origin in (
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
            "http://localhost:4173",
            "http://127.0.0.1:4173"
        ):
            if dev_origin not in origins:
                origins.append(dev_origin)
    return origins or ["http://localhost:5173", "http://127.0.0.1:5173"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        from src.rag.knowledge_base import ensure_knowledge_base_loaded
        count = ensure_knowledge_base_loaded()
        logger.info("Knowledge base ready with %d chunks", count)
    except Exception as exc:
        logger.warning("Knowledge base startup check failed: %s", exc)
    yield


app = FastAPI(
    title="AI Scam Detection API",
    description="Hybrid AI and RAG based scam detection system",
    version="1.0.0",
    lifespan=lifespan
)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    proto = request.headers.get("x-forwarded-proto") or request.url.scheme
    if proto == "https":
        response.headers.setdefault(
            "Strict-Transport-Security",
            "max-age=31536000; includeSubDomains"
        )
    return response


allowed_origin_regex = os.getenv("ALLOWED_ORIGIN_REGEX") or None

app.add_middleware(
    CORSMiddleware,

    allow_origins=_parse_allowed_origins(),

    allow_origin_regex=allowed_origin_regex,

    allow_credentials=False,

    allow_methods=[
        "GET",
        "POST",
        "OPTIONS"
    ],

    allow_headers=[
        "Content-Type",
        "Authorization"
    ]
)


app.include_router(router)


@app.get("/")
def home():

    return {
        "message": "AI Scam Detection API",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
def health_check():

    kb_chunks = None
    try:
        from src.rag.knowledge_base import collection
        kb_chunks = collection.count()
    except Exception:
        kb_chunks = None

    return {
        "status": "healthy",
        "service": "Scam Detection Backend",
        "knowledge_base_chunks": kb_chunks
    }
