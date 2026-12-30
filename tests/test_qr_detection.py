import io
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
import qrcode

from src.api.main import app
from src.qr_detection.qr_extractor import (
    extract_content_from_qr_image,
    extract_url_from_qr_image,
)


def _make_qr_png(payload: str) -> bytes:
    buf = io.BytesIO()
    img = qrcode.make(payload)
    img.save(buf, format="PNG")
    return buf.getvalue()


class TestQrDetection(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_extracts_explicit_https_url_and_bare_domain_from_qr(self):
        qr_bytes = _make_qr_png("https://www.amason.com/verify-account")
        info = extract_content_from_qr_image(qr_bytes, filename="sample-qr.png")
        self.assertEqual(info["detected_type"], "url")
        self.assertEqual(info["extracted_content"], "https://www.amason.com/verify-account")
        self.assertEqual(info["extracted_url"], "https://www.amason.com/verify-account")
        self.assertEqual(info["qr_count"], 1)

        bare_qr = _make_qr_png("www.example.com/account")
        bare_info = extract_content_from_qr_image(bare_qr, filename="bare.png")
        self.assertEqual(bare_info["detected_type"], "url")
        self.assertEqual(bare_info["extracted_url"], "https://www.example.com/account")

    def test_extract_url_helper_with_surrounding_text(self):
        text_qr = _make_qr_png("Claim reward now at https://secure-update.example.com/login!")
        info = extract_url_from_qr_image(text_qr, filename="promo.png")
        self.assertEqual(info["detected_type"], "url")
        self.assertEqual(info["extracted_url"], "https://secure-update.example.com/login")

    def test_auto_detects_smsto_and_sms_alert_text(self):
        smsto_qr = _make_qr_png(
            "SMSTO:+919876543210:Your bank account will be blocked. Share your OTP immediately."
        )
        info = extract_content_from_qr_image(smsto_qr, filename="smsto.png")
        self.assertEqual(info["detected_type"], "sms")
        self.assertEqual(info["phone_number"], "+919876543210")
        self.assertIn("Share your OTP immediately", info["extracted_content"])

        plain_sms_qr = _make_qr_png(
            "URGENT KYC expired! Update PAN now at https://fake-bank.example.com/kyc to avoid account block."
        )
        sms_info = extract_content_from_qr_image(plain_sms_qr, filename="sms_alert.png")
        self.assertEqual(sms_info["detected_type"], "sms")
        self.assertIn("https://fake-bank.example.com/kyc", sms_info["extracted_urls"])

    def test_auto_detects_matmsg_mailto_and_header_emails(self):
        matmsg_qr = _make_qr_png(
            "MATMSG:TO:recruitment@fake-jobs.example.com;SUB:Job Offer Fee;BODY:Pay Rs 5000 registration fee today.;;"
        )
        info = extract_content_from_qr_image(matmsg_qr, filename="matmsg.png")
        self.assertEqual(info["detected_type"], "email")
        self.assertEqual(info["sender"], "recruitment@fake-jobs.example.com")
        self.assertEqual(info["subject"], "Job Offer Fee")
        self.assertIn("Pay Rs 5000", info["extracted_content"])

        mailto_qr = _make_qr_png(
            "mailto:support@phish.example.com?subject=Verify%20Wallet&body=Send%20recovery%20phrase%20now"
        )
        mailto_info = extract_content_from_qr_image(mailto_qr, filename="mailto.png")
        self.assertEqual(mailto_info["detected_type"], "email")
        self.assertEqual(mailto_info["sender"], "support@phish.example.com")
        self.assertEqual(mailto_info["subject"], "Verify Wallet")
        self.assertEqual(mailto_info["extracted_content"], "Send recovery phrase now")

        header_qr = _make_qr_png(
            "From: hr@example.com\nSubject: Appointment Letter\n\nTransfer Rs 2500 processing fee immediately."
        )
        header_info = extract_content_from_qr_image(header_qr, filename="header.png")
        self.assertEqual(header_info["detected_type"], "email")
        self.assertEqual(header_info["sender"], "hr@example.com")
        self.assertEqual(header_info["subject"], "Appointment Letter")
        self.assertIn("Transfer Rs 2500", header_info["extracted_content"])

    def test_auto_detects_general_plain_text_and_allows_upi_qr_as_text(self):
        plain_qr = _make_qr_png(
            "Remember never to share secrets over the phone and check official documentation carefully."
        )
        info = extract_content_from_qr_image(plain_qr, filename="note.png")
        self.assertEqual(info["detected_type"], "text")
        self.assertIn("official documentation", info["extracted_content"])

        upi_qr = _make_qr_png("upi://pay?pa=merchant@bank&pn=Merchant&am=500")
        upi_info = extract_content_from_qr_image(upi_qr, filename="upi.png")
        self.assertEqual(upi_info["detected_type"], "text")
        self.assertTrue(upi_info["extracted_content"].startswith("upi://pay"))

    def test_rejects_blank_images_and_private_ip_url_qrs(self):
        blank = io.BytesIO()
        Image.new("RGB", (200, 200), (255, 255, 255)).save(blank, format="PNG")
        with self.assertRaises(ValueError) as blank_ctx:
            extract_content_from_qr_image(blank.getvalue(), filename="blank.png")
        self.assertIn("No readable QR code", str(blank_ctx.exception))

        private_qr = _make_qr_png("http://127.0.0.1:8080/admin")
        with self.assertRaises(ValueError):
            extract_content_from_qr_image(private_qr, filename="local.png")

    def test_qr_endpoint_dispatches_url_sms_email_and_text_correctly(self):
        cases = [
            (
                "https://www.amason.com/signin",
                "url",
                "https://www.amason.com/signin",
                None,
                None,
                "auto",
            ),
            (
                "SMSTO:56161:Your bank KYC is blocked, share OTP now.",
                "sms",
                "Your bank KYC is blocked, share OTP now.",
                None,
                None,
                "auto",
            ),
            (
                "MATMSG:TO:hr@scam.example.com;SUB:Job Fee;BODY:Pay Rs 3000 now;;",
                "email",
                "Pay Rs 3000 now",
                "hr@scam.example.com",
                "Job Fee",
                "auto",
            ),
            (
                "Please read this general advisory message carefully.",
                "text",
                "Please read this general advisory message carefully.",
                None,
                None,
                "auto",
            ),
        ]

        for payload, expected_type, expected_content, expected_sender, expected_subject, target_type in cases:
            with self.subTest(expected_type=expected_type):
                qr_bytes = _make_qr_png(payload)
                fake_response = {
                    "status": "SUCCESS",
                    "input_type": expected_type,
                    "traditional_detection": {"final_status": "REVIEW REQUIRED"},
                    "contextual_evidence": None,
                    "highlighted_evidence": {
                        "input_type": expected_type,
                        "analyzed_text": expected_content,
                        "spans": [],
                        "contributions": [],
                        "summary": "Signals inspected.",
                    },
                    "final_assessment": {
                        "classification": "POTENTIAL_SCAM",
                        "risk_level": "HIGH",
                        "risk_score": 85,
                        "explanation": "Suspicious QR payload detected.",
                        "conflict_detected": False,
                        "analysis_complete": True,
                    },
                    "ai_assessment": {
                        "classification": "POTENTIAL_SCAM",
                        "scam_type": "Scam",
                        "risk_level": "HIGH",
                        "warning_signs": ["Suspicious request"],
                        "explanation": "Scam pattern identified.",
                        "recommendations": ["Do not respond."],
                    },
                    "retrieved_sources": [],
                }

                with patch("src.hybrid_detector.detect_hybrid_scam", return_value=fake_response) as mock_detect:
                    response = self.client.post(
                        "/api/detect/qr",
                        files={"file": ("qr.png", qr_bytes, "image/png")},
                        data={"target_type": target_type},
                    )

                self.assertEqual(response.status_code, 200)
                mock_detect.assert_called_once_with(
                    input_type=expected_type,
                    content=expected_content,
                    sender=expected_sender,
                    subject=expected_subject,
                )
                body = response.json()
                self.assertEqual(body["qr_extraction"]["detected_type"], expected_type)
                self.assertEqual(body["qr_extraction"]["extracted_content"], expected_content)

    def test_qr_endpoint_returns_400_when_no_qr_present(self):
        blank = io.BytesIO()
        Image.new("RGB", (180, 180), (240, 240, 240)).save(blank, format="PNG")
        response = self.client.post(
            "/api/detect/qr",
            files={"file": ("blank.png", blank.getvalue(), "image/png")},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("QR code", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()
