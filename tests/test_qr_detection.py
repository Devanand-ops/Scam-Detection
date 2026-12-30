import io
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image
import qrcode

from src.api.main import app
from src.qr_detection.qr_extractor import extract_url_from_qr_image


def _make_qr_png(payload: str) -> bytes:
    buf = io.BytesIO()
    img = qrcode.make(payload)
    img.save(buf, format="PNG")
    return buf.getvalue()


class TestQrDetection(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_extracts_explicit_https_url_from_qr(self):
        qr_bytes = _make_qr_png("https://www.amason.com/verify-account")
        info = extract_url_from_qr_image(qr_bytes, filename="sample-qr.png")
        self.assertEqual(info["extracted_url"], "https://www.amason.com/verify-account")
        self.assertEqual(info["qr_count"], 1)
        self.assertEqual(info["barcode_format"], "QRCode")

    def test_extracts_url_from_surrounding_text_and_bare_domain(self):
        text_qr = _make_qr_png("Claim reward now at https://secure-update.example.com/login!")
        info = extract_url_from_qr_image(text_qr, filename="promo.png")
        self.assertEqual(info["extracted_url"], "https://secure-update.example.com/login")

        bare_qr = _make_qr_png("www.example.com/account")
        bare_info = extract_url_from_qr_image(bare_qr, filename="bare.png")
        self.assertEqual(bare_info["extracted_url"], "https://www.example.com/account")

    def test_rejects_non_http_and_blank_images(self):
        upi_qr = _make_qr_png("upi://pay?pa=merchant@bank&pn=Merchant")
        with self.assertRaises(ValueError) as ctx:
            extract_url_from_qr_image(upi_qr, filename="upi.png")
        self.assertIn("upi://", str(ctx.exception))

        blank = io.BytesIO()
        Image.new("RGB", (200, 200), (255, 255, 255)).save(blank, format="PNG")
        with self.assertRaises(ValueError) as blank_ctx:
            extract_url_from_qr_image(blank.getvalue(), filename="blank.png")
        self.assertIn("No readable QR code", str(blank_ctx.exception))

    def test_rejects_private_ip_qr_url(self):
        private_qr = _make_qr_png("http://127.0.0.1:8080/admin")
        with self.assertRaises(ValueError):
            extract_url_from_qr_image(private_qr, filename="local.png")

    def test_qr_endpoint_passes_extracted_url_to_url_pipeline(self):
        qr_bytes = _make_qr_png("https://www.amason.com/signin")
        fake_response = {
            "status": "SUCCESS",
            "input_type": "url",
            "traditional_detection": {"final_status": "SCAM"},
            "contextual_evidence": None,
            "highlighted_evidence": {
                "input_type": "url",
                "segments": [],
                "contributions": [],
                "summary": "Suspicious domain highlighted.",
            },
            "final_assessment": {
                "classification": "POTENTIAL_SCAM",
                "risk_level": "HIGH",
                "risk_score": 88,
                "explanation": "Fake typosquatted domain detected.",
                "conflict_detected": False,
                "analysis_complete": True,
            },
            "ai_assessment": {
                "classification": "POTENTIAL_SCAM",
                "scam_type": "Phishing",
                "risk_level": "HIGH",
                "warning_signs": ["Typosquatted brand domain"],
                "explanation": "Lookalike domain mimicking Amazon.",
                "recommendations": ["Do not enter credentials."],
            },
            "retrieved_sources": [],
        }

        with patch("src.hybrid_detector.detect_hybrid_scam", return_value=fake_response) as mock_detect:
            response = self.client.post(
                "/api/detect/qr",
                files={"file": ("phish-qr.png", qr_bytes, "image/png")},
            )

        self.assertEqual(response.status_code, 200)
        mock_detect.assert_called_once_with(
            input_type="url",
            content="https://www.amason.com/signin",
        )
        body = response.json()
        self.assertEqual(body["qr_extraction"]["extracted_url"], "https://www.amason.com/signin")
        self.assertEqual(body["final_assessment"]["risk_level"], "HIGH")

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
