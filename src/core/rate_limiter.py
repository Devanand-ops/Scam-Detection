import os
from slowapi import Limiter
from slowapi.util import get_remote_address


DETECTION_RATE_LIMIT = os.getenv("DETECTION_RATE_LIMIT", "30/minute")
RATE_LIMIT_STORAGE_URI = os.getenv("RATE_LIMIT_STORAGE_URI", "memory://")


def get_client_ip(request):
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return get_remote_address(request)


limiter = Limiter(
    key_func=get_client_ip,
    storage_uri=RATE_LIMIT_STORAGE_URI
)