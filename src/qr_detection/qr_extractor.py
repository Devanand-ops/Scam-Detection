import io
import os
import re
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

from PIL import Image, ImageOps, UnidentifiedImageError
import zxingcpp

from src.core.security import validate_content, validate_url


MAX_QR_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_IMAGE_PIXELS = 16_000_000
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
SUPPORTED_TARGET_TYPES = {"auto", "url", "sms", "email", "text"}

_EXPLICIT_URL_RE = re.compile(r"https?://[^\s<>\"'\)\]]+", re.IGNORECASE)
_BARE_DOMAIN_URL_RE = re.compile(
    r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}(?::\d{1,5})?(?:/[^\s]*)?$",
    re.IGNORECASE,
)
_LABELLED_URL_RE = re.compile(
    r"^(?:url|link|website|site|visit|open)\s*[:\-]?\s+(https?://[^\s<>\"'\)\]]+)$",
    re.IGNORECASE,
)
_SMSTO_RE = re.compile(r"^smsto:([^:\r\n]*)(?::([\s\S]*))?$", re.IGNORECASE)
_SMS_URI_RE = re.compile(r"^sms:([^?:\r\n]*)(?:([:?])([\s\S]*))?$", re.IGNORECASE)
_EMAIL_ADDR_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_SMS_HINT_RE = re.compile(
    r"\b(?:"
    r"otp|kyc|sms|a/c|acct|account|debited|credited|blocked|suspended|"
    r"bank|upi|sim|pan|aadhaar|prize|won|winner|lottery|parcel|courier|"
    r"delivery|refund|reward|claim|urgent|verify|immediately|expire[sd]?|"
    r"dear\s+customer"
    r")\b",
    re.IGNORECASE,
)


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


def _extract_valid_urls(payloads: list[str]) -> tuple[list[str], ValueError | None]:
    candidate_urls: list[str] = []
    for payload in payloads:
        for url in _extract_urls_from_payload(payload):
            if url not in candidate_urls:
                candidate_urls.append(url)

    validated_urls: list[str] = []
    last_error: ValueError | None = None
    for candidate in candidate_urls:
        try:
            validated_urls.append(validate_url(candidate))
        except ValueError as error:
            last_error = error

    return validated_urls, last_error


def _unescape_matmsg(value: str) -> str:
    return (
        value.replace("\\;", ";")
        .replace("\\:", ":")
        .replace("\\\\", "\\")
        .strip()
    )


def _parse_matmsg_payload(text: str) -> dict[str, Any] | None:
    if not text.upper().startswith("MATMSG:"):
        return None

    body_part = text[7:]
    if body_part.endswith(";;"):
        body_part = body_part[:-2]

    fields: dict[str, str] = {}
    parts = re.split(r"(?<!\\);", body_part)
    for part in parts:
        if ":" not in part:
            continue
        key, val = part.split(":", 1)
        fields[key.strip().upper()] = _unescape_matmsg(val)

    to_addr = fields.get("TO", "").strip()
    subject = fields.get("SUB", "").strip() or None
    body = fields.get("BODY", "").strip()
    email_match = _EMAIL_ADDR_RE.search(to_addr)
    contact_email = email_match.group(0) if email_match else (to_addr or None)

    content = body or subject or (f"Email message to {contact_email}" if contact_email else "")
    if not content:
        return None

    return {
        "detected_type": "email",
        "content": content,
        "sender": contact_email,
        "subject": subject,
        "phone_number": None,
        "detection_reason": "Parsed MATMSG QR email payload.",
    }


def _parse_mailto_payload(text: str) -> dict[str, Any] | None:
    if not text.lower().startswith("mailto:"):
        return None

    parsed = urlsplit(text)
    address = unquote(parsed.path or "").strip()
    query = parse_qs(parsed.query or "", keep_blank_values=False)

    subject = (query.get("subject", [""])[0] or "").strip() or None
    body = (query.get("body", [""])[0] or "").strip()
    email_match = _EMAIL_ADDR_RE.search(address)
    contact_email = email_match.group(0) if email_match else (address or None)

    content = body or subject or (f"Email message to {contact_email}" if contact_email else "")
    if not content:
        return None

    return {
        "detected_type": "email",
        "content": content,
        "sender": contact_email,
        "subject": subject,
        "phone_number": None,
        "detection_reason": "Parsed mailto: QR email payload.",
    }


def _parse_plain_email_payload(text: str) -> dict[str, Any] | None:
    lines = text.splitlines()
    header_map: dict[str, str] = {}
    body_start_idx = 0

    for idx, raw_line in enumerate(lines):
        stripped = raw_line.strip()
        if not stripped:
            if header_map:
                body_start_idx = idx + 1
                break
            continue
        match = re.match(r"^(From|Sender|To|Subject|Reply-To)\s*:\s*(.*)$", stripped, re.IGNORECASE)
        if match:
            header_map[match.group(1).lower()] = match.group(2).strip()
            body_start_idx = idx + 1
        else:
            break

    if not header_map or ("subject" not in header_map and "from" not in header_map and "sender" not in header_map):
        return None

    sender_raw = header_map.get("from") or header_map.get("sender") or header_map.get("reply-to") or header_map.get("to") or ""
    email_match = _EMAIL_ADDR_RE.search(sender_raw)
    sender = email_match.group(0) if email_match else (sender_raw.strip() or None)
    subject = header_map.get("subject") or None

    body = "\n".join(lines[body_start_idx:]).strip()
    content = body or subject or text.strip()

    return {
        "detected_type": "email",
        "content": content,
        "sender": sender,
        "subject": subject,
        "phone_number": None,
        "detection_reason": "Detected structured email headers in QR payload.",
    }


def _parse_sms_payload(text: str) -> dict[str, Any] | None:
    smsto = _SMSTO_RE.match(text)
    if smsto:
        number = (smsto.group(1) or "").strip() or None
        body = (smsto.group(2) or "").strip()
        content = body or (f"SMS to {number}" if number else "")
        if not content:
            return None
        return {
            "detected_type": "sms",
            "content": content,
            "sender": None,
            "subject": None,
            "phone_number": number,
            "detection_reason": "Parsed SMSTO QR message payload.",
        }

    sms_uri = _SMS_URI_RE.match(text)
    if sms_uri:
        number = unquote((sms_uri.group(1) or "").strip()) or None
        sep = sms_uri.group(2) or ""
        rest = sms_uri.group(3) or ""
        body = ""
        if sep == "?":
            query = parse_qs(rest, keep_blank_values=False)
            body = (query.get("body", [""])[0] or "").strip()
        elif sep == ":":
            body = unquote(rest).strip()
        content = body or (f"SMS to {number}" if number else "")
        if not content:
            return None
        return {
            "detected_type": "sms",
            "content": content,
            "sender": None,
            "subject": None,
            "phone_number": number,
            "detection_reason": "Parsed sms: URI QR message payload.",
        }

    explicit_sms_prefix = re.match(r"^sms\s*[:\-]\s+([\s\S]+)$", text, re.IGNORECASE)
    if explicit_sms_prefix:
        return {
            "detected_type": "sms",
            "content": explicit_sms_prefix.group(1).strip(),
            "sender": None,
            "subject": None,
            "phone_number": None,
            "detection_reason": "Detected SMS-prefixed QR text payload.",
        }

    return None


def _is_standalone_url_payload(text: str) -> str | None:
    candidate = text.strip()
    if not candidate or "\n" in candidate:
        return None

    stripped = _strip_trailing_punctuation(candidate)
    if _EXPLICIT_URL_RE.fullmatch(stripped):
        return stripped

    labelled = _LABELLED_URL_RE.match(candidate)
    if labelled:
        return _strip_trailing_punctuation(labelled.group(1))

    if " " not in candidate and _BARE_DOMAIN_URL_RE.fullmatch(candidate):
        return f"https://{candidate}"

    return None


def _classify_qr_payload(
    payloads: list[str],
    target_type: str = "auto",
) -> dict[str, Any]:
    normalized_target = (target_type or "auto").strip().lower()
    if normalized_target not in SUPPORTED_TARGET_TYPES:
        raise ValueError(
            "Unsupported target type. Choose auto, url, sms, email, or text."
        )

    primary_payload = validate_content(payloads[0])
    combined_payload = validate_content("\n\n".join(payloads))
    validated_urls, url_validation_error = _extract_valid_urls(payloads)

    # Explicit target override requested by caller or user.
    if normalized_target == "url":
        if not validated_urls:
            if url_validation_error is not None:
                raise url_validation_error
            raise ValueError("QR code was decoded, but it does not contain an HTTP or HTTPS URL.")
        return {
            "detected_type": "url",
            "content": validated_urls[0],
            "sender": None,
            "subject": None,
            "phone_number": None,
            "extracted_urls": validated_urls,
            "detection_reason": "Extracted embedded URL from QR code.",
        }

    if normalized_target == "email":
        parsed_email = (
            _parse_matmsg_payload(primary_payload)
            or _parse_mailto_payload(primary_payload)
            or _parse_plain_email_payload(combined_payload)
        )
        if parsed_email:
            parsed_email["extracted_urls"] = validated_urls
            parsed_email["content"] = validate_content(parsed_email["content"])
            return parsed_email
        return {
            "detected_type": "email",
            "content": combined_payload,
            "sender": None,
            "subject": None,
            "phone_number": None,
            "extracted_urls": validated_urls,
            "detection_reason": "Analysing decoded QR payload using the Email detector.",
        }

    if normalized_target == "sms":
        parsed_sms = _parse_sms_payload(primary_payload)
        if parsed_sms:
            parsed_sms["extracted_urls"] = validated_urls
            parsed_sms["content"] = validate_content(parsed_sms["content"])
            return parsed_sms
        return {
            "detected_type": "sms",
            "content": combined_payload,
            "sender": None,
            "subject": None,
            "phone_number": None,
            "extracted_urls": validated_urls,
            "detection_reason": "Analysing decoded QR payload using the SMS detector.",
        }

    if normalized_target == "text":
        return {
            "detected_type": "text",
            "content": combined_payload,
            "sender": None,
            "subject": None,
            "phone_number": None,
            "extracted_urls": validated_urls,
            "detection_reason": "Analysing decoded QR payload as plain text.",
        }

    # Auto-detection mode: check structured Email -> URL -> SMS -> Heuristic SMS -> Plain Text.
    parsed_email = (
        _parse_matmsg_payload(primary_payload)
        or _parse_mailto_payload(primary_payload)
        or _parse_plain_email_payload(combined_payload)
    )
    if parsed_email:
        parsed_email["extracted_urls"] = validated_urls
        parsed_email["content"] = validate_content(parsed_email["content"])
        return parsed_email

    standalone_url = _is_standalone_url_payload(primary_payload)
    if standalone_url is not None:
        validated_url = validate_url(standalone_url)
        all_urls = [validated_url] + [u for u in validated_urls if u != validated_url]
        return {
            "detected_type": "url",
            "content": validated_url,
            "sender": None,
            "subject": None,
            "phone_number": None,
            "extracted_urls": all_urls,
            "detection_reason": "Detected standalone web URL inside QR code.",
        }

    parsed_sms = _parse_sms_payload(primary_payload)
    if parsed_sms:
        parsed_sms["extracted_urls"] = validated_urls
        parsed_sms["content"] = validate_content(parsed_sms["content"])
        return parsed_sms

    is_structured_non_sms_uri = bool(
        re.match(r"^(?:upi://|wifi:|begin:vcard|tel:|geo:)", combined_payload, re.IGNORECASE)
    )

    if (
        not is_structured_non_sms_uri
        and len(combined_payload) <= 600
        and _SMS_HINT_RE.search(combined_payload)
    ):
        return {
            "detected_type": "sms",
            "content": combined_payload,
            "sender": None,
            "subject": None,
            "phone_number": None,
            "extracted_urls": validated_urls,
            "detection_reason": "Detected SMS/alert scam indicators in decoded QR text.",
        }

    return {
        "detected_type": "text",
        "content": combined_payload,
        "sender": None,
        "subject": None,
        "phone_number": None,
        "extracted_urls": validated_urls,
        "detection_reason": "Detected plain text payload inside QR code.",
    }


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


def extract_content_from_qr_image(
    file_bytes: bytes,
    filename: str = "qr-image.png",
    target_type: str = "auto",
) -> dict[str, Any]:
    """Decode a QR code image, classify/extract its payload (URL, SMS, Email, or Text), and return metadata."""
    safe_name = os.path.basename(filename or "qr-image.png")
    image = _load_and_validate_image(file_bytes, safe_name)

    payloads = _decode_qr_barcodes(image)
    if not payloads:
        raise ValueError(
            "No readable QR code was found in the uploaded image. Please upload a clearer QR code image."
        )

    parsed = _classify_qr_payload(payloads, target_type=target_type)
    extracted_urls = parsed.get("extracted_urls") or []

    return {
        "filename": safe_name,
        "image_width": image.width,
        "image_height": image.height,
        "qr_count": len(payloads),
        "barcode_format": "QRCode",
        "detected_type": parsed["detected_type"],
        "detection_reason": parsed["detection_reason"],
        "raw_payload": payloads[0][:2000],
        "extracted_content": parsed["content"],
        "sender": parsed.get("sender"),
        "subject": parsed.get("subject"),
        "phone_number": parsed.get("phone_number"),
        "extracted_url": (
            parsed["content"]
            if parsed["detected_type"] == "url"
            else (extracted_urls[0] if extracted_urls else None)
        ),
        "extracted_urls": extracted_urls,
        "all_urls": extracted_urls,
    }


def extract_url_from_qr_image(file_bytes: bytes, filename: str = "qr-image.png") -> dict[str, Any]:
    """Backwards-compatible helper requiring an HTTP/HTTPS URL inside the QR code."""
    return extract_content_from_qr_image(
        file_bytes=file_bytes,
        filename=filename,
        target_type="url",
    )
