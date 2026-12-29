import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT_FOLDER = PROJECT_ROOT / "reports"
GRAPH_FOLDER = REPORT_FOLDER / "graphs"


def main():
    baseline_path = REPORT_FOLDER / "overall_baseline_report.json"
    improved_path = REPORT_FOLDER / "overall_evaluation_report.json"
    rag_baseline_path = REPORT_FOLDER / "rag_baseline_report.json"
    rag_improved_path = REPORT_FOLDER / "rag_evaluation_report.json"

    if not baseline_path.exists() or not improved_path.exists():
        print("Missing baseline or improved overall evaluation report.")
        return 1

    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    improved = json.loads(improved_path.read_text(encoding="utf-8"))

    rows = []
    for scope in ["url", "sms", "email", "text", "overall"]:
        b_data = (
            baseline["overall_results"]
            if scope == "overall"
            else baseline["module_results"][scope]
        )
        i_data = (
            improved["overall_results"]
            if scope == "overall"
            else improved["module_results"][scope]
        )
        for metric in [
            "accuracy",
            "precision",
            "recall",
            "f1_score",
            "coverage",
            "overall_correct_rate",
            "average_response_time"
        ]:
            b_val = b_data.get(metric)
            i_val = i_data.get(metric)
            delta = (
                round(i_val - b_val, 3)
                if isinstance(b_val, (int, float)) and isinstance(i_val, (int, float))
                else None
            )
            rows.append({
                "scope": scope.upper(),
                "metric": metric,
                "baseline": b_val,
                "improved": i_val,
                "delta": delta
            })

    rag_comparison = None
    if rag_baseline_path.exists() and rag_improved_path.exists():
        rb = json.loads(rag_baseline_path.read_text(encoding="utf-8"))["summary"]
        ri = json.loads(rag_improved_path.read_text(encoding="utf-8"))["summary"]
        rag_comparison = {
            "baseline": rb,
            "improved": ri,
            "precision_at_3_delta": round(
                ri["mean_precision_at_3"] - rb["mean_precision_at_3"], 2
            ),
            "indexed_chunks_delta": ri["indexed_chunks"] - rb["indexed_chunks"]
        }

    comparison_df = pd.DataFrame(rows)
    comparison_df.to_csv(
        REPORT_FOLDER / "baseline_vs_improved_comparison.csv",
        index=False
    )

    output = {
        "overall_comparison": rows,
        "rag_comparison": rag_comparison
    }
    (REPORT_FOLDER / "baseline_vs_improved_comparison.json").write_text(
        json.dumps(output, indent=4),
        encoding="utf-8"
    )

    # Generate comparison chart
    GRAPH_FOLDER.mkdir(parents=True, exist_ok=True)
    b_overall = baseline["overall_results"]
    i_overall = improved["overall_results"]

    chart_metrics = [
        ("accuracy", "Accuracy"),
        ("precision", "Precision"),
        ("recall", "Recall"),
        ("f1_score", "F1-Score"),
        ("coverage", "Coverage"),
        ("overall_correct_rate", "Overall Correct")
    ]
    labels = [label for _, label in chart_metrics]
    b_vals = [b_overall.get(k) or 0 for k, _ in chart_metrics]
    i_vals = [i_overall.get(k) or 0 for k, _ in chart_metrics]

    x = np.arange(len(labels))
    width = 0.35

    plt.figure(figsize=(11, 6))
    plt.bar(x - width / 2, b_vals, width, label=f"Baseline (n={b_overall['total_samples']})", color="#94a3b8")
    plt.bar(x + width / 2, i_vals, width, label=f"Improved (n={i_overall['total_samples']})", color="#0284c7")
    plt.xticks(x, labels)
    plt.ylabel("Percentage (%)")
    plt.ylim(0, 112)
    plt.title("Baseline vs Improved Detection Performance")
    plt.legend()
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(GRAPH_FOLDER / "baseline_vs_improved.png", dpi=300, bbox_inches="tight")
    plt.close()

    print("===== BASELINE VS IMPROVED COMPARISON =====")
    print(comparison_df.to_string(index=False))
    if rag_comparison:
        print("\nRAG Precision@3:", rag_comparison["baseline"]["mean_precision_at_3"], "->", rag_comparison["improved"]["mean_precision_at_3"])
    print("Graph saved: baseline_vs_improved.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
