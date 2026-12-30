import base64
from collections import deque
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
from threading import Lock
import time
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


TOKEN_TTL_SECONDS = 7200
_EPHEMERAL_SECRET = secrets.token_hex(32)
_REVOKED_TOKENS = set()
_RECENT_SCANS = deque(maxlen=50)
_AUTH_LOCK = Lock()


def _get_signing_secret():
    return (
        os.getenv("ADMIN_SESSION_SECRET")
        or os.getenv("ADMIN_PASSWORD")
        or _EPHEMERAL_SECRET
    ).encode("utf-8")


def get_configured_admin_credentials():
    username = os.getenv("ADMIN_USERNAME", "admin").strip() or "admin"
    password = os.getenv("ADMIN_PASSWORD", "")
    return username, password


def authenticate_admin(username, password):
    expected_user, expected_pass = get_configured_admin_credentials()
    if not expected_pass:
        raise RuntimeError("ADMIN_PASSWORD is not configured on the server.")

    user_ok = hmac.compare_digest(str(username or "").strip(), expected_user)
    pass_ok = hmac.compare_digest(str(password or ""), expected_pass)
    if not (user_ok and pass_ok):
        return None

    now = int(time.time())
    payload = {
        "sub": expected_user,
        "iat": now,
        "exp": now + TOKEN_TTL_SECONDS,
        "jti": secrets.token_hex(12)
    }
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("ascii").rstrip("=")
    sig = hmac.new(_get_signing_secret(), payload_b64.encode("ascii"), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
    return {
        "access_token": f"{payload_b64}.{sig_b64}",
        "token_type": "bearer",
        "expires_in": TOKEN_TTL_SECONDS,
        "username": expected_user
    }


def verify_admin_token(token):
    if not token or "." not in token:
        return None

    with _AUTH_LOCK:
        if token in _REVOKED_TOKENS:
            return None

    try:
        payload_b64, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(
            _get_signing_secret(),
            payload_b64.encode("ascii"),
            hashlib.sha256
        ).digest()
        expected_sig_b64 = base64.urlsafe_b64encode(expected_sig).decode("ascii").rstrip("=")
        if not hmac.compare_digest(sig_b64, expected_sig_b64):
            return None

        padded = payload_b64 + "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def revoke_admin_token(token):
    if token:
        with _AUTH_LOCK:
            _REVOKED_TOKENS.add(token)


def record_scan_event(input_type, result, response_time_ms):
    assessment = (result or {}).get("final_assessment") or {}
    entry = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "input_type": input_type,
        "status": (result or {}).get("status", "UNKNOWN"),
        "classification": assessment.get("classification", "UNCERTAIN"),
        "risk_level": assessment.get("risk_level", "UNKNOWN"),
        "risk_score": assessment.get("risk_score"),
        "degraded_mode": bool((result or {}).get("degraded_mode", False)),
        "response_time_ms": round(float(response_time_ms), 1)
    }
    with _AUTH_LOCK:
        _RECENT_SCANS.appendleft(entry)


def get_recent_scans():
    with _AUTH_LOCK:
        return list(_RECENT_SCANS)
