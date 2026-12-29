import concurrent.futures
import requests
from src.core.assessment_validator import validate_assessment

BASE_URL = "http://127.0.0.1:8000"
FRONTEND_URL = "http://127.0.0.1:5173"


def test_cors_and_security_headers():
    preflight = requests.options(
        f"{BASE_URL}/api/detect",
        headers={
            "Origin": FRONTEND_URL,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type"
        },
        timeout=10
    )
    assert preflight.status_code == 200, f"Preflight failed: {preflight.status_code}"
    assert preflight.headers.get("access-control-allow-origin") == FRONTEND_URL

    health = requests.get(f"{BASE_URL}/health", headers={"Origin": FRONTEND_URL}, timeout=10)
    assert health.status_code == 200
    assert health.json().get("status") == "healthy"
    assert health.headers.get("x-content-type-options") == "nosniff"
    assert health.headers.get("x-frame-options") == "DENY"
    print("CORS & security headers: PASSED")


def test_frontend_serving():
    resp = requests.get(FRONTEND_URL, timeout=10)
    assert resp.status_code == 200
    assert "<div id=\"root\">" in resp.text
    print("Frontend dev server communication: PASSED")


def test_all_four_detection_modes_and_risk_indicators():
    cases = [
        ("url", {"input_type": "url", "content": "https://www.google.com"}, "NO_OBVIOUS_WARNING_SIGNS"),
        ("sms", {"input_type": "sms", "content": "Your bank account will be blocked. Share your OTP immediately."}, "POTENTIAL_SCAM"),
        ("email", {"input_type": "email", "sender": "hr@example.com", "subject": "Job Selection", "content": "Pay Rs. 5000 registration fee to receive your appointment letter."}, "POTENTIAL_SCAM"),
        ("text", {"input_type": "text", "content": "Your OTP is 482910. Never share your OTP with anyone."}, "NO_OBVIOUS_WARNING_SIGNS")
    ]
    for mode, payload, expected_cls in cases:
        resp = requests.post(
            f"{BASE_URL}/api/detect",
            json=payload,
            headers={"Origin": FRONTEND_URL},
            timeout=120
        )
        assert resp.status_code == 200, f"{mode} HTTP {resp.status_code}"
        data = resp.json()
        assert data.get("status") == "SUCCESS", f"{mode} status={data.get('status')}"
        fa = data.get("final_assessment") or {}
        assert validate_assessment(fa)["valid"], f"{mode} invalid final_assessment: {fa}"
        assert fa.get("classification") == expected_cls, f"{mode} expected {expected_cls}, got {fa.get('classification')}"
        assert isinstance(fa.get("explanation"), str) and fa["explanation"].strip()
        assert isinstance(data.get("contextual_evidence"), dict), f"{mode} missing contextual_evidence"
        assert isinstance(data.get("retrieved_sources"), list)
        print(f"Mode {mode.upper()} (class={fa['classification']}, risk={fa['risk_level']} {fa['risk_score']}/100): PASSED")


def test_invalid_inputs_and_security_restrictions():
    invalid_cases = [
        ("empty_string", {"input_type": "text", "content": ""}, 422),
        ("whitespace_only", {"input_type": "text", "content": "   \n\t  "}, 400),
        ("oversized", {"input_type": "text", "content": "A" * 10001}, 422),
        ("null_byte", {"input_type": "text", "content": "hello\x00world"}, 400),
        ("ssrf_localhost", {"input_type": "url", "content": "http://localhost/admin"}, 400),
        ("ssrf_private_ip", {"input_type": "url", "content": "http://192.168.1.1/login"}, 400),
        ("ssrf_metadata", {"input_type": "url", "content": "http://169.254.169.254/latest/meta-data"}, 400),
        ("bad_scheme", {"input_type": "url", "content": "file:///etc/passwd"}, 400),
        ("bad_port", {"input_type": "url", "content": "https://example.com:8080"}, 400)
    ]
    for name, payload, expected_status in invalid_cases:
        resp = requests.post(f"{BASE_URL}/api/detect", json=payload, timeout=15)
        assert resp.status_code == expected_status, f"{name}: expected {expected_status}, got {resp.status_code}"
    print(f"Invalid inputs & security restrictions ({len(invalid_cases)} cases): PASSED")


def test_network_failure_handling():
    try:
        requests.post("http://127.0.0.1:8999/api/detect", json={"input_type": "text", "content": "hi"}, timeout=2)
        raise AssertionError("Expected connection error on closed port")
    except requests.ConnectionError:
        print("Network failure detection (closed backend port): PASSED")


def test_concurrent_requests():
    payloads = [
        {"input_type": "text", "content": "Never share your OTP with anyone."},
        {"input_type": "sms", "content": "Pay Rs 999 registration fee for your job offer."},
        {"input_type": "url", "content": "https://github.com"},
        {"input_type": "email", "sender": "team@example.com", "subject": "Meeting", "content": "Weekly sync at 10 AM tomorrow."}
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(requests.post, f"{BASE_URL}/api/detect", json=p, timeout=120)
            for p in payloads
        ]
        responses = [f.result() for f in futures]
    for r in responses:
        assert r.status_code == 200
        assert r.json().get("status") == "SUCCESS"
    print(f"Concurrent requests ({len(payloads)} parallel): PASSED")


def main():
    print("===== 20.10 FINAL INTEGRATION SUITE =====")
    test_cors_and_security_headers()
    test_frontend_serving()
    test_all_four_detection_modes_and_risk_indicators()
    test_invalid_inputs_and_security_restrictions()
    test_network_failure_handling()
    test_concurrent_requests()
    print("\nALL 20.10 INTEGRATION CHECKS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
