import io
import os
from pathlib import Path
import re
import shutil

from PIL import Image, ImageOps, UnidentifiedImageError


MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_IMAGE_FORMATS = {"PNG", "JPEG", "JPG", "WEBP", "BMP", "GIF"}

TESSERACT_CANDIDATE_PATHS = (
    os.getenv("TESSERACT_CMD", ""),
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    "/usr/bin/tesseract",
    "/usr/local/bin/tesseract"
)


def _find_tesseract_binary():
    in_path = shutil.which("tesseract")
    if in_path:
        return in_path
    for candidate in TESSERACT_CANDIDATE_PATHS:
        if candidate and Path(candidate).exists():
            return candidate
    return None


def _prepare_image_for_ocr(image_bytes):
    if not image_bytes:
        raise ValueError("Uploaded image file is empty.")
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ValueError("Image file exceeds the 10 MB limit.")

    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            img.verify()
        img = Image.open(io.BytesIO(image_bytes))
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Invalid or unsupported image file. Upload PNG, JPG, WEBP, or BMP.") from exc

    fmt = (img.format or "").upper()
    if fmt and fmt not in ALLOWED_IMAGE_FORMATS:
        raise ValueError(f"Unsupported image format '{fmt}'. Upload PNG, JPG, WEBP, or BMP.")

    img = ImageOps.exif_transpose(img).convert("RGB")
    width, height = img.size

    # Upscale small mobile/chat screenshots for higher OCR accuracy
    if width < 1000:
        scale = min(2.0, 1200.0 / max(width, 1))
        new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
        img = img.resize(new_size, Image.Resampling.LANCZOS)

    gray = ImageOps.grayscale(img)
    return gray, width, height


def _clean_ocr_text(raw_text):
    lines = [
        re.sub(r"[ \t]+", " ", line).strip()
        for line in str(raw_text or "").splitlines()
    ]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned.strip()


def extract_text_from_image(image_bytes, filename="screenshot.png"):
    """Extract readable message text from an uploaded screenshot using Tesseract or EasyOCR."""
    gray_img, orig_width, orig_height = _prepare_image_for_ocr(image_bytes)

    tesseract_cmd = _find_tesseract_binary()
    raw_text = ""
    engine_used = None

    if tesseract_cmd:
        try:
            import pytesseract
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
            raw_text = pytesseract.image_to_string(gray_img, config="--psm 6")
            engine_used = "tesseract"
        except Exception as exc:
            raise RuntimeError(f"Tesseract OCR failed: {exc}") from exc
    else:
        try:
            import easyocr
            import numpy as np
            reader = easyocr.Reader(["en"], gpu=False, verbose=False)
            results = reader.readtext(np.array(gray_img), detail=0)
            raw_text = "\n".join(results)
            engine_used = "easyocr"
        except ImportError as exc:
            raise RuntimeError(
                "No OCR engine available. Install Tesseract-OCR or EasyOCR."
            ) from exc

    cleaned_text = _clean_ocr_text(raw_text)
    if not cleaned_text:
        raise ValueError(
            "No readable text could be extracted from the screenshot. Please upload a clearer image."
        )

    return {
        "extracted_text": cleaned_text,
        "ocr_engine": engine_used,
        "filename": filename,
        "image_width": orig_width,
        "image_height": orig_height
    }
