
import os
from src.core.model_manager import get_sms_classifier


def classify_email(subject, body):

    email_text = f"""
    Subject: {subject}
    Email Content: {body}
    """

    if not subject.strip() and not body.strip():
        return {
            "status": "INVALID",
            "message": "Email subject and body are empty."
        }

    if (os.getenv("LOW_MEMORY_MODE") or os.getenv("RENDER", "false")).lower() == "true":
        return {
            "status": "SKIPPED",
            "classification": "UNKNOWN",
            "confidence": 0,
            "message": "Transformer classifier skipped in low-memory mode."
        }

    try:
        classifier = get_sms_classifier()
        result = classifier(
            email_text,
            truncation=True
        )[0]

        return {
            "classification": result["label"],
            "confidence": round(result["score"] * 100, 2)
        }

    except Exception as error:
        return {
            "status": "ERROR",
            "message": str(error)
        }


if __name__ == "__main__":

    test_emails = [
        (
            "Urgent Account Verification",
            "Your bank account will be blocked. Click here to update your KYC."
        ),
        (
            "Congratulations!",
            "You have won a lottery prize. Pay the processing fee to claim it."
        ),
        (
            "Meeting Reminder",
            "Our project meeting is scheduled for tomorrow at 10 AM."
        )
    ]

    for subject, body in test_emails:

        print("\n-----------------------------")
        print("Subject:", subject)

        print(
            "Result:",
            classify_email(subject, body)
        )
