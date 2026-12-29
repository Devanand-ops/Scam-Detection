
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
    PROJECT_ROOT /
    "data" /
    "evaluation" /
    "url_dataset.csv"
)

REPORT_FOLDER = PROJECT_ROOT / "reports"


def convert_prediction(assessment):

    if assessment.get("analysis_complete") is not True:
        return -1

    classification = str(
        assessment.get("classification", "")
    ).strip().upper()

    if classification == "POTENTIAL_SCAM":
        return 1

    if classification == "NO_OBVIOUS_WARNING_SIGNS":
        return 0

    return -1


def evaluate_url(url):

    start = time.perf_counter()

    result = {
        "prediction": -1,
        "classification": "UNCERTAIN",
        "risk_level": "UNKNOWN",
        "risk_score": None,
        "error": None
    }

    try:

        response = requests.post(
            API_URL,
            json={
                "input_type": "url",
                "content": url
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

        print("\n===== DEBUG INFORMATION =====")

        print("Backend Status:", data.get("status"))

        print(
            "Classification:",
            assessment.get("classification")
        )

        print(
            "Analysis Complete:",
            assessment.get("analysis_complete")
        )

        print(
            "Explanation:",
            assessment.get("explanation")
        )

        print("=============================")

        result["classification"] = assessment.get(
            "classification", "UNCERTAIN"
        )

        result["risk_level"] = assessment.get(
            "risk_level", "UNKNOWN"
        )

        result["risk_score"] = assessment.get(
            "risk_score"
        )

        if data.get("status") == "SUCCESS":

            result["prediction"] = convert_prediction(
                assessment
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

    print("===== URL DETECTION EVALUATION =====")

    if not DATASET_PATH.exists():

        print("Dataset not found:", DATASET_PATH)

        return 1

    dataset = pd.read_csv(DATASET_PATH)

    if dataset.empty:

        print("Dataset is empty.")

        return 1

    if not dataset["label"].isin([0, 1]).all():

        print("Invalid dataset labels.")

        return 1

    results = []

    for index, row in dataset.iterrows():

        url = row["content"]

        actual = int(row["label"])

        print(
            f"\nTesting {index + 1}/{len(dataset)}",
            flush=True
        )

        print("URL:", url)

        result = evaluate_url(url)

        predicted = result["prediction"]

        if predicted == -1:

            status = "UNCERTAIN"

        elif actual == predicted:

            status = "CORRECT"

        else:

            status = "INCORRECT"

        record = {
            "id": row["id"],
            "url": url,
            "actual": actual,
            **result,
            "evaluation_status": status
        }

        results.append(record)

        print("Actual:", actual)
        print("Predicted:", predicted)
        print("Risk Level:", result["risk_level"])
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

    summary = {
        "total_samples": total,
        "evaluated_samples": evaluated,
        "uncertain_samples": uncertain,
        "correct_predictions": correct,
        "coverage": round(evaluated / total * 100, 2),
        "overall_correct_rate": round(correct / total * 100, 2),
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
                    y_true,
                    y_pred,
                    zero_division=0
                ) * 100,
                2
            ),

            "recall": round(
                recall_score(
                    y_true,
                    y_pred,
                    zero_division=0
                ) * 100,
                2
            ),

            "f1_score": round(
                f1_score(
                    y_true,
                    y_pred,
                    zero_division=0
                ) * 100,
                2
            ),

            "confusion_matrix": confusion_matrix(
                y_true,
                y_pred,
                labels=[0, 1]
            ).tolist()

        })

    REPORT_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    result_df.to_csv(
        REPORT_FOLDER / "url_evaluation_results.csv",
        index=False
    )

    report_path = (
        REPORT_FOLDER /
        "url_evaluation_report.json"
    )

    report_path.write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    print("\n===== FINAL URL EVALUATION REPORT =====")

    print(json.dumps(summary, indent=4))

    print("\nReports saved successfully.")

    return 0 if uncertain == 0 else 1


if __name__ == "__main__":

    raise SystemExit(main())
