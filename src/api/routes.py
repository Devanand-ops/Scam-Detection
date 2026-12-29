
import logging

from fastapi import (
    APIRouter,
    HTTPException,
    Request
)

from src.api.schemas import ScamDetectionRequest

from src.core.security import (
    validate_content,
    validate_url
)

from src.core.rate_limiter import (
    limiter,
    DETECTION_RATE_LIMIT
)


router = APIRouter(
    prefix="/api",
    tags=["Scam Detection"]
)

logger = logging.getLogger(__name__)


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

        result = detect_hybrid_scam(
            input_type=payload.input_type,
            content=content,
            sender=payload.sender,
            subject=payload.subject
        )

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
