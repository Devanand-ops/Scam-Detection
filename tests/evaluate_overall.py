
import json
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

REPORT_FOLDER = PROJECT_ROOT / "reports"

MODULES = ["url", "sms", "email", "text"]


def percentage(numerator, denominator):

    if denominator == 0:
        return None

    return round(
        numerator / denominator * 100,
        2
    )


def calculate_metrics(dataframe):

    total = len(dataframe)

    decided = dataframe[
        dataframe["prediction"].isin([0, 1])
    ]

    evaluated = len(decided)

    uncertain = total - evaluated

    correct = int(
        (
            decided["actual"]
            == decided["prediction"]
        ).sum()
    )

    incorrect = evaluated - correct

    total_scams = int(
        (dataframe["actual"] == 1).sum()
    )

    detected_scams = int(
        (
            (dataframe["actual"] == 1)
            & (dataframe["prediction"] == 1)
        ).sum()
    )

    uncertain_scams = int(
        (
            (dataframe["actual"] == 1)
            & (dataframe["prediction"] == -1)
        ).sum()
    )

    metrics = {
        "total_samples": total,
        "evaluated_samples": evaluated,
        "correct_predictions": correct,
        "incorrect_predictions": incorrect,
        "uncertain_samples": uncertain,

        "coverage": percentage(
            evaluated, total
        ),

        "overall_correct_rate": percentage(
            correct, total
        ),

        "overall_scam_detection_rate": percentage(
            detected_scams, total_scams
        ),

        "uncertain_scam_samples": uncertain_scams,

        "accuracy": None,
        "precision": None,
        "recall": None,
        "f1_score": None,
        "confusion_matrix": None,
        "average_response_time": None
    }

    if evaluated > 0:

        y_true = decided["actual"]

        y_pred = decided["prediction"]

        metrics["accuracy"] = round(
            accuracy_score(y_true, y_pred) * 100,
            2
        )

        if (y_pred == 1).any():

            metrics["precision"] = round(
                precision_score(
                    y_true,
                    y_pred,
                    zero_division=0
                ) * 100,
                2
            )

        if (y_true == 1).any():

            metrics["recall"] = round(
                recall_score(
                    y_true,
                    y_pred,
                    zero_division=0
                ) * 100,
                2
            )

        if ((y_true == 1) | (y_pred == 1)).any():

            metrics["f1_score"] = round(
                f1_score(
                    y_true,
                    y_pred,
                    zero_division=0
                ) * 100,
                2
            )

        metrics["confusion_matrix"] = (
            confusion_matrix(
                y_true,
                y_pred,
                labels=[0, 1]
            ).tolist()
        )

    if "response_time" in dataframe.columns:

        response_times = pd.to_numeric(
            dataframe["response_time"],
            errors="coerce"
        ).dropna()

        if not response_times.empty:

            metrics["average_response_time"] = round(
                float(response_times.mean()),
                3
            )

    return metrics


def main():

    print("===== OVERALL SYSTEM EVALUATION =====")

    all_results = []

    module_reports = {}

    for module in MODULES:

        file_path = (
            REPORT_FOLDER /
            f"{module}_evaluation_results.csv"
        )

        if not file_path.exists():

            print("Missing report:", file_path)

            return 1

        dataframe = pd.read_csv(file_path)

        if dataframe.empty:

            print("Empty report:", file_path)

            return 1

        required_columns = {
            "actual",
            "prediction"
        }

        if not required_columns.issubset(
            dataframe.columns
        ):

            print("Invalid report columns:", file_path)

            return 1

        if not dataframe["actual"].isin([0, 1]).all():

            print("Invalid actual labels:", file_path)

            return 1

        if not dataframe["prediction"].isin(
            [-1, 0, 1]
        ).all():

            print("Invalid predictions:", file_path)

            return 1

        dataframe["module"] = module

        metrics = calculate_metrics(dataframe)

        module_reports[module] = metrics

        all_results.append(dataframe)

        print(f"\n===== {module.upper()} RESULTS =====")

        print(json.dumps(metrics, indent=4))

    combined = pd.concat(
        all_results,
        ignore_index=True
    )

    overall_metrics = calculate_metrics(combined)

    final_report = {
        "project": "ScamShield AI",
        "evaluation_type": "Independent evaluation (100 samples, 0 overlap with training/KB)",
        "module_results": module_reports,
        "overall_results": overall_metrics
    }

    combined.to_csv(
        REPORT_FOLDER /
        "overall_evaluation_results.csv",
        index=False
    )

    comparison = pd.DataFrame([
        {
            "module": module.upper(),
            **metrics
        }
        for module, metrics in module_reports.items()
    ])

    comparison.to_csv(
        REPORT_FOLDER /
        "module_comparison.csv",
        index=False
    )

    report_path = (
        REPORT_FOLDER /
        "overall_evaluation_report.json"
    )

    report_path.write_text(
        json.dumps(
            final_report,
            indent=4,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    print("\n===== FINAL OVERALL REPORT =====")

    print(json.dumps(overall_metrics, indent=4))

    print("\nAll evaluation reports generated!")

    print("Saved to:", REPORT_FOLDER)

    return 0


if __name__ == "__main__":

    raise SystemExit(main())
