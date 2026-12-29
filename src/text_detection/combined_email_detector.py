
from src.text_detection.email_detector import analyze_email
from src.text_detection.email_ai_detector import classify_email
from src.url_detection.combined_detector import detect_scam_url


def detect_combined_email(sender, subject, body):

    # 1. Rule-based email analysis
    rule_result = analyze_email(sender, subject, body)

    # 2. AI classification
    ai_result = classify_email(subject, body)

    # 3. Extract URLs from email
    urls = rule_result.get("extracted_urls", [])

    url_results = []

    for url in urls:
        result = detect_scam_url(url)
        url_results.append(result)

    # 4. Calculate risk score
    risk_score = rule_result.get("risk_score", 0)

    ai_label = ai_result.get("classification", "").lower()
    ai_confidence = ai_result.get("confidence", 0)

    if ai_label == "scam" and ai_confidence >= 70:
        risk_score = max(risk_score, 75)

    elif ai_label == "spam" and ai_confidence >= 70:
        risk_score = max(risk_score, 40)

    # 5. Check URL threat intelligence
    for result in url_results:

        if result.get("threat_intelligence", {}).get("is_malicious") is True:
            risk_score = 100

        elif result.get("risk_score", 0) >= 50:
            risk_score = max(risk_score, 70)

    risk_score = min(risk_score, 100)

    # 6. Final classification
    if risk_score >= 70:
        final_status = "HIGH RISK"

    elif risk_score >= 40:
        final_status = "SUSPICIOUS"

    else:
        final_status = "LOW RISK"

    return {
        "sender": sender,
        "subject": subject,
        "final_status": final_status,
        "risk_score": risk_score,
        "rule_analysis": rule_result,
        "ai_analysis": ai_result,
        "url_analysis": url_results
    }


if __name__ == "__main__":

    sender = "security@example.com"

    subject = "Urgent: Your bank account will be blocked"

    body = """
    Your account will be suspended.
    Update your KYC immediately.

    Visit http://example.com/verify
    """

    result = detect_combined_email(sender, subject, body)

    print("\n========== EMAIL SCAM REPORT ==========")

    for key, value in result.items():
        print(f"\n{key}: {value}")
