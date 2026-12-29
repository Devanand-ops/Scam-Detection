
import unittest

from src.text_detection.context_analyzer import (
    analyze_context
)


class TestContextAnalyzer(unittest.TestCase):

    def test_safety_advice(self):

        result = analyze_context(
            "Beware of online fraud."
        )

        self.assertTrue(
            result["has_safety_advice"]
        )


    def test_otp_request(self):

        result = analyze_context(
            "Share your OTP to claim cashback."
        )

        self.assertIn(
            "sensitive_information",
            result["warning_categories"]
        )


    def test_payment_request(self):

        result = analyze_context(
            "Pay a registration fee to confirm your job."
        )

        self.assertIn(
            "financial_requests",
            result["warning_categories"]
        )


    def test_urgency(self):

        result = analyze_context(
            "Your account will be blocked immediately."
        )

        self.assertIn(
            "urgency",
            result["warning_categories"]
        )


    def test_lottery_reward(self):

        result = analyze_context(
            "You have won a lottery."
        )

        self.assertIn(
            "rewards",
            result["warning_categories"]
        )


    def test_normal_message(self):

        result = analyze_context(
            "Your parcel has been delivered."
        )

        self.assertEqual(
            result["context_type"],
            "NO_CONTEXTUAL_SIGNALS"
        )


    def test_mixed_context(self):

        result = analyze_context(
            "Never share your OTP. "
            "Pay a processing fee to claim your prize."
        )

        self.assertEqual(
            result["context_type"],
            "MIXED_CONTEXT"
        )


    def test_case_normalization(self):

        result = analyze_context(
            "SHARE YOUR OTP IMMEDIATELY."
        )

        self.assertTrue(
            result["has_warning_signs"]
        )


    def test_negated_request(self):

        result = analyze_context(
            "Never share your OTP with anyone."
        )

        self.assertTrue(
            result["has_safety_advice"]
        )

        self.assertFalse(
            result["has_warning_signs"]
        )

        self.assertEqual(
            result["context_type"],
            "SAFETY_ADVICE"
        )


    def test_invalid_input(self):

        with self.assertRaises(ValueError):

            analyze_context(None)


    def test_qr_and_remote_access_patterns(self):

        qr_result = analyze_context(
            "Scan this QR code to receive money in your account."
        )
        self.assertIn(
            "financial_requests",
            qr_result["warning_categories"]
        )

        remote_result = analyze_context(
            "Install AnyDesk immediately to fix your account."
        )
        self.assertIn(
            "sensitive_information",
            remote_result["warning_categories"]
        )
        self.assertIn(
            "urgency",
            remote_result["warning_categories"]
        )


    def test_official_channel_safety_advice(self):

        result = analyze_context(
            "Your interview is scheduled at 11 AM. No payment is required."
        )
        self.assertEqual(
            result["context_type"],
            "SAFETY_ADVICE"
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
