import os
import sys
import requests


def main():
    backend_url = (sys.argv[1] if len(sys.argv) > 1 else os.getenv("PUBLIC_BACKEND_URL", "")).rstrip("/")
    frontend_url = (sys.argv[2] if len(sys.argv) > 2 else os.getenv("PUBLIC_FRONTEND_URL", "")).rstrip("/")

    if not backend_url or not frontend_url:
        print("Usage: python -m tests.test_public_deployment <backend_https_url> <frontend_https_url>")
        return 1

    assert backend_url.startswith("https://"), f"Backend must use HTTPS: {backend_url}"
    assert frontend_url.startswith("https://"), f"Frontend must use HTTPS: {frontend_url}"

    print("===== PUBLIC DEPLOYMENT VERIFICATION =====")

    fe = requests.get(frontend_url, timeout=20)
    assert fe.status_code == 200, f"Frontend HTTP {fe.status_code}"
    assert fe.headers.get("x-content-type-options") == "nosniff"
    assert fe.headers.get("x-frame-options") == "DENY"
    print("Frontend HTTPS & security headers: PASSED")

    health = requests.get(f"{backend_url}/health", headers={"Origin": frontend_url}, timeout=20)
    assert health.status_code == 200, f"Backend /health HTTP {health.status_code}"
    assert health.json().get("status") == "healthy"
    assert health.headers.get("x-content-type-options") == "nosniff"
    assert health.headers.get("x-frame-options") == "DENY"
    print("Backend HTTPS /health & security headers:", health.json())

    preflight = requests.options(
        f"{backend_url}/api/detect",
        headers={
            "Origin": frontend_url,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type"
        },
        timeout=20
    )
    assert preflight.status_code == 200, f"CORS preflight failed: {preflight.status_code}"
    assert preflight.headers.get("access-control-allow-origin") == frontend_url
    print("Production CORS preflight: PASSED")

    for payload in [
        {"input_type": "text", "content": "Your OTP is 482910. Never share your OTP with anyone."},
        {"input_type": "sms", "content": "Your bank account will be blocked. Share your OTP immediately."},
        {"input_type": "url", "content": "https://www.google.com"}
    ]:
        res = requests.post(
            f"{backend_url}/api/detect",
            json=payload,
            headers={"Origin": frontend_url},
            timeout=120
        )
        assert res.status_code == 200, f"{payload['input_type']} failed: {res.status_code}"
        data = res.json()
        assert data.get("status") == "SUCCESS"
        assert data.get("final_assessment", {}).get("classification") in {
            "POTENTIAL_SCAM", "NO_OBVIOUS_WARNING_SIGNS", "UNCERTAIN"
        }
        print(f"Public {payload['input_type'].upper()} check -> {data['final_assessment']['classification']}: PASSED")

    ssrf = requests.post(
        f"{backend_url}/api/detect",
        json={"input_type": "url", "content": "http://localhost"},
        headers={"Origin": frontend_url},
        timeout=20
    )
    assert ssrf.status_code == 400
    print("Public SSRF block (http://localhost -> 400): PASSED")

    print("\nALL PUBLIC DEPLOYMENT CHECKS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
