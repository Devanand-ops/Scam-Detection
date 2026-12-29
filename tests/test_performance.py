
import time
import json
import requests
import statistics

from pathlib import Path


API_URL = "http://127.0.0.1:8000/api/detect"

REPORT_FOLDER = Path("reports")


TEST_CASES = [

    {
        "name": "Cold Start - Text",
        "input_type": "text",
        "content": (
            "Congratulations! You won Rs. 500000. "
            "Pay Rs. 999 to claim your prize."
        )
    },

    {
        "name": "Warm Request - Text",
        "input_type": "text",
        "content": (
            "Congratulations! You won Rs. 500000. "
            "Pay Rs. 999 to claim your prize."
        )
    },

    {
        "name": "Normal Message",
        "input_type": "text",
        "content": "Our meeting starts tomorrow at 10 AM."
    },

    {
        "name": "SMS Scam",
        "input_type": "sms",
        "content": (
            "Your bank account will be blocked. "
            "Share your OTP to update KYC."
        )
    },

    {
        "name": "Email Scam",
        "input_type": "email",
        "sender": "recruitment@example.com",
        "subject": "Job Selection",
        "content": (
            "Pay Rs. 5000 to receive "
            "your appointment letter."
        )
    },

    {
        "name": "URL Detection",
        "input_type": "url",
        "content": "https://example.com/verify-account"
    }

]


def benchmark(test):

    payload = {
        key: value
        for key, value in test.items()
        if key != "name"
    }

    start = time.perf_counter()

    try:

        response = requests.post(
            API_URL,
            json=payload,
            timeout=180
        )

        elapsed = time.perf_counter() - start

        data = response.json()

        if not isinstance(data, dict):
            data = {}

        assessment = data.get("final_assessment") or {}

        success = (
            response.status_code == 200
            and data.get("status") == "SUCCESS"
            and assessment.get("analysis_complete") is True
            and assessment.get("risk_level")
            in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        )

        return {
            "name": test["name"],
            "input_type": test["input_type"],
            "response_time": round(elapsed, 3),
            "http_status": response.status_code,
            "analysis_status": data.get("status"),
            "risk_level": assessment.get("risk_level"),
            "token_usage": data.get("token_usage"),
            "success": success
        }

    except Exception as error:

        return {
            "name": test["name"],
            "input_type": test["input_type"],
            "response_time": round(
                time.perf_counter() - start, 3
            ),
            "error": type(error).__name__,
            "success": False
        }


def main():

    results = []

    print("===== PERFORMANCE BENCHMARK =====")

    for test in TEST_CASES:

        print("\nTesting:", test["name"], flush=True)

        result = benchmark(test)

        results.append(result)

        print(
            "Response Time:",
            result["response_time"],
            "seconds"
        )

        print("HTTP Status:", result.get("http_status"))

        print("Analysis Status:", result.get("analysis_status"))

        print("Risk Level:", result.get("risk_level"))

        print(
            "Result:",
            "PASSED" if result["success"] else "FAILED"
        )

    successful = [
        item for item in results
        if item["success"]
    ]

    times = [
        item["response_time"]
        for item in successful
    ]

    total = len(results)

    passed = len(successful)

    summary = {
        "total_tests": total,
        "successful_tests": passed,
        "failed_tests": total - passed,
        "success_rate": round(passed / total * 100, 2),
        "average_response_time": (
            round(statistics.mean(times), 3)
            if times else None
        ),
        "minimum_response_time": (
            min(times) if times else None
        ),
        "maximum_response_time": (
            max(times) if times else None
        )
    }

    print("\n===== PERFORMANCE REPORT =====")

    print(json.dumps(summary, indent=4))

    REPORT_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    report = {
        "summary": summary,
        "test_results": results
    }

    report_path = (
        REPORT_FOLDER / "performance_report.json"
    )

    report_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nReport saved to:", report_path)

    return 0 if passed == total else 1


if __name__ == "__main__":

    raise SystemExit(main())
