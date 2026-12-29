
import json
import time
import requests
import pandas as pd

from pathlib import Path

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

API_URL = "http://127.0.0.1:8000/api/detect"

DATASET_PATH = (
    PROJECT_ROOT / "data" / "evaluation" /
    "text_dataset.csv"
)

REPORT_FOLDER = PROJECT_ROOT / "reports"


def evaluate_text(content):

    start = time.perf_counter()

    result = {
        "prediction": -1,
        "classification": "UNCERTAIN",
        "risk_level": "UNKNOWN",
        "risk_score": None,
        "backend_status": None,
        "analysis_complete": False,
        "retrieved_sources": 0,
        "error": None
    }

    try:

        response = requests.post(
            API_URL,
            json={
                "input_type": "text",
                "content": content
            },
            timeout=180
        )

        result["http_status"] = response.status_code

        if response.status_code != 200:

            result["error"] = (
                f"HTTP {response.status_code}"
            )

            return result

        data = response.json()

        assessment = data.get(
            "final_assessment"
        ) or {}

        result["backend_status"] = data.get("status")

        result["classification"] = assessment.get(
            "classification", "UNCERTAIN"
        )

        result["risk_level"] = assessment.get(
            "risk_level", "UNKNOWN"
        )

        result["risk_score"] = assessment.get(
            "risk_score"
        )

        result["analysis_complete"] = assessment.get(
            "analysis_complete", False
        )

        result["conflict_detected"] = assessment.get(
            "conflict_detected"
        )

        result["explanation"] = assessment.get(
            "explanation"
        )

        result["retrieved_sources"] = len(
            data.get("retrieved_sources") or []
        )

        result["token_usage"] = data.get(
            "token_usage"
        )

        if (
            data.get("status") == "SUCCESS"
            and result["analysis_complete"] is True
        ):

            classification = str(
                result["classification"]
            ).strip().upper()

            if classification == "POTENTIAL_SCAM":

                result["prediction"] = 1

            elif classification == "NO_OBVIOUS_WARNING_SIGNS":

                result["prediction"] = 0

            else:

                result["error"] = (
                    "Uncertain or unmapped classification"
                )

        else:

            result["error"] = "Incomplete analysis"

        return result

    except Exception as error:

        result["error"] = type(error).__name__

        return result

    finally:

        result["response_time"] = round(
            time.perf_counter() - start,
            3
        )


def main():

    print("===== TEXT DETECTION EVALUATION =====")

    if not DATASET_PATH.exists():

        print("Text dataset not found.")

        return 1

    dataset = pd.read_csv(
        DATASET_PATH,
        keep_default_na=False
    )

    if dataset.empty:

        print("Dataset is empty.")

        return 1

    if not dataset["label"].isin([0, 1]).all():

        print("Invalid dataset labels.")

        return 1

    results = []

    for index, row in dataset.iterrows():

        content = row["content"]

        actual = int(row["label"])

        print(
            f"\nTesting {index + 1}/{len(dataset)}",
            flush=True
        )

        print("Message:", content)

        result = evaluate_text(content)

        predicted = result["prediction"]

        if predicted == -1:

            status = "UNCERTAIN"

        elif actual == predicted:

            status = "CORRECT"

        else:

            status = "INCORRECT"

        results.append({
            "id": row["id"],
            "content": content,
            "actual": actual,
            **result,
            "evaluation_status": status
        })

        print("Actual:", actual)
        print("Predicted:", predicted)
        print("Classification:", result["classification"])
        print("Risk Level:", result["risk_level"])
        print("Risk Score:", result["risk_score"])
        print("Backend Status:", result["backend_status"])
        print("Analysis Complete:", result["analysis_complete"])
        print("RAG Sources:", result["retrieved_sources"])
        print("Response Time:", result["response_time"])
        print("Result:", status)

        if result["error"]:

            print("Error:", result["error"])

        time.sleep(2)

    result_df = pd.DataFrame(results)

    decided = result_df[
        result_df["prediction"].isin([0, 1])
    ]

    total = len(result_df)

    evaluated = len(decided)

    uncertain = total - evaluated

    correct = int(
        (result_df["evaluation_status"] == "CORRECT").sum()
    )

    total_scams = int(
        (result_df["actual"] == 1).sum()
    )

    detected_scams = int(
        (
            (result_df["actual"] == 1)
            & (result_df["prediction"] == 1)
        ).sum()
    )

    summary = {
        "total_samples": total,
        "evaluated_samples": evaluated,
        "uncertain_samples": uncertain,
        "correct_predictions": correct,
        "coverage": round(evaluated / total * 100, 2),
        "overall_correct_rate": round(correct / total * 100, 2),
        "overall_scam_detection_rate": (
            round(detected_scams / total_scams * 100, 2)
            if total_scams else None
        ),
        "accuracy": None,
        "precision": None,
        "recall": None,
        "f1_score": None,
        "confusion_matrix": None
    }

    if evaluated > 0:

        y_true = decided["actual"]
        y_pred = decided["prediction"]

        summary.update({

            "accuracy": round(
                accuracy_score(y_true, y_pred) * 100,
                2
            ),

            "precision": round(
                precision_score(
                    y_true, y_pred, zero_division=0
                ) * 100,
                2
            ),

            "recall": round(
                recall_score(
                    y_true, y_pred, zero_division=0
                ) * 100,
                2
            ),

            "f1_score": round(
                f1_score(
                    y_true, y_pred, zero_division=0
                ) * 100,
                2
            ),

            "confusion_matrix": confusion_matrix(
                y_true, y_pred,
                labels=[0, 1]
            ).tolist()

        })

    REPORT_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    result_df.to_csv(
        REPORT_FOLDER / "text_evaluation_results.csv",
        index=False
    )

    report_path = (
        REPORT_FOLDER / "text_evaluation_report.json"
    )

    report_path.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    print("\n===== FINAL TEXT EVALUATION REPORT =====")

    print(json.dumps(summary, indent=4))

    print("\nReports saved successfully.")

    return 0 if correct == total else 1


if __name__ == "__main__":

    raise SystemExit(main())
