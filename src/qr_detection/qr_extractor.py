import io
import os
import re
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError
import zxingcpp

from src.core.security import validate_url


MAX_QR_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_IMAGE_PIXELS = 16_000_000
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}

_EXPLICIT_URL_RE = re.compile(r"https?://[^\s<>\"'\)\]]+", re.IGNORECASE)
_BARE_DOMAIN_URL_RE = re.compile(
    r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}(?::\d{1,5})?(?:/[^\s]*)?$",
    re.IGNORECASE,
)
_NON_HTTP_SCHEME_RE = re.compile(r"^([a-z][a-z0-9+.-]*):(?://)?", re.IGNORECASE)


def _strip_trailing_punctuation(candidate: str) -> str:
    return candidate.rstrip(".,;:!?\"'")


def _extract_urls_from_payload(payload: str) -> list[str]:
    text = (payload or "").strip()
    if not text:
        return []

    matches = [_strip_trailing_punctuation(m.group(0)) for m in _EXPLICIT_URL_RE.finditer(text)]
    if matches:
        seen: list[str] = []
        for item in matches:
            if item and item not in seen:
                seen.append(item)
        return seen

    if "\n" not in text and " " not in text and _BARE_DOMAIN_URL_RE.match(text):
        return [f"https://{text}"]

    return []


def _decode_qr_barcodes(image: Image.Image) -> list[str]:
    candidates = [image]

    # Add quiet-zone padding in case the uploaded QR image is tightly cropped.
    padded = ImageOps.expand(image, border=32, fill=(255, 255, 255))
    candidates.append(padded)

    gray = ImageOps.grayscale(padded)
    candidates.append(ImageOps.autocontrast(gray))

    # Upscale small/low-resolution QR images to improve finder-pattern detection.
    min_dim = min(image.size)
    if min_dim < 320:
        scale = 2 if min_dim >= 140 else 3
        resampling = Image.Resampling.NEAREST if hasattr(Image, "Resampling") else Image.NEAREST
        upscaled = image.resize((image.width * scale, image.height * scale), resampling)
        candidates.append(ImageOps.expand(upscaled, border=32, fill=(255, 255, 255)))

    payloads: list[str] = []
    for candidate in candidates:
        results = zxingcpp.read_barcodes(
            candidate,
            formats=zxingcpp.BarcodeFormat.QRCode,
        )
        for barcode in results:
            text = (barcode.text or "").strip()
            if text and text not in payloads:
                payloads.append(text)
        if payloads:
            break

    return payloads


def _load_and_validate_image(file_bytes: bytes, filename: str) -> Image.Image:
    if not file_bytes:
        raise ValueError("Uploaded QR image file is empty.")

    if len(file_bytes) > MAX_QR_IMAGE_BYTES:
        raise ValueError("Uploaded QR image exceeds the 5 MB limit.")

    safe_name = os.path.basename(filename or "qr-image.png")
    ext = os.path.splitext(safe_name)[1].lower()
    if ext and ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            "Unsupported image format. Please upload a PNG, JPG, JPEG, WEBP, GIF, or BMP QR code image."
        )

    previous_max_pixels = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
    try:
        with Image.open(io.BytesIO(file_bytes)) as probe:
            probe.verify()

        with Image.open(io.BytesIO(file_bytes)) as img:
            normalized = ImageOps.exif_transpose(img)
            if normalized.width * normalized.height > MAX_IMAGE_PIXELS:
                raise ValueError("Uploaded image resolution is too large.")
            if normalized.mode in ("RGBA", "LA") or (
                normalized.mode == "P" and "transparency" in normalized.info
            ):
                rgba = normalized.convert("RGBA")
                background = Image.new("RGB", rgba.size, (255, 255, 255))
                background.paste(rgba, mask=rgba.split()[3])
                return background
            return normalized.convert("RGB")
    except Image.DecompressionBombError as error:
        raise ValueError("Uploaded image resolution exceeds safe limits.") from error
    except (UnidentifiedImageError, OSError) as error:
        raise ValueError("Invalid or corrupted image file. Please upload a valid QR code image.") from error
    finally:
        Image.MAX_IMAGE_PIXELS = previous_max_pixels


def extract_url_from_qr_image(file_bytes: bytes, filename: str = "qr-image.png") -> dict[str, Any]:
    """Decode a QR code image and return the validated primary HTTP/HTTPS URL and metadata."""
    safe_name = os.path.basename(filename or "qr-image.png")
    image = _load_and_validate_image(file_bytes, safe_name)

    payloads = _decode_qr_barcodes(image)
    if not payloads:
        raise ValueError(
            "No readable QR code was found in the uploaded image. Please upload a clearer QR code image."
        )

    candidate_urls: list[str] = []
    for payload in payloads:
        for url in _extract_urls_from_payload(payload):
            if url not in candidate_urls:
                candidate_urls.append(url)

    if not candidate_urls:
        scheme_match = _NON_HTTP_SCHEME_RE.match(payloads[0])
        if scheme_match and scheme_match.group(1).lower() not in ("http", "https"):
            raise ValueError(
                f"QR code contains a '{scheme_match.group(1).lower()}://' payload rather than an HTTP/HTTPS web URL."
            )
        raise ValueError("QR code was decoded, but it does not contain an HTTP or HTTPS URL.")

    validated_urls: list[str] = []
    last_validation_error: ValueError | None = None
    for candidate in candidate_urls:
        try:
            validated_urls.append(validate_url(candidate))
        except ValueError as error:
            last_validation_error = error

    if not validated_urls:
        if last_validation_error is not None:
            raise last_validation_error
        raise ValueError("Extracted QR code URL failed security validation.")

    return {
        "filename": safe_name,
        "image_width": image.width,
        "image_height": image.height,
        "qr_count": len(payloads),
        "raw_payload": payloads[0][:1000],
        "extracted_url": validated_urls[0],
        "all_urls": validated_urls,
        "barcode_format": "QRCode",
    }
