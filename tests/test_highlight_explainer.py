import unittest

from src.core.highlight_explainer import build_highlighted_evidence
from src.text_detection.context_analyzer import analyze_context


class TestHighlightExplainer(unittest.TestCase):

    def test_sms_highlights_non_overlapping_and_explains_contributions(self):
        msg = "URGENT: Your bank account will be blocked. Share your OTP and pay Rs 999 fee immediately."
        ctx = analyze_context(msg)
        res = build_highlighted_evidence(
            input_type="sms",
            content=msg,
            contextual_evidence=ctx,
            traditional_result={"final_status": "POTENTIAL SCAM"},
            final_assessment={"classification": "POTENTIAL_SCAM", "risk_score": 80}
        )

        self.assertEqual(res["analyzed_text"], msg)
        self.assertGreater(len(res["spans"]), 0)
        self.assertGreater(len(res["contributions"]), 0)
        self.assertIn("POTENTIAL_SCAM", res["summary"])

        # Ensure spans are strictly non-overlapping and match exact slices
        last_end = -1
        for span in res["spans"]:
            self.assertGreaterEqual(span["start"], last_end)
            self.assertEqual(msg[span["start"]:span["end"]], span["phrase"])
            last_end = span["end"]

    def test_safety_advice_highlights_as_mitigating(self):
        msg = "Your OTP is 482910. Never share your OTP with anyone."
        ctx = analyze_context(msg)
        res = build_highlighted_evidence(
            input_type="text",
            content=msg,
            contextual_evidence=ctx,
            final_assessment={"classification": "NO_OBVIOUS_WARNING_SIGNS", "risk_score": 15}
        )

        self.assertTrue(
            any(c["signal_type"] == "mitigating" for c in res["contributions"])
        )
        self.assertIn("NO_OBVIOUS_WARNING_SIGNS", res["summary"])

    def test_url_highlights_typosquatting_and_keywords(self):
        url = "https://www.amason.com/login"
        res = build_highlighted_evidence(
            input_type="url",
            content=url,
            traditional_result={
                "rule_analysis": {
                    "domain": "www.amason.com",
                    "reasons": [
                        "Suspicious keyword: login",
                        "Possible typosquatted domain resembling 'amazon' (amason)",
                        "SSL/TLS certificate verification failed (unsafe or fake HTTPS)"
                    ]
                }
            },
            final_assessment={"classification": "POTENTIAL_SCAM", "risk_score": 80}
        )
        phrases = [c["phrase"].lower() for c in res["contributions"]]
        self.assertIn("amason", phrases)
        self.assertIn("login", phrases)


if __name__ == "__main__":
    unittest.main(verbosity=2)
