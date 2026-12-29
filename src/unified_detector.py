
def detect_scam(
    input_type,
    content,
    sender=None,
    subject=None
):

    input_type = input_type.lower().strip()

    if not content or not content.strip():
        return {
            "status": "INVALID",
            "message": "Content cannot be empty"
        }

    if input_type == "url":

        from src.url_detection.combined_detector import (
            detect_scam_url
        )

        return detect_scam_url(content)

    elif input_type == "sms":

        from src.text_detection.combined_sms_detector import (
            detect_combined_sms
        )

        return detect_combined_sms(content)

    elif input_type == "email":

        from src.text_detection.combined_email_detector import (
            detect_combined_email
        )

        return detect_combined_email(
            sender or "",
            subject or "",
            content
        )

    elif input_type == "text":

        return {
            "status": "SKIPPED",
            "message": "General text uses RAG analysis"
        }

    return {
        "status": "INVALID",
        "message": "Unsupported input type"
    }
