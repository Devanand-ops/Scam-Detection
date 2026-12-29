
import json
import pandas as pd

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_FOLDER = PROJECT_ROOT / "reports"

RESULTS_PATH = (
    REPORT_FOLDER /
    "overall_evaluation_results.csv"
)

MODULES = ["url", "sms", "email", "text"]


def identify_error(row):

    actual = row["actual"]
    prediction = row["prediction"]

    if prediction == -1:
        return "UNCERTAIN"

    if actual == 0 and prediction == 1:
        return "FALSE_POSITIVE"

    if actual == 1 and prediction == 0:
        return "FALSE_NEGATIVE"

    return "CORRECT"


def get_possible_cause(row):

    error = str(
        row.get("error", "")
    ).lower()

    classification = str(
        row.get("classification", "")
    ).upper()

    backend_status = str(
        row.get("backend_status", "")
    ).upper()

    risk_level = str(
        row.get("risk_level", "")
    ).upper()

    complete = str(
        row.get("analysis_complete", "")
    ).lower()

    http_status = str(
        row.get("http_status", "")
    )

    if http_status in ["429", "429.0"]:

        return "RATE_LIMIT"

    if "429" in error:

        return "RATE_LIMIT"

    if (
        "timeout" in error
        or "connectionerror" in error
    ):

        return "NETWORK_OR_TIMEOUT"

    if http_status in ["500", "500.0"]:

        return "BACKEND_ERROR"

    if (
        backend_status == "PARTIAL"
        or complete == "false"
        or "incomplete" in error
    ):

        return "INCOMPLETE_ANALYSIS"

    if row["error_type"] == "UNCERTAIN":

        if classification == "UNCERTAIN":

            return "INSUFFICIENT_OR_CONFLICTING_EVIDENCE"

        if "unmapped" in error:

            return "CLASSIFICATION_MAPPING_REVIEW"

        if risk_level == "UNKNOWN":

            return "UNKNOWN_RISK"

        return "UNCERTAIN_DECISION_REVIEW"

    if row["error_type"] == "FALSE_POSITIVE":

        return "CONTEXT_OR_RISK_SCORING_REVIEW"

    if row["error_type"] == "FALSE_NEGATIVE":

        return "MISSED_WARNING_SIGNS_REVIEW"

    return "NO_ERROR"


def main():

    print("===== DETECTION ERROR ANALYSIS =====")

    if not RESULTS_PATH.exists():

        print("Overall evaluation results not found.")

        print(
            "Run tests.evaluate_overall first."
        )

        return 1

    data = pd.read_csv(RESULTS_PATH)

    required_columns = {
        "actual",
        "prediction",
        "module"
    }

    if not required_columns.issubset(data.columns):

        print("Invalid evaluation report.")

        return 1

    if data.empty:

        print("Evaluation report is empty.")

        return 1

    if not data["actual"].isin([0, 1]).all():

        print("Invalid actual labels.")

        return 1

    if not data["prediction"].isin(
        [-1, 0, 1]
    ).all():

        print("Invalid prediction labels.")

        return 1

    data["error_type"] = data.apply(
        identify_error,
        axis=1
    )

    data["possible_cause"] = data.apply(
        get_possible_cause,
        axis=1
    )

    errors = data[
        data["error_type"] != "CORRECT"
    ].copy()

    false_positives = errors[
        errors["error_type"] == "FALSE_POSITIVE"
    ]

    false_negatives = errors[
        errors["error_type"] == "FALSE_NEGATIVE"
    ]

    uncertain = errors[
        errors["error_type"] == "UNCERTAIN"
    ]

    summary = {
        "total_samples": len(data),
        "correct_predictions": int(
            (data["error_type"] == "CORRECT").sum()
        ),
        "false_positives": len(false_positives),
        "false_negatives": len(false_negatives),
        "uncertain_predictions": len(uncertain),
        "module_analysis": {},
        "possible_causes": {
            str(key): int(value)
            for key, value in
            errors["possible_cause"].value_counts().items()
        }
    }

    for module in MODULES:

        module_data = data[
            data["module"] == module
        ]

        module_errors = module_data[
            module_data["error_type"] != "CORRECT"
        ]

        summary["module_analysis"][module] = {
            "total_samples": len(module_data),

            "false_positives": int(
                (
                    module_data["error_type"]
                    == "FALSE_POSITIVE"
                ).sum()
            ),

            "false_negatives": int(
                (
                    module_data["error_type"]
                    == "FALSE_NEGATIVE"
                ).sum()
            ),

            "uncertain": int(
                (
                    module_data["error_type"]
                    == "UNCERTAIN"
                ).sum()
            ),

            "total_errors": len(module_errors)
        }

    print("\n===== PROBLEMATIC SAMPLES =====")

    for _, row in errors.iterrows():

        print("\n" + "=" * 50)

        print("Module:", row["module"])

        content = row.get("content")

        if pd.isna(content) or not str(content).strip():

            content = row.get("url", "Unavailable")

        print("Input:", content)

        print("Actual:", row["actual"])

        print("Prediction:", row["prediction"])

        print("Error Type:", row["error_type"])

        print("Possible Cause:", row["possible_cause"])

        print(
            "Classification:",
            row.get("classification", "Unavailable")
        )

        print(
            "Explanation:",
            row.get("explanation", "Unavailable")
        )

    REPORT_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    errors.to_csv(
        REPORT_FOLDER / "error_analysis.csv",
        index=False
    )

    false_positives.to_csv(
        REPORT_FOLDER / "false_positives.csv",
        index=False
    )

    false_negatives.to_csv(
        REPORT_FOLDER / "false_negatives.csv",
        index=False
    )

    uncertain.to_csv(
        REPORT_FOLDER / "uncertain_predictions.csv",
        index=False
    )

    report_path = (
        REPORT_FOLDER /
        "error_analysis_report.json"
    )

    report_path.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    print("\n===== FINAL ERROR ANALYSIS REPORT =====")

    print(json.dumps(summary, indent=4))

    print("\nError analysis completed successfully.")

    return 0


if __name__ == "__main__":

    raise SystemExit(main())
