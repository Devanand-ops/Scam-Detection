
import json

from pathlib import Path

from src.core.assessment_validator import (
    validate_assessment
)


ROOT = Path(__file__).resolve().parents[1]

REPORT = (
    ROOT / "reports" /
    "url_diagnostic_report.json"
)


def main():

    if not REPORT.exists():

        print("URL diagnostic report not found.")

        print("Run tests.diagnose_url first.")

        return 1

    results = json.loads(
        REPORT.read_text(encoding="utf-8")
    )

    invalid_count = 0

    for item in results:

        print("\n" + "=" * 50)

        print("URL:", item.get("url"))

        assessment = item.get(
            "final_assessment"
        )

        validation = validate_assessment(
            assessment
        )

        print(
            json.dumps(
                validation,
                indent=4
            )
        )

        if not validation["valid"]:

            invalid_count += 1

    print("\nTotal samples:", len(results))

    print("Invalid assessments:", invalid_count)

    return 1 if invalid_count else 0


if __name__ == "__main__":

    raise SystemExit(main())
