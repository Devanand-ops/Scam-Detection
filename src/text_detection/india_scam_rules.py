
import re


SCAM_PATTERNS = {
    "KYC_FRAUD": [
        r"\bkyc\b",
        r"account.{0,30}(block|suspend|freeze)",
        r"(update|verify).{0,20}(bank|account|kyc)",
        r"pan card.{0,20}(block|update|verify)"
    ],

    "UPI_FRAUD": [
        r"upi.{0,30}(pin|collect request)",
        r"(receive|get).{0,20}payment.{0,20}(enter|share).{0,20}pin",
        r"scan.{0,20}qr.{0,20}(receive|get).{0,20}money",
        r"approve.{0,20}(upi|payment).{0,20}request"
    ],

    "OTP_FRAUD": [
        r"(share|send|tell).{0,20}otp",
        r"otp.{0,20}(share|send|tell)",
        r"(bank|account).{0,20}otp.{0,20}(verify|confirm)"
    ],

    "COURIER_FRAUD": [
        r"(parcel|package).{0,30}(held|blocked|failed)",
        r"(delivery|courier).{0,30}(address|fee|payment)",
        r"pay.{0,20}(delivery|customs|release).{0,20}fee"
    ],

    "JOB_FRAUD": [
        r"(work from home|part.time job).{0,30}(earn|income|salary)",
        r"pay.{0,20}(registration|training|joining).{0,20}fee",
        r"guaranteed.{0,20}income"
    ],

    "LOTTERY_FRAUD": [
        r"(won|winner).{0,30}(lottery|prize|reward)",
        r"claim.{0,20}(prize|reward|lottery)",
        r"processing fee.{0,20}(prize|reward)"
    ],

    "REMOTE_ACCESS_FRAUD": [
        r"(install|download).{0,30}(anydesk|teamviewer)",
        r"(screen sharing|remote access).{0,30}(bank|account|payment)"
    ]
}


def detect_indian_scam_signals(message):

    if not message or not message.strip():
        return {
            "risk_score": 0,
            "matched_categories": [],
            "reasons": [],
            "status": "INVALID"
        }

    message = message.lower()

    matched_categories = []
    reasons = []

    for category, patterns in SCAM_PATTERNS.items():

        for pattern in patterns:

            if re.search(pattern, message):

                matched_categories.append(category)
                reasons.append(
                    f"Suspicious {category.replace('_', ' ').lower()} indicator detected."
                )
                break

    risk_score = min(len(matched_categories) * 25, 100)

    if risk_score >= 50:
        status = "HIGH RISK"
    elif risk_score >= 25:
        status = "REVIEW"
    else:
        status = "NO RULE MATCH"

    return {
        "risk_score": risk_score,
        "matched_categories": matched_categories,
        "reasons": reasons,
        "status": status
    }


if __name__ == "__main__":

    test_messages = [
        "Your bank account will be blocked. Update your KYC immediately.",
        "Scan this QR code to receive your UPI payment.",
        "Share your OTP to verify your bank account.",
        "Your parcel is held. Pay delivery fee immediately.",
        "Earn 50000 per month. Pay registration fee today.",
        "Congratulations! You won a lottery prize.",
        "Install AnyDesk to resolve your banking issue.",
        "Your order has been delivered successfully."
    ]

    for message in test_messages:

        print("\nMessage:", message)

        result = detect_indian_scam_signals(message)

        print("Result:", result)
