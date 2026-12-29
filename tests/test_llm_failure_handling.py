import json
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import groq
import httpx

from src.core.assessment_validator import validate_assessment
from src.hybrid_detector import detect_hybrid_scam
from src.llm.groq_client import call_groq_with_retry
from src.llm.response_validator import parse_and_validate_llm_response
from src.rag.rag_pipeline import analyze_with_rag


def _make_httpx_response(status_code=429, headers=None):
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    return httpx.Response(status_code=status_code, headers=headers or {}, request=request)


def _make_completion(content, prompt_tokens=100, completion_tokens=50):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens
        )
    )


class TestLLMFailureHandling(unittest.TestCase):

    def test_timeout_triggers_bounded_retry_with_exponential_backoff(self):
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = groq.APITimeoutError(
            request=httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
        )
        sleep_calls = []

        result = call_groq_with_retry(
            model="test-model",
            messages=[{"role": "user", "content": "hi"}],
            max_retries=3,
            base_delay=1.0,
            max_delay=10.0,
            fallback_models=[],
            groq_client=mock_client,
            sleep_fn=sleep_calls.append
        )

        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["error_type"], "TIMEOUT")
        self.assertEqual(result["attempts"], 4)
        self.assertEqual(len(sleep_calls), 3)
        self.assertGreaterEqual(sleep_calls[0], 1.0)
        self.assertGreaterEqual(sleep_calls[1], 2.0)
        self.assertGreaterEqual(sleep_calls[2], 4.0)

    def test_rate_limit_respects_retry_after_and_recovers(self):
        rate_err = groq.RateLimitError(
            message="Rate limit exceeded",
            response=_make_httpx_response(429, headers={"Retry-After": "2"}),
            body=None
        )
        valid_json = json.dumps({
            "classification": "POTENTIAL_SCAM",
            "scam_type": "OTP Fraud",
            "risk_level": "HIGH",
            "warning_signs": ["Requests OTP"],
            "explanation": "Message asks for an OTP.",
            "recommendations": ["Never share OTPs."]
        })

        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = [
            rate_err,
            _make_completion(valid_json)
        ]
        sleep_calls = []

        result = call_groq_with_retry(
            model="test-model",
            messages=[{"role": "user", "content": "hi"}],
            max_retries=2,
            fallback_models=[],
            groq_client=mock_client,
            sleep_fn=sleep_calls.append
        )

        self.assertEqual(result["status"], "SUCCESS")
        self.assertEqual(result["attempts"], 2)
        self.assertEqual(sleep_calls, [2.0])

    def test_non_retryable_4xx_fails_fast(self):
        bad_req = groq.BadRequestError(
            message="Bad request",
            response=_make_httpx_response(400),
            body=None
        )
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = bad_req
        sleep_calls = []

        result = call_groq_with_retry(
            model="test-model",
            messages=[{"role": "user", "content": "hi"}],
            max_retries=3,
            groq_client=mock_client,
            sleep_fn=sleep_calls.append,
            fallback_models=[]
        )

        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["error_type"], "API_ERROR")
        self.assertFalse(result["retryable"])
        self.assertEqual(result["attempts"], 1)
        self.assertEqual(sleep_calls, [])

    def test_daily_quota_rate_limit_fails_fast_and_uses_fallback_model(self):
        rpd_err = groq.RateLimitError(
            message="Rate limit reached on requests per day (RPD): Limit 100, Used 100",
            response=_make_httpx_response(429),
            body=None
        )
        valid_json = json.dumps({
            "classification": "NO_OBVIOUS_WARNING_SIGNS",
            "scam_type": "None",
            "risk_level": "LOW",
            "warning_signs": [],
            "explanation": "Normal message.",
            "recommendations": ["Stay vigilant."]
        })

        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = [
            rpd_err,
            _make_completion(valid_json)
        ]
        sleep_calls = []

        result = call_groq_with_retry(
            model="primary-model",
            messages=[{"role": "user", "content": "hi"}],
            max_retries=3,
            fallback_models=["fallback-model"],
            groq_client=mock_client,
            sleep_fn=sleep_calls.append
        )

        self.assertEqual(result["status"], "SUCCESS")
        self.assertEqual(result["model_used"], "fallback-model")
        self.assertEqual(result["attempts"], 2)
        self.assertEqual(sleep_calls, [])

    def test_malformed_json_rejected_cleanly(self):
        res = parse_and_validate_llm_response("Not valid JSON at all {{{")
        self.assertFalse(res["valid"])
        self.assertTrue(res["malformed"])
        self.assertIsNone(res["analysis"])

    def test_markdown_fenced_json_is_salvaged(self):
        raw = """Here is the assessment:
```json
{
  "classification": "POTENTIAL_SCAM",
  "scam_type": "Lottery Fraud",
  "risk_level": "HIGH",
  "warning_signs": ["Advance fee"],
  "explanation": "Demands advance payment to claim prize.",
  "recommendations": ["Do not pay advance fees."]
}
```"""
        res = parse_and_validate_llm_response(raw)
        self.assertTrue(res["valid"])
        self.assertFalse(res["malformed"])
        self.assertEqual(res["analysis"]["classification"], "POTENTIAL_SCAM")

    def test_incomplete_reassuring_response_downgraded_to_uncertain(self):
        incomplete = json.dumps({
            "classification": "NO_OBVIOUS_WARNING_SIGNS",
            "risk_level": "LOW"
            # Missing explanation & recommendations
        })
        res = parse_and_validate_llm_response(incomplete)
        self.assertFalse(res["valid"])
        self.assertTrue(res["incomplete"])
        self.assertEqual(res["analysis"]["classification"], "UNCERTAIN")
        self.assertEqual(res["analysis"]["risk_level"], "UNKNOWN")

    @patch("src.rag.rag_pipeline.retrieve_knowledge")
    @patch("src.rag.rag_pipeline.call_groq_with_retry")
    def test_rag_pipeline_returns_sources_even_on_llm_failure(self, mock_call, mock_retrieve):
        mock_retrieve.return_value = [
            {"source": "otp_scams.txt", "category": "otp_scams", "distance": 0.25, "content": "OTP info"}
        ]
        mock_call.return_value = {
            "status": "ERROR",
            "error_type": "RATE_LIMIT",
            "message": "429 Too Many Requests",
            "attempts": 4
        }

        result = analyze_with_rag("Share your OTP immediately")
        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["error_type"], "RATE_LIMIT")
        self.assertEqual(len(result["retrieved_sources"]), 1)

    @patch("src.rag.rag_pipeline.analyze_with_rag")
    def test_hybrid_detector_degraded_mode_on_llm_timeout(self, mock_rag):
        mock_rag.return_value = {
            "status": "ERROR",
            "error_type": "TIMEOUT",
            "message": "Groq timed out",
            "retrieved_sources": [
                {"source": "otp_scams.txt", "category": "otp_scams", "distance": 0.2}
            ]
        }

        result = detect_hybrid_scam(
            input_type="text",
            content="Share your OTP immediately to prevent account block."
        )

        self.assertEqual(result["status"], "PARTIAL")
        self.assertTrue(result["degraded_mode"])
        self.assertEqual(result["failure_reason"], "TIMEOUT")
        self.assertIn("final_assessment", result)
        self.assertEqual(result["final_assessment"]["classification"], "UNCERTAIN")
        self.assertFalse(result["final_assessment"]["analysis_complete"])
        self.assertTrue(validate_assessment(result["final_assessment"])["valid"])
        self.assertGreater(len(result["ai_assessment"]["warning_signs"]), 0)
        self.assertEqual(len(result["retrieved_sources"]), 1)

    @patch("src.rag.rag_pipeline.analyze_with_rag")
    @patch("src.unified_detector.detect_scam")
    def test_hybrid_detector_degraded_mode_preserves_high_risk_traditional_signal(self, mock_trad, mock_rag):
        mock_trad.return_value = {
            "status": "SUCCESS",
            "final_status": "Suspicious",
            "risk_score": 70,
            "rule_analysis": {"reasons": ["Possible brand impersonation: paypal"]}
        }
        mock_rag.return_value = {
            "status": "ERROR",
            "error_type": "MALFORMED_RESPONSE",
            "message": "Malformed JSON",
            "retrieved_sources": []
        }

        result = detect_hybrid_scam(
            input_type="url",
            content="http://paypal-verify-login.example/auth"
        )

        self.assertEqual(result["status"], "PARTIAL")
        self.assertTrue(result["degraded_mode"])
        self.assertEqual(result["final_assessment"]["classification"], "POTENTIAL_SCAM")
        self.assertEqual(result["final_assessment"]["risk_level"], "HIGH")
        self.assertFalse(result["final_assessment"]["analysis_complete"])
        self.assertTrue(validate_assessment(result["final_assessment"])["valid"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
