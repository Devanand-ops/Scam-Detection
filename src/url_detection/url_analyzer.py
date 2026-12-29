
import re
import ipaddress
import tldextract
from urllib.parse import urlsplit, unquote


SUSPICIOUS_KEYWORDS = [
    "login", "verify", "bank", "password",
    "wallet", "otp", "account", "update",
    "payment", "reward", "free", "secure"
]

SHORTENERS = [
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "is.gd",
    "cutt.ly",
    "shorturl.at"
]

BRAND_NAMES = [
    "google",
    "amazon",
    "paypal",
    "microsoft",
    "facebook",
    "instagram",
    "netflix",
    "sbi",
    "hdfc",
    "icici"
]


def analyze_url(url):

    if not isinstance(url, str) or not url.strip():
        return {
            "status": "Invalid",
            "risk_score": 0,
            "reasons": ["Empty URL"]
        }

    url = url.strip()

    if any(ord(char) < 32 for char in url):
        return {
            "status": "Invalid",
            "risk_score": 0,
            "reasons": ["URL contains control characters"]
        }

    normalized = url if "://" in url else "https://" + url

    try:
        parsed = urlsplit(normalized)
        domain = parsed.hostname

        if not domain:
            raise ValueError("Missing domain")

        domain = domain.lower().rstrip(".")

        if parsed.username or parsed.password:
            raise ValueError("URL contains embedded credentials")

    except ValueError:
        return {
            "status": "Invalid",
            "risk_score": 0,
            "reasons": ["Invalid URL"]
        }

    risk_score = 0
    reasons = []

    # 1. HTTPS verification
    if parsed.scheme.lower() != "https":
        risk_score += 10
        reasons.append("HTTPS is not used")

    # 2. IP address detection
    try:
        ipaddress.ip_address(domain)
        risk_score += 30
        reasons.append("IP address used as hostname")
    except ValueError:
        pass

    # 3. Domain extraction
    extracted = tldextract.extract(domain)

    registered_domain = (
        f"{extracted.domain}.{extracted.suffix}"
        if extracted.suffix
        else domain
    )

    subdomain = extracted.subdomain

    # 4. Suspicious keywords
    for keyword in SUSPICIOUS_KEYWORDS:
        if keyword in unquote(url).lower():
            risk_score += 5
            reasons.append(
                f"Suspicious keyword: {keyword}"
            )

    # 5. Shortened URL
    if registered_domain in SHORTENERS:
        risk_score += 25
        reasons.append("URL shortening service detected")

    # 6. Suspicious subdomain
    if len(subdomain.split(".")) > 2:
        risk_score += 15
        reasons.append("Multiple subdomains detected")

    # 7. Brand impersonation
    domain_part = extracted.domain.lower()

    for brand in BRAND_NAMES:

        if brand in domain_part and domain_part != brand:
            risk_score += 25
            reasons.append(
                f"Possible brand impersonation: {brand}"
            )

    # 8. URL length
    if len(url) > 100:
        risk_score += 10
        reasons.append("Unusually long URL")

    # 9. Punycode
    if "xn--" in domain:
        risk_score += 20
        reasons.append("Punycode domain detected")

    # 10. Hyphenated domain
    if domain_part.count("-") >= 2:
        risk_score += 10
        reasons.append("Multiple hyphens in domain")

    risk_score = min(risk_score, 100)

    if risk_score >= 50:
        status = "Suspicious"
    elif risk_score >= 20:
        status = "Needs Review"
    else:
        status = "No obvious warning signs"

    return {
        "url": url,
        "domain": domain,
        "registered_domain": registered_domain,
        "status": status,
        "risk_score": risk_score,
        "reasons": reasons
    }


if __name__ == "__main__":

    test_urls = [
        "https://example.com",
        "http://paypal-login-verify.com",
        "https://bit.ly/example",
        "http://192.168.1.1/login",
        "https://google.com"
    ]

    for test_url in test_urls:

        print("\nURL:", test_url)

        result = analyze_url(test_url)

        print("Risk:", result["risk_score"])
        print("Status:", result["status"])
        print("Reasons:", result["reasons"])
