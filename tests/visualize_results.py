
import json
import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_FOLDER = PROJECT_ROOT / "reports"

GRAPH_FOLDER = REPORT_FOLDER / "graphs"

MODULES = ["url", "sms", "email", "text"]


def save_graph(filename):

    plt.tight_layout()

    path = GRAPH_FOLDER / filename

    plt.savefig(
        path,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    print("Graph saved:", filename)


# 1. Confusion matrix

def plot_confusion_matrix(data, title, filename):

    matrix = np.zeros((2, 3), dtype=int)

    for i, actual in enumerate([0, 1]):

        for j, predicted in enumerate([0, 1, -1]):

            matrix[i, j] = int(
                (
                    (data["actual"] == actual)
                    & (data["prediction"] == predicted)
                ).sum()
            )

    fig, ax = plt.subplots(figsize=(8, 5))

    image = ax.imshow(matrix, cmap="Blues")

    fig.colorbar(image, ax=ax)

    ax.set_xticks([0, 1, 2])

    ax.set_xticklabels([
        "Legitimate",
        "Scam",
        "Uncertain"
    ])

    ax.set_yticks([0, 1])

    ax.set_yticklabels([
        "Legitimate",
        "Scam"
    ])

    ax.set_xlabel("Predicted Classification")

    ax.set_ylabel("Actual Classification")

    ax.set_title(title)

    threshold = matrix.max() / 2

    for i in range(2):

        for j in range(3):

            ax.text(
                j,
                i,
                str(matrix[i, j]),
                ha="center",
                va="center",
                fontsize=18,
                color=(
                    "white"
                    if matrix[i, j] > threshold
                    else "black"
                )
            )

    save_graph(filename)


# 2. Accuracy comparison

def plot_accuracy_comparison(module_reports):

    names = [module.upper() for module in MODULES]

    metrics = [
        ("accuracy", "Conditional Accuracy"),
        ("coverage", "Coverage"),
        ("overall_correct_rate", "Overall Correct Rate")
    ]

    x = np.arange(len(names))

    width = 0.25

    plt.figure(figsize=(10, 6))

    for index, (key, label) in enumerate(metrics):

        values = [
            module_reports[module].get(key)
            for module in MODULES
        ]

        values = [
            np.nan if value is None else value
            for value in values
        ]

        plt.bar(
            x + (index - 1) * width,
            values,
            width,
            label=label
        )

    plt.xticks(x, names)

    plt.ylabel("Percentage (%)")

    plt.xlabel("Detection Module")

    plt.title("Detection Module Performance Comparison")

    plt.ylim(0, 110)

    plt.legend()

    plt.grid(axis="y", alpha=0.3)

    save_graph("accuracy_comparison.png")


# 3. Precision, Recall and F1-score

def plot_classification_metrics(module_reports):

    names = [module.upper() for module in MODULES]

    metrics = [
        ("precision", "Precision"),
        ("recall", "Recall"),
        ("f1_score", "F1-Score")
    ]

    x = np.arange(len(names))

    width = 0.25

    plt.figure(figsize=(10, 6))

    for index, (key, label) in enumerate(metrics):

        values = [
            module_reports[module].get(key)
            for module in MODULES
        ]

        values = [
            np.nan if value is None else value
            for value in values
        ]

        plt.bar(
            x + (index - 1) * width,
            values,
            width,
            label=label
        )

    plt.xticks(x, names)

    plt.ylabel("Percentage (%)")

    plt.xlabel("Detection Module")

    plt.title("Conditional Classification Metrics")

    plt.ylim(0, 110)

    plt.legend()

    plt.grid(axis="y", alpha=0.3)

    save_graph("classification_metrics.png")


# 4. Prediction distribution

def plot_prediction_distribution(overall):

    labels = [
        "Correct",
        "Incorrect",
        "Uncertain"
    ]

    values = [
        overall["correct_predictions"],
        overall["incorrect_predictions"],
        overall["uncertain_samples"]
    ]

    plt.figure(figsize=(8, 6))

    plt.pie(
        values,
        labels=labels,
        autopct="%1.1f%%",
        startangle=90,
        colors=[
            "#22c55e",
            "#ef4444",
            "#f59e0b"
        ]
    )

    plt.title("Overall Prediction Distribution")

    save_graph("prediction_distribution.png")


# 5. Response time comparison

def plot_response_times(module_reports):

    names = [module.upper() for module in MODULES]

    values = [
        module_reports[module].get(
            "average_response_time"
        )
        for module in MODULES
    ]

    values = [
        np.nan if value is None else value
        for value in values
    ]

    plt.figure(figsize=(9, 6))

    bars = plt.bar(names, values)

    for bar, value in zip(bars, values):

        if np.isfinite(value):

            plt.text(
                bar.get_x() + bar.get_width() / 2,
                value,
                f"{value:.2f}s",
                ha="center",
                va="bottom"
            )

    plt.ylabel("Average Response Time (Seconds)")

    plt.xlabel("Detection Module")

    plt.title("Detection Response Time Comparison")

    plt.grid(axis="y", alpha=0.3)

    save_graph("response_time_comparison.png")


# Main function

def main():

    print("===== PERFORMANCE VISUALIZATION =====")

    report_path = (
        REPORT_FOLDER /
        "overall_evaluation_report.json"
    )

    results_path = (
        REPORT_FOLDER /
        "overall_evaluation_results.csv"
    )

    if not report_path.exists():

        print("Overall evaluation report not found.")

        return 1

    if not results_path.exists():

        print("Overall evaluation results not found.")

        return 1

    report = json.loads(
        report_path.read_text(encoding="utf-8")
    )

    results = pd.read_csv(results_path)

    if results.empty:

        print("Evaluation results are empty.")

        return 1

    required = {"actual", "prediction", "module"}

    if not required.issubset(results.columns):

        print("Invalid evaluation result columns.")

        return 1

    if not results["actual"].isin([0, 1]).all():

        print("Invalid actual labels.")

        return 1

    if not results["prediction"].isin([-1, 0, 1]).all():

        print("Invalid prediction labels.")

        return 1

    if set(results["module"]) != set(MODULES):

        print("One or more module results are missing.")

        return 1

    GRAPH_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    module_reports = report["module_results"]

    overall = report["overall_results"]

    # Overall confusion matrix

    plot_confusion_matrix(
        results,
        "Overall Confusion Matrix",
        "overall_confusion_matrix.png"
    )

    # Individual confusion matrices

    for module in MODULES:

        module_data = results[
            results["module"] == module
        ]

        plot_confusion_matrix(
            module_data,
            f"{module.upper()} Confusion Matrix",
            f"{module}_confusion_matrix.png"
        )

    # Performance graphs

    plot_accuracy_comparison(module_reports)

    plot_classification_metrics(module_reports)

    plot_prediction_distribution(overall)

    plot_response_times(module_reports)

    print("\n===== VISUALIZATION COMPLETED =====")

    print("Total graphs generated: 9")

    print("Graphs saved to:", GRAPH_FOLDER)

    return 0


if __name__ == "__main__":

    raise SystemExit(main())
