import io
import unittest
from PIL import Image, ImageDraw, ImageFont
from fastapi.testclient import TestClient

from src.api.main import app
from src.ocr.ocr_extractor import extract_text_from_image


def _make_screenshot_bytes(lines):
    img = Image.new("RGB", (900, 260), color="white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 28)
    except OSError:
        font = ImageFont.load_default()

    y = 35
    for line in lines:
        draw.text((30, y), line, fill="black", font=font)
        y += 50

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class TestScreenshotOCRDetection(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def test_extract_text_from_scam_screenshot(self):
        img_bytes = _make_screenshot_bytes([
            "URGENT: Your bank account will be blocked.",
            "Share your OTP and pay Rs 999 fee immediately."
        ])
        res = extract_text_from_image(img_bytes, filename="scam.png")
        self.assertEqual(res["ocr_engine"], "tesseract")
        text_lower = res["extracted_text"].lower()
        self.assertIn("bank account", text_lower)
        self.assertIn("otp", text_lower)

    def test_invalid_image_rejected(self):
        with self.assertRaises(ValueError):
            extract_text_from_image(b"not-an-image", filename="bad.png")

    def test_blank_image_rejected(self):
        blank = Image.new("RGB", (300, 150), color="white")
        buf = io.BytesIO()
        blank.save(buf, format="PNG")
        with self.assertRaises(ValueError):
            extract_text_from_image(buf.getvalue(), filename="blank.png")

    def test_api_detect_image_end_to_end(self):
        img_bytes = _make_screenshot_bytes([
            "URGENT: Your bank account will be blocked.",
            "Share your OTP immediately to avoid suspension."
        ])
        resp = self.client.post(
            "/api/detect/image",
            files={"file": ("scam_sms.png", io.BytesIO(img_bytes), "image/png")},
            data={"input_type": "sms"}
        )
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()
        self.assertIn("ocr_extraction", data)
        self.assertEqual(data["ocr_extraction"]["ocr_engine"], "tesseract")
        self.assertIn("highlighted_evidence", data)
        self.assertIn("final_assessment", data)
        self.assertEqual(data["final_assessment"]["classification"], "POTENTIAL_SCAM")


if __name__ == "__main__":
    unittest.main(verbosity=2)
