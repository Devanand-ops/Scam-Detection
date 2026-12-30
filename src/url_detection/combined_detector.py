import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.url_detection.url_analyzer import analyze_url
from src.url_detection.urlhaus_checker import check_urlhaus
from src.url_detection.redirect_analyzer import analyze_redirects


def detect_scam_url(url):

    print("\nStarting Scam URL Detection...")

    # Layer 1: Rule-based detection
    rule_result = analyze_url(url)

    if rule_result.get("status") == "Invalid":
        return {
            "url": url,
            "status": "INVALID",
            "final_status": "Invalid URL",
            "risk_score": 0,
            "rule_analysis": rule_result
        }

    # Layer 2: Threat intelligence
    threat_result = check_urlhaus(url)

    # Layer 3: Redirect analysis
    redirect_result = {
    "status": "DISABLED",
    "redirect_chain": [],
    "message": (
        "Live URL fetching is disabled "
        "for security reasons."
    )
}

    # Combine results
    risk_score = rule_result["risk_score"]

    if threat_result.get("is_malicious") is True:
        risk_score = max(risk_score, 90)

    risk_score = min(risk_score, 100)

    if threat_result.get("is_malicious") is True:
        status = "Malicious"
    elif risk_score >= 50:
        status = "Suspicious"
    elif risk_score >= 20:
        status = "Needs Review"
    else:
        status = "No obvious warning signs"

    return {
        "url": url,
        "final_status": status,
        "risk_score": risk_score,
        "rule_analysis": rule_result,
        "threat_intelligence": threat_result,
        "redirect_analysis": redirect_result
    }


if __name__ == "__main__":

    test_url = "http://example.com"

    result = detect_scam_url(test_url)

    print("\n========== FINAL RESULT ==========")

    print("URL:", result["url"])
    print("Status:", result["final_status"])
    print("Risk Score:", result["risk_score"])

    print("\nRule Analysis:")
    print(result["rule_analysis"])

    print("\nThreat Intelligence:")
    print(result["threat_intelligence"])
