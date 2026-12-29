
import logging
import os
import random
import time
from pathlib import Path
from dotenv import load_dotenv
import groq
from groq import Groq

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env", override=True)

logger = logging.getLogger(__name__)

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing in .env")

DEFAULT_TIMEOUT_SECONDS = 45.0
DEFAULT_MAX_RETRIES = 3
DEFAULT_BASE_DELAY_SECONDS = 1.0
DEFAULT_MAX_DELAY_SECONDS = 16.0

client = Groq(
    api_key=api_key,
    timeout=DEFAULT_TIMEOUT_SECONDS,
    max_retries=0
)


def _extract_retry_after(error, max_delay):
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", None)
    if not headers:
        return None
    retry_after = headers.get("retry-after") or headers.get("Retry-After")
    if retry_after is None:
        return None
    try:
        seconds = float(retry_after)
        if seconds >= 0:
            return min(seconds, max_delay)
    except (TypeError, ValueError):
        return None
    return None


def _is_daily_quota_error(error):
    msg = str(error).lower()
    return (
        "requests per day" in msg
        or "(rpd)" in msg
        or "tokens per day" in msg
        or "(tpd)" in msg
    )


def _classify_groq_error(error, max_delay=DEFAULT_MAX_DELAY_SECONDS):
    if isinstance(error, (groq.APITimeoutError, groq.Timeout, TimeoutError)):
        return "TIMEOUT", True

    if isinstance(error, groq.RateLimitError):
        if _is_daily_quota_error(error):
            return "RATE_LIMIT", False
        retry_after = _extract_retry_after(error, max_delay * 10)
        if retry_after is not None and retry_after > max_delay:
            return "RATE_LIMIT", False
        return "RATE_LIMIT", True

    if isinstance(error, groq.APIConnectionError):
        return "CONNECTION_ERROR", True

    if isinstance(error, groq.InternalServerError):
        return "SERVER_ERROR", True

    if isinstance(error, groq.APIStatusError):
        status_code = getattr(error, "status_code", None)
        if status_code == 429:
            if _is_daily_quota_error(error):
                return "RATE_LIMIT", False
            return "RATE_LIMIT", True
        if status_code is not None and status_code >= 500:
            return "SERVER_ERROR", True
        return "API_ERROR", False

    return "API_ERROR", False


def _get_configured_fallback_models(primary_model, fallback_models=None):
    if fallback_models is not None:
        raw = fallback_models
    else:
        env_val = os.getenv("GROQ_FALLBACK_MODELS", "")
        raw = [m.strip() for m in env_val.split(",") if m.strip()]
    return [m for m in raw if m and m != primary_model]


def call_groq_with_retry(
    *,
    messages,
    model,
    temperature=0.1,
    max_completion_tokens=3000,
    response_format=None,
    max_retries=DEFAULT_MAX_RETRIES,
    base_delay=DEFAULT_BASE_DELAY_SECONDS,
    max_delay=DEFAULT_MAX_DELAY_SECONDS,
    timeout=DEFAULT_TIMEOUT_SECONDS,
    fallback_models=None,
    groq_client=None,
    sleep_fn=time.sleep
):
    """Call Groq chat completions with bounded retry, exponential backoff, and optional fallback models."""
    active_client = groq_client or client
    max_attempts = max(1, int(max_retries) + 1)
    models_to_try = [model] + _get_configured_fallback_models(model, fallback_models)
    total_attempts = 0
    last_error = None

    for candidate_model in models_to_try:
        for attempt in range(1, max_attempts + 1):
            total_attempts += 1
            try:
                kwargs = {
                    "model": candidate_model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_completion_tokens": max_completion_tokens,
                    "timeout": timeout
                }
                if response_format is not None:
                    kwargs["response_format"] = response_format

                response = active_client.chat.completions.create(**kwargs)
                return {
                    "status": "SUCCESS",
                    "response": response,
                    "model_used": candidate_model,
                    "attempts": total_attempts
                }

            except Exception as error:
                error_type, retryable = _classify_groq_error(error, max_delay=max_delay)
                logger.warning(
                    "Groq request failed (model=%s, attempt %d/%d, type=%s, retryable=%s): %s",
                    candidate_model,
                    attempt,
                    max_attempts,
                    error_type,
                    retryable,
                    type(error).__name__
                )
                last_error = {
                    "status": "ERROR",
                    "error_type": error_type,
                    "retryable": retryable,
                    "attempts": total_attempts,
                    "message": str(error)
                }

                if not retryable or attempt >= max_attempts:
                    break

                retry_after = _extract_retry_after(error, max_delay)
                if retry_after is not None:
                    delay = retry_after
                else:
                    backoff = min(max_delay, base_delay * (2 ** (attempt - 1)))
                    jitter = random.uniform(0.0, min(0.25, backoff * 0.25))
                    delay = min(max_delay, backoff + jitter)

                sleep_fn(delay)

        # Only fail over to fallback model on rate-limit, quota/413, timeout, connection, or server errors
        is_tpm_too_large = (
            last_error
            and "413" in last_error.get("message", "")
        )
        if last_error and not is_tpm_too_large and last_error["error_type"] not in {
            "RATE_LIMIT", "TIMEOUT", "CONNECTION_ERROR", "SERVER_ERROR"
        }:
            return last_error

    return last_error


def get_available_models():
    models = client.models.list()
    return [model.id for model in models.data]


if __name__ == "__main__":

    print("Configured model:", repr(os.getenv("GROQ_MODEL")))

    print("\nConnecting to Groq API...")

    models = get_available_models()

    print("\nAvailable Models:\n")

    for model in models:
        print(model)

    print("\nGroq API connected successfully!")
