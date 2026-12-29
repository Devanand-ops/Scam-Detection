import concurrent.futures
import time
import requests


BASE_URL = "http://127.0.0.1:8000"

CONCURRENT_PAYLOADS = [
    {"input_type": "text", "content": "Your OTP is 492011. Never share it with anyone."},
    {"input_type": "text", "content": "You won Rs 5,00,000! Pay Rs 999 processing fee to claim."},
    {"input_type": "sms", "content": "Share your OTP immediately to prevent bank account suspension."},
    {"input_type": "email", "sender": "hr@example.com", "subject": "Interview", "content": "Your interview is at 10 AM tomorrow. No fee required."},
    {"input_type": "url", "content": "https://www.google.com"},
    {"input_type": "url", "content": "http://paypal-login-verify.example/auth"}
]


def send_request(idx, payload):
    start = time.perf_counter()
    try:
        resp = requests.post(f"{BASE_URL}/api/detect", json=payload, timeout=120)
        elapsed = round(time.perf_counter() - start, 3)
        data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
        return {
            "index": idx,
            "input_type": payload["input_type"],
            "http_status": resp.status_code,
            "backend_status": data.get("status"),
            "classification": (data.get("final_assessment") or {}).get("classification"),
            "elapsed": elapsed
        }
    except Exception as exc:
        return {
            "index": idx,
            "input_type": payload["input_type"],
            "http_status": None,
            "error": type(exc).__name__,
            "elapsed": round(time.perf_counter() - start, 3)
        }


def main():
    print("===== CONCURRENT REQUESTS TEST =====")
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(CONCURRENT_PAYLOADS)) as pool:
        futures = [
            pool.submit(send_request, idx, payload)
            for idx, payload in enumerate(CONCURRENT_PAYLOADS, start=1)
        ]
        results = [f.result() for f in futures]

    passed = 0
    for item in results:
        ok = (
            item.get("http_status") == 200
            and item.get("backend_status") == "SUCCESS"
            and item.get("classification") in {"POTENTIAL_SCAM", "NO_OBVIOUS_WARNING_SIGNS", "UNCERTAIN"}
        )
        if ok:
            passed += 1
        print(item, "-> PASSED" if ok else "-> FAILED")

    print(f"\nPassed: {passed}/{len(results)}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
