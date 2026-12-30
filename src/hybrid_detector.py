
import json
import logging
from src.core.risk_engine import assess_risk
from src.core.assessment_validator import validate_assessment
from src.core.highlight_explainer import build_highlighted_evidence
from src.text_detection.context_analyzer import analyze_context

logger = logging.getLogger(__name__)


def _build_degraded_ai_assessment(
    traditional_result=None,
    contextual_evidence=None,
    failure_reason="LLM_UNAVAILABLE"
):
    warning_signs = []

    if isinstance(contextual_evidence, dict) and contextual_evidence.get("has_warning_signs"):
        categories = contextual_evidence.get("warning_categories") or []
        if categories:
            warning_signs.append(
                "Contextual signals detected: " + ", ".join(categories)
            )

    if isinstance(traditional_result, dict):
        rule_reasons = (
            (traditional_result.get("rule_analysis") or {}).get("reasons")
            or traditional_result.get("reasons")
            or []
        )
        for reason in rule_reasons[:5]:
            if reason not in warning_signs:
                warning_signs.append(str(reason))

    return {
        "classification": "UNCERTAIN",
        "scam_type": "Unknown",
        "risk_level": "UNKNOWN",
        "warning_signs": warning_signs,
        "explanation": (
            f"AI analysis is temporarily unavailable ({failure_reason}). "
            "Showing degraded-mode assessment based on available rule, ML, and contextual signals."
        ),
        "recommendations": [
            "Verify the content independently through official channels.",
            "Do not share OTPs, passwords, or UPI PINs while AI verification is unavailable."
        ]
    }


def detect_hybrid_scam(
    input_type,
    content,
    sender=None,
    subject=None
):

    input_type = input_type.lower().strip()

    supported_types = [
        "url",
        "sms",
        "email",
        "text"
    ]

    if input_type not in supported_types:
        return {
            "status": "INVALID",
            "message": "Unsupported input type"
        }

    if not content or not content.strip():
        return {
            "status": "INVALID",
            "message": "Content cannot be empty"
        }

    traditional_result = None
    traditional_failed = False

    # Load traditional detector only when required.

    if input_type != "text":

        try:

            from src.unified_detector import detect_scam

            traditional_result = detect_scam(
                input_type=input_type,
                content=content,
                sender=sender,
                subject=subject
            )

            if not isinstance(traditional_result, dict):
                traditional_failed = True
                traditional_result = {
                    "status": "ERROR",
                    "message": "Invalid detector response"
                }

            elif traditional_result.get("status") in {
                "ERROR", "INVALID", "FAILED", "PARTIAL"
            }:
                traditional_failed = True

        except Exception:

            logger.error("Traditional detection failed")

            traditional_failed = True

            traditional_result = {
                "status": "ERROR",
                "message": "Traditional detection failed"
            }

    # Run contextual analysis on text-bearing content.

    contextual_evidence = None

    try:
        context_text = (
            f"{subject or ''} {content}".strip()
            if input_type == "email"
            else content
        )
        contextual_evidence = analyze_context(context_text)
    except Exception:
        logger.error("Contextual analysis failed")
        contextual_evidence = None

    # Prepare RAG input.

    retrieval_query = (
        f"{subject or ''} {content}".strip()
        if input_type == "email"
        else content
    )

    rag_input = json.dumps({
        "input_type": input_type,
        "content": content,
        "sender": sender,
        "subject": subject,
        "detector_evidence": traditional_result
    }, default=str)

    # Load RAG only when required.

    try:

        from src.rag.rag_pipeline import analyze_with_rag

        rag_result = analyze_with_rag(
            rag_input,
            contextual_evidence=contextual_evidence,
            retrieval_query=retrieval_query
        )

    except Exception:

        logger.error("RAG analysis failed")

        rag_result = {
            "status": "ERROR"
        }

    # Handle unavailable AI analysis (degraded-mode assessment).

    if (
        not isinstance(rag_result, dict)
        or rag_result.get("status") != "SUCCESS"
        or not isinstance(rag_result.get("analysis"), dict)
    ):

        failure_reason = (
            rag_result.get("error_type")
            if isinstance(rag_result, dict) and rag_result.get("error_type")
            else "LLM_UNAVAILABLE"
        )

        degraded_ai = _build_degraded_ai_assessment(
            traditional_result=traditional_result,
            contextual_evidence=contextual_evidence,
            failure_reason=failure_reason
        )

        degraded_final = assess_risk(
            traditional_result=traditional_result,
            ai_analysis=degraded_ai,
            analysis_complete=False
        )

        highlighted_evidence = build_highlighted_evidence(
            input_type=input_type,
            content=content,
            subject=subject,
            contextual_evidence=contextual_evidence,
            traditional_result=traditional_result,
            final_assessment=degraded_final
        )

        return {
            "status": "PARTIAL",
            "degraded_mode": True,
            "failure_reason": failure_reason,
            "input_type": input_type,
            "traditional_detection": traditional_result,
            "contextual_evidence": contextual_evidence,
            "highlighted_evidence": highlighted_evidence,
            "final_assessment": degraded_final,
            "token_usage": (
                rag_result.get("token_usage")
                if isinstance(rag_result, dict)
                else None
            ),
            "ai_assessment": degraded_ai,
            "retrieved_sources": (
                rag_result.get("retrieved_sources", [])
                if isinstance(rag_result, dict)
                else []
            )
        }

    ai_analysis = rag_result["analysis"]

    final_assessment = assess_risk(
        traditional_result=traditional_result,
        ai_analysis=ai_analysis,
        analysis_complete=not traditional_failed
    )

    validation = validate_assessment(final_assessment)
    if not validation["valid"]:
        logger.warning("Assessment validation issues: %s", validation["errors"])

    highlighted_evidence = build_highlighted_evidence(
        input_type=input_type,
        content=content,
        subject=subject,
        contextual_evidence=contextual_evidence,
        traditional_result=traditional_result,
        final_assessment=final_assessment
    )

    return {

        "status": (
            "PARTIAL"
            if traditional_failed
            else "SUCCESS"
        ),

        "input_type": input_type,

        "traditional_detection": traditional_result,

        "contextual_evidence": contextual_evidence,

        "highlighted_evidence": highlighted_evidence,

        "final_assessment": final_assessment,

        "token_usage": rag_result.get("token_usage"),

        "ai_assessment": {

            "classification": ai_analysis.get(
                "classification", "UNCERTAIN"
            ),

            "scam_type": ai_analysis.get(
                "scam_type", "Unknown"
            ),

            "risk_level": ai_analysis.get(
                "risk_level", "UNKNOWN"
            ),

            "warning_signs": ai_analysis.get(
                "warning_signs", []
            ),

            "explanation": ai_analysis.get(
                "explanation", ""
            ),

            "recommendations": ai_analysis.get(
                "recommendations", []
            )

        },

        "retrieved_sources": rag_result.get(
            "retrieved_sources", []
        )

    }
