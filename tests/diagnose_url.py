
import json
import time
import requests

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_FOLDER = PROJECT_ROOT / "reports"

API_URL = "http://127.0.0.1:8000/api/detect"


TEST_URLS = [
    "https://account-unblock.example/login",
    "https://bank-kyc-update.example/verify",
    "https://github.com",
    "https://www.google.com"
]


def diagnose_url(url):

    start = time.perf_counter()

    result = {
        "url": url,
        "http_status": None,
        "backend_status": None,
        "traditional_detection": None,
        "ai_assessment": None,
        "final_assessment": None,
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

        result["backend_status"] = data.get(
            "status"
        )

        result["traditional_detection"] = data.get(
            "traditional_detection"
        )

        result["ai_assessment"] = data.get(
            "ai_assessment"
        )

        result["final_assessment"] = data.get(
            "final_assessment"
        )

        rag = data.get("rag_analysis")

        if isinstance(rag, dict):

            result["rag_status"] = rag.get(
                "status"
            )

        return result

    except requests.exceptions.Timeout:

        result["error"] = "REQUEST_TIMEOUT"

        return result

    except requests.exceptions.ConnectionError:

        result["error"] = "BACKEND_CONNECTION_ERROR"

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

    print("===== URL DETECTION DIAGNOSTICS =====")

    results = []

    for url in TEST_URLS:

        print("\n" + "=" * 60)

        print("Testing URL:", url)

        result = diagnose_url(url)

        results.append(result)

        print(
            json.dumps(
                result,
                indent=4,
                ensure_ascii=False
            )
        )

        time.sleep(2)

    REPORT_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    report_path = (
        REPORT_FOLDER /
        "url_diagnostic_report.json"
    )

    report_path.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8"
    )

    print("\n===== DIAGNOSTICS COMPLETED =====")

    print("Report saved to:", report_path)


if __name__ == "__main__":

    main()
