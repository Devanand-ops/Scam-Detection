
import requests
import time

BASE_URL = "http://127.0.0.1:8000"

TEST_CASES = [
    {
        "name": "Lottery Scam",
        "payload": {
            "input_type": "text",
            "content": "You won Rs. 500000. Pay Rs. 999 to claim your prize."
        },
        "expected_code": 200
    },
    {
        "name": "Normal Message",
        "payload": {
            "input_type": "text",
            "content": "Our meeting starts tomorrow at 10 AM."
        },
        "expected_code": 200
    },
    {
        "name": "SMS Scam",
        "payload": {
            "input_type": "sms",
            "content": "Share your OTP immediately to complete KYC verification."
        },
        "expected_code": 200
    },
    {
        "name": "Email Scam",
        "payload": {
            "input_type": "email",
            "sender": "recruitment@example.com",
            "subject": "Job Offer",
            "content": "Pay Rs. 5000 to receive your appointment letter."
        },
        "expected_code": 200
    },
    {
        "name": "URL Detection",
        "payload": {
            "input_type": "url",
            "content": "https://example.com"
        },
        "expected_code": 200
    },
    {
        "name": "Empty Input",
        "payload": {
            "input_type": "text",
            "content": ""
        },
        "expected_code": 422
    },
    {
        "name": "Invalid Input Type",
        "payload": {
            "input_type": "invalid",
            "content": "Test message"
        },
        "expected_code": 422
    }
]


def run_test(test):

    print("\n" + "-" * 50)
    print("Testing:", test["name"])

    start = time.perf_counter()

    try:

        response = requests.post(
            f"{BASE_URL}/api/detect",
            json=test["payload"],
            timeout=120
        )

        elapsed = time.perf_counter() - start

        print("HTTP Status:", response.status_code)
        print(f"Response Time: {elapsed:.2f} seconds")

        if response.status_code != test["expected_code"]:
            print("Result: FAILED")
            return False

        if response.status_code == 200:

            result = response.json()

            print("Analysis Status:", result.get("status"))

            if result.get("status") != "SUCCESS":
                print("Result: FAILED - Incomplete analysis")
                return False

            analysis = result.get("ai_assessment")

            if not isinstance(analysis, dict):
                print("Result: FAILED - Missing AI assessment")
                return False

            print("Classification:", analysis.get("classification"))
            print("Scam Type:", analysis.get("scam_type"))
            print("Risk Level:", analysis.get("risk_level"))

            sources = result.get("retrieved_sources")

            if not isinstance(sources, list):
                print("Result: FAILED - Invalid RAG response")
                return False

            if not sources:
                print("No relevant RAG sources retrieved.")
            else:
                print("RAG Sources:", len(sources))

            print("RAG Sources:", len(sources))

            if analysis.get("classification") not in {
                "POTENTIAL_SCAM",
                "NO_OBVIOUS_WARNING_SIGNS",
                "UNCERTAIN"
            }:
                print("Result: FAILED - Invalid classification")
                return False

            traditional = result.get("traditional_detection")

            if test["payload"]["input_type"] != "text":
                if not isinstance(traditional, dict):
                    print("Result: FAILED - Missing detector evidence")
                    return False

                if traditional.get("status") == "ERROR":
                    print("Result: FAILED - Traditional detector error")
                    return False

        print("Result: PASSED")
        return True

    except (requests.RequestException, ValueError) as error:

        print("Error:", type(error).__name__)
        print("Result: FAILED")
        return False


def main():

    print("=" * 50)
    print("SCAMSHIELD AI - INTEGRATION TEST")
    print("=" * 50)

    passed = 0

    for test in TEST_CASES:
        if run_test(test):
            passed += 1

    total = len(TEST_CASES)
    failed = total - passed

    print("\n" + "=" * 50)
    print("FINAL TEST REPORT")
    print("=" * 50)

    print("Total Tests:", total)
    print("Passed:", passed)
    print("Failed:", failed)
    print(f"Pass Rate: {passed / total * 100:.2f}%")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
