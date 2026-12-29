
import math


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


def validate_assessment(assessment):

    errors = []
    warnings = []

    if not isinstance(assessment, dict):

        return {
            "valid": False,
            "errors": [
                "Assessment must be a dictionary."
            ],
            "warnings": []
        }

    classification = assessment.get(
        "classification"
    )

    risk_level = assessment.get(
        "risk_level"
    )

    risk_score = assessment.get(
        "risk_score"
    )

    complete = assessment.get(
        "analysis_complete"
    )

    conflict = assessment.get(
        "conflict_detected"
    )

    if classification not in VALID_CLASSIFICATIONS:

        errors.append(
            "Invalid classification."
        )

    if risk_level not in VALID_RISK_LEVELS:

        errors.append(
            "Invalid risk level."
        )

    if type(complete) is not bool:

        errors.append(
            "analysis_complete must be boolean."
        )

    if type(conflict) is not bool:

        errors.append(
            "conflict_detected must be boolean."
        )

    if risk_score is not None:

        if (
            type(risk_score) not in (int, float)
            or not math.isfinite(risk_score)
        ):

            errors.append(
                "Risk score must be a finite number."
            )

        elif not 0 <= risk_score <= 100:

            errors.append(
                "Risk score must be between 0 and 100."
            )

    if risk_level != "UNKNOWN" and risk_score is None:

        errors.append(
            "Known risk level requires a risk score."
        )

    if risk_level == "UNKNOWN" and risk_score is not None:

        warnings.append(
            "Unknown risk level contains a numeric score."
        )

    if classification == "NO_OBVIOUS_WARNING_SIGNS":

        if complete is not True:

            errors.append(
                "Incomplete analysis cannot provide "
                "a reassuring classification."
            )

        if risk_level in [
            "HIGH", "CRITICAL", "UNKNOWN"
        ]:

            errors.append(
                "Classification conflicts with risk level."
            )

        if conflict is True:

            errors.append(
                "Reassuring classification contains "
                "unresolved conflicting evidence."
            )

    if classification == "POTENTIAL_SCAM":

        if risk_level in ["LOW", "UNKNOWN"]:

            warnings.append(
                "Scam classification has an unusual "
                "risk level. Review supporting evidence."
            )

    if conflict is True:

        warnings.append(
            "Conflicting detection evidence requires review."
        )

    if complete is False:

        warnings.append(
            "One or more analysis components are incomplete."
        )

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings
    }
