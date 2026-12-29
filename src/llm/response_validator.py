import json
import re


VALID_CLASSIFICATIONS = {
    "POTENTIAL_SCAM",
    "NO_OBVIOUS_WARNING_SIGNS",
    "UNCERTAIN"
}

VALID_RISK_LEVELS = {
    "LOW",
    "MEDIUM",
    "HIGH",
    "CRITICAL",
    "UNKNOWN"
}

DEFAULT_RECOMMENDATIONS = [
    "Verify the content independently through official channels."
]


def _extract_json_text(raw_content):
    text = raw_content.strip()

    fence_match = re.search(
        r"```(?:json)?\s*(\{.*\})\s*```",
        text,
        flags=re.DOTALL | re.IGNORECASE
    )
    if fence_match:
        return fence_match.group(1)

    if not text.startswith("{"):
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            return text[start:end + 1]

    return text


def _normalize_string_list(value):
    if isinstance(value, str):
        cleaned = value.strip()
        return [cleaned] if cleaned else []
    if isinstance(value, list):
        return [
            str(item).strip()
            for item in value
            if item is not None and str(item).strip()
        ]
    return []


def parse_and_validate_llm_response(raw_content):
    """Parse, salvage, and validate JSON returned by the LLM."""
    if not isinstance(raw_content, str) or not raw_content.strip():
        return {
            "valid": False,
            "malformed": True,
            "incomplete": True,
            "errors": ["Empty or non-string LLM response."],
            "analysis": None
        }

    candidate = _extract_json_text(raw_content)

    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError as error:
        return {
            "valid": False,
            "malformed": True,
            "incomplete": True,
            "errors": [f"Malformed JSON response: {error.msg}"],
            "analysis": None
        }

    if not isinstance(parsed, dict):
        return {
            "valid": False,
            "malformed": True,
            "incomplete": True,
            "errors": ["LLM JSON response must be an object."],
            "analysis": None
        }

    errors = []
    incomplete = False

    raw_classification = parsed.get("classification")
    classification = (
        str(raw_classification).strip().upper().replace(" ", "_")
        if raw_classification is not None
        else ""
    )

    if classification not in VALID_CLASSIFICATIONS:
        errors.append("Missing or invalid classification.")
        classification = "UNCERTAIN"
        incomplete = True

    raw_risk = parsed.get("risk_level")
    risk_level = (
        str(raw_risk).strip().upper()
        if raw_risk is not None
        else ""
    )

    if risk_level not in VALID_RISK_LEVELS:
        errors.append("Missing or invalid risk_level.")
        risk_level = "UNKNOWN"
        incomplete = True

    raw_scam_type = parsed.get("scam_type")
    scam_type = (
        str(raw_scam_type).strip()
        if isinstance(raw_scam_type, str) and raw_scam_type.strip()
        else "Unknown"
    )
    if scam_type == "Unknown" and "scam_type" not in parsed:
        incomplete = True

    warning_signs = _normalize_string_list(parsed.get("warning_signs"))

    raw_explanation = parsed.get("explanation")
    explanation = (
        raw_explanation.strip()
        if isinstance(raw_explanation, str)
        else ""
    )
    if not explanation:
        errors.append("Missing explanation.")
        incomplete = True

    recommendations = _normalize_string_list(parsed.get("recommendations"))
    if not recommendations:
        recommendations = list(DEFAULT_RECOMMENDATIONS)
        if "recommendations" not in parsed:
            incomplete = True

    # Never permit an unexplained or incomplete reassuring verdict.
    if classification == "NO_OBVIOUS_WARNING_SIGNS" and (not explanation or risk_level in {"HIGH", "CRITICAL", "UNKNOWN"}):
        errors.append("Incomplete or inconsistent reassuring classification.")
        classification = "UNCERTAIN"
        risk_level = "UNKNOWN"
        incomplete = True

    if classification == "POTENTIAL_SCAM" and risk_level == "UNKNOWN" and not warning_signs and not explanation:
        errors.append("Unexplained scam classification downgraded to UNCERTAIN.")
        classification = "UNCERTAIN"
        incomplete = True

    normalized = {
        "classification": classification,
        "scam_type": scam_type,
        "risk_level": risk_level,
        "warning_signs": warning_signs,
        "explanation": explanation or "AI response was incomplete; verify independently.",
        "recommendations": recommendations
    }

    return {
        "valid": len(errors) == 0,
        "malformed": False,
        "incomplete": incomplete,
        "errors": errors,
        "analysis": normalized
    }
