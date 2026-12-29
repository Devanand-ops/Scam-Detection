
import math


AI_RISK_SCORES = {
    "LOW": 15,
    "MEDIUM": 40,
    "HIGH": 70,
    "CRITICAL": 90
}


def normalize_score(value):

    if isinstance(value, bool):
        return None

    try:
        score = float(value)

        if not math.isfinite(score):
            return None

        return max(0, min(100, score))

    except (TypeError, ValueError):
        return None


def get_risk_level(score):

    if score is None:
        return "UNKNOWN"

    if score >= 80:
        return "CRITICAL"

    if score >= 50:
        return "HIGH"

    if score >= 25:
        return "MEDIUM"

    return "LOW"


def assess_risk(
    traditional_result=None,
    ai_analysis=None,
    analysis_complete=True
):

    traditional = (
        traditional_result
        if isinstance(traditional_result, dict)
        else {}
    )

    ai = (
        ai_analysis
        if isinstance(ai_analysis, dict)
        else {}
    )

    evidence = []

    scores = []

    conflict = False

    confirmed_threat = False

    traditional_score = normalize_score(
        traditional.get("risk_score")
    )

    ai_level = str(
        ai.get("risk_level", "UNKNOWN")
    ).upper()

    ai_classification = str(
        ai.get("classification", "UNCERTAIN")
    ).upper()

    ai_score = AI_RISK_SCORES.get(ai_level)

    if ai_classification == "UNCERTAIN":
        ai_score = None

    # Traditional detector evidence

    if traditional_score is not None:

        scores.append(traditional_score)

        evidence.append({
            "source": "Traditional Detector",
            "score": traditional_score,
            "reason": "Traditional risk assessment"
        })

    # Traditional classification

    traditional_status = str(
        traditional.get("final_status", "")
    ).upper().replace("_", " ")

    if traditional_status in {
        "POTENTIAL SCAM",
        "REVIEW REQUIRED"
    }:

        status_score = (
            55 if traditional_status == "POTENTIAL SCAM"
            else 35
        )

        scores.append(status_score)

        evidence.append({
            "source": "Traditional Classification",
            "score": status_score,
            "reason": traditional_status
        })

    # Threat intelligence evidence

    threat = traditional.get(
        "threat_intelligence", {}
    )

    if isinstance(threat, dict):

        if threat.get("is_malicious") is True:

            confirmed_threat = True

            scores.append(95)

            evidence.append({
                "source": "Threat Intelligence",
                "score": 95,
                "reason": "URL reported as malicious"
            })

    # AI assessment

    if ai_score is not None:

        scores.append(ai_score)

        evidence.append({
            "source": "AI Assessment",
            "score": ai_score,
            "reason": ai_level + " AI risk level"
        })

    # Detect conflicting evidence

    traditional_warning = (
        traditional_score is not None
        and traditional_score >= 50
    ) or traditional_status == "POTENTIAL SCAM"

    if (
        traditional_warning
        and ai_classification
        == "NO_OBVIOUS_WARNING_SIGNS"
    ):

        conflict = True

    if (
        traditional_score is not None
        and traditional_score < 25
        and ai_classification == "POTENTIAL_SCAM"
    ):

        conflict = True

    # Conservative evidence aggregation

    final_score = (
        round(max(scores))
        if scores
        else None
    )

    risk_level = get_risk_level(final_score)

    # Final decision

    if confirmed_threat:

        classification = "POTENTIAL_SCAM"

        explanation = (
            "Threat intelligence reported "
            "the submitted URL as malicious."
        )

    elif conflict:

        classification = "UNCERTAIN"

        explanation = (
            "Detection components disagree. "
            "Independent verification is required."
        )

    elif final_score is not None and final_score >= 50:

        classification = "POTENTIAL_SCAM"

        explanation = (
            "The detection engine identified "
            "strong warning signs."
        )

    elif (
        not analysis_complete
        or ai_classification == "UNCERTAIN"
        or final_score is None
    ):

        classification = "UNCERTAIN"

        explanation = (
            "Available evidence is insufficient "
            "for a reliable conclusion."
        )

    elif (
        final_score < 25
        and ai_classification
        == "NO_OBVIOUS_WARNING_SIGNS"
    ):

        classification = "NO_OBVIOUS_WARNING_SIGNS"

        explanation = (
            "No strong warning signs were detected. "
            "This does not guarantee safety."
        )

    else:

        classification = "UNCERTAIN"

        explanation = (
            "Suspicious or incomplete evidence "
            "requires further review."
        )

    return {
        "risk_score": final_score,
        "risk_level": risk_level,
        "classification": classification,
        "conflict_detected": conflict,
        "analysis_complete": analysis_complete,
        "evidence": evidence,
        "explanation": explanation
    }
