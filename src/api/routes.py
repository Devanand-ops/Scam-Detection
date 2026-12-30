
import json
import logging
import os
from pathlib import Path
import time

from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile
)

from src.api.schemas import (
    AdminLoginRequest,
    ScamDetectionRequest
)

from src.core.admin_auth import (
    authenticate_admin,
    get_recent_scans,
    record_scan_event,
    revoke_admin_token,
    verify_admin_token
)

from src.core.model_manager import get_model_cache_status
from src.core.model_trainer import (
    get_training_status,
    parse_uploaded_dataset,
    train_and_save_model
)

from src.core.security import (
    validate_content,
    validate_url
)

from src.core.rate_limiter import (
    limiter,
    DETECTION_RATE_LIMIT
)
from src.ocr.ocr_extractor import extract_text_from_image


router = APIRouter(
    prefix="/api",
    tags=["Scam Detection"]
)

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _extract_bearer_token(request: Request):
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None
    return auth_header[7:].strip()


def _require_admin(request: Request):
    token = _extract_bearer_token(request)
    payload = verify_admin_token(token)
    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Admin authentication required."
        )
    return token, payload


@router.post("/detect")
@limiter.limit(DETECTION_RATE_LIMIT)
def detect(
    request: Request,
    payload: ScamDetectionRequest
):

    try:

        content = validate_content(
            payload.content
        )

        if payload.input_type == "url":

            content = validate_url(content)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    try:

        from src.hybrid_detector import (
            detect_hybrid_scam
        )

        started = time.perf_counter()
        result = detect_hybrid_scam(
            input_type=payload.input_type,
            content=content,
            sender=payload.sender,
            subject=payload.subject
        )
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        record_scan_event(payload.input_type, result, elapsed_ms)

        return result

    except Exception as error:

        logger.error(
            "Detection failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Scam detection failed. Please try again."
        )


@router.post("/detect/image")
@limiter.limit(DETECTION_RATE_LIMIT)
async def detect_from_image(
    request: Request,
    file: UploadFile = File(...),
    input_type: str = Form("sms")
):
    scan_mode = str(input_type or "sms").strip().lower()
    if scan_mode not in {"sms", "email", "text"}:
        raise HTTPException(
            status_code=400,
            detail="Screenshot analysis mode must be 'sms', 'email', or 'text'."
        )

    try:
        image_bytes = await file.read()
        ocr_result = extract_text_from_image(
            image_bytes,
            filename=file.filename or "screenshot.png"
        )
        extracted_text = validate_content(ocr_result["extracted_text"][:10000])
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
    except RuntimeError as error:
        logger.error("OCR engine unavailable: %s", error)
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    try:
        from src.hybrid_detector import detect_hybrid_scam

        started = time.perf_counter()
        result = detect_hybrid_scam(
            input_type=scan_mode,
            content=extracted_text
        )
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        result["ocr_extraction"] = {
            "extracted_text": extracted_text,
            "ocr_engine": ocr_result["ocr_engine"],
            "filename": ocr_result["filename"],
            "image_width": ocr_result["image_width"],
            "image_height": ocr_result["image_height"]
        }
        record_scan_event(f"image:{scan_mode}", result, elapsed_ms)
        return result
    except Exception as error:
        logger.error("Screenshot scam detection failed: %s", type(error).__name__)
        raise HTTPException(
            status_code=500,
            detail="Screenshot scam detection failed. Please try again."
        )


@router.post("/admin/login")
@limiter.limit("10/minute")
def admin_login(
    request: Request,
    payload: AdminLoginRequest
):
    try:
        session = authenticate_admin(payload.username, payload.password)
    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    if not session:
        raise HTTPException(
            status_code=401,
            detail="Invalid admin username or password."
        )

    return session


@router.get("/admin/dashboard")
def admin_dashboard(request: Request):
    _, payload = _require_admin(request)

    kb_chunks = None
    uploaded_vector_chunks = 0
    try:
        from src.rag.knowledge_base import collection, uploaded_collection
        kb_chunks = collection.count()
        uploaded_vector_chunks = uploaded_collection.count()
    except Exception:
        kb_chunks = None
        uploaded_vector_chunks = 0

    eval_summary = None
    overall_path = PROJECT_ROOT / "reports" / "overall_evaluation_report.json"
    if overall_path.exists():
        try:
            eval_summary = json.loads(overall_path.read_text(encoding="utf-8")).get("overall_results")
        except Exception:
            eval_summary = None

    rag_summary = None
    rag_path = PROJECT_ROOT / "reports" / "rag_evaluation_report.json"
    if rag_path.exists():
        try:
            rag_summary = json.loads(rag_path.read_text(encoding="utf-8")).get("summary")
        except Exception:
            rag_summary = None

    low_memory = (
        os.getenv("LOW_MEMORY_MODE")
        or os.getenv("RENDER", "false")
    ).lower() == "true"

    return {
        "admin_user": payload.get("sub"),
        "system": {
            "environment": os.getenv("ENVIRONMENT", "development"),
            "low_memory_mode": low_memory,
            "knowledge_base_chunks": kb_chunks,
            "uploaded_vector_chunks": uploaded_vector_chunks,
            "rate_limit": DETECTION_RATE_LIMIT,
            "model_cache": get_model_cache_status()
        },
        "model_training": get_training_status(),
        "evaluation_summary": eval_summary,
        "rag_summary": rag_summary,
        "recent_scans": get_recent_scans()
    }


@router.post("/admin/dataset/train")
async def admin_upload_and_train_dataset(
    request: Request,
    file: UploadFile = File(...),
    mode: str = Form("append")
):
    _require_admin(request)

    try:
        file_bytes = await file.read()
        parsed_df = parse_uploaded_dataset(file_bytes, filename=file.filename or "dataset.csv")
        metadata = train_and_save_model(
            parsed_df,
            mode=mode,
            source_filename=file.filename or "dataset.csv"
        )
        return {
            "status": "TRAINED",
            "message": (
                f"Dataset loaded, {metadata['vector_store']['chunks_indexed']} vectors stored in ChromaDB, "
                f"and model trained ({metadata['total_dataset_rows']} total rows)."
            ),
            "training": metadata
        }
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
    except Exception as error:
        logger.error("Admin dataset training failed: %s", type(error).__name__)
        raise HTTPException(
            status_code=500,
            detail="Dataset training failed. Please check the file format and try again."
        )


@router.post("/admin/logout")
def admin_logout(request: Request):
    token = _extract_bearer_token(request)
    if token:
        revoke_admin_token(token)
    return {"status": "signed_out"}
