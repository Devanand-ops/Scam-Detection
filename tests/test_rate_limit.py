
import requests


API_URL = "http://127.0.0.1:8000/api/detect"


def main():

    print("===== RATE LIMIT TEST =====")

    statuses = []

    for i in range(1, 7):

        response = requests.post(
            API_URL,
            json={
                "input_type": "url",
                "content": "http://localhost"
            },
            timeout=15
        )

        statuses.append(response.status_code)

        print(
            f"Request {i}: "
            f"HTTP {response.status_code}"
        )

    expected = [400, 400, 400, 400, 400, 429]

    print("\n===== FINAL REPORT =====")

    if statuses == expected:

        print("Rate limiting: PASSED")

        return 0

    print("Rate limiting: FAILED")
    print("Expected:", expected)
    print("Actual:", statuses)

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
