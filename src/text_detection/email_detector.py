
import re
from urllib.parse import urlparse


SUSPICIOUS_WORDS = [
    "urgent",
    "immediately",
    "account suspended",
    "account blocked",
    "verify your account",
    "update your kyc",
    "claim your reward",
    "winner",
    "lottery",
    "password",
    "bank details",
    "otp",
    "click here",
    "limited time"
]


def analyze_email(sender, subject, body):

    email_text = f"{subject} {body}".lower()

    risk_score = 0
    reasons = []

    # 1. Analyze sender address
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", sender):
        risk_score += 30
        reasons.append("Invalid sender email format")

    # 2. Check suspicious words
    for word in SUSPICIOUS_WORDS:

        if word in email_text:
            risk_score += 5
            reasons.append(
                f"Suspicious phrase detected: {word}"
            )

    # 3. Extract links
    urls = re.findall(
        r'https?://[^\s<>"]+',
        body
    )

    for url in urls:

        parsed = urlparse(url)

        if parsed.scheme != "https":
            risk_score += 10
            reasons.append("Email contains a non-HTTPS link")

        if parsed.hostname:
            if parsed.hostname.count(".") >= 3:
                risk_score += 10
                reasons.append("Email contains a URL with many subdomains")

        if "@" in url:
            risk_score += 20
            reasons.append("Email contains a URL with an @ symbol")

    # 4. Limit score
    risk_score = min(risk_score, 100)

    if risk_score >= 50:
        status = "HIGH RISK"
    elif risk_score >= 20:
        status = "SUSPICIOUS"
    else:
        status = "LOW RISK"

    return {
        "sender": sender,
        "subject": subject,
        "risk_score": risk_score,
        "status": status,
        "reasons": reasons,
        "extracted_urls": urls
    }


if __name__ == "__main__":

    sender = "security@example.com"

    subject = "Urgent: Verify your bank account"

    body = """
    Your account has been suspended.
    Click here immediately to update your KYC:
    http://example.com/verify
    """

    result = analyze_email(sender, subject, body)

    print("\nEMAIL ANALYSIS RESULT")
    print("=" * 50)

    for key, value in result.items():
        print(key, ":", value)
