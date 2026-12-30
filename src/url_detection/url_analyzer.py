import concurrent.futures
import ipaddress
import re
import socket
import requests
import tldextract
from urllib.parse import urlsplit, unquote


SUSPICIOUS_KEYWORDS = [
    "login", "signin", "verify", "bank", "netbanking", "password",
    "wallet", "otp", "account", "update", "payment", "reward",
    "free", "secure", "kyc", "claim", "refund", "upi", "block",
    "suspend", "parcel", "courier", "lottery", "confirm", "bonus",
    "unlock", "unblock", "reset", "security"
]

SHORTENERS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "is.gd",
    "cutt.ly",
    "shorturl.at",
    "rb.gy",
    "ow.ly"
}

BRAND_NAMES = [
    "google",
    "amazon",
    "paypal",
    "microsoft",
    "facebook",
    "instagram",
    "netflix",
    "apple",
    "sbi",
    "hdfc",
    "icici",
    "axis",
    "kotak",
    "paytm",
    "phonepe",
    "rbi",
    "flipkart",
    "whatsapp",
    "uidai",
    "irctc"
]

SUSPICIOUS_TLDS = {
    "tk", "ml", "ga", "cf", "gq", "xyz", "top", "click",
    "loan", "buzz", "work", "icu", "cam", "rest", "zip", "mov"
}

RISKY_EXTENSIONS = (".apk", ".exe", ".scr", ".bat", ".cmd", ".msi", ".vbs")

RESERVED_TEST_TLDS = {"example", "test", "invalid"}

DOMAIN_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def _normalize_homoglyphs(text):
    replaced = (
        text.lower()
        .replace("0", "o")
        .replace("1", "l")
        .replace("3", "e")
        .replace("4", "a")
        .replace("5", "s")
        .replace("7", "t")
        .replace("@", "a")
        .replace("rn", "m")
        .replace("vv", "w")
    )
    return replaced


def _edit_distance(a, b):
    if abs(len(a) - len(b)) > 2:
        return 3
    dp = list(range(len(b) + 1))
    for i, ch_a in enumerate(a, start=1):
        prev = dp[0]
        dp[0] = i
        for j, ch_b in enumerate(b, start=1):
            cur = dp[j]
            cost = 0 if ch_a == ch_b else 1
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + cost)
            prev = cur
    return dp[-1]


def _extract_domain_parts(domain):
    extracted = tldextract.extract(domain)
    if extracted.suffix:
        return (
            extracted.subdomain,
            extracted.domain.lower(),
            extracted.suffix.lower(),
            f"{extracted.domain}.{extracted.suffix}".lower()
        )
    parts = domain.split(".")
    if len(parts) >= 2:
        suffix = parts[-1].lower()
        domain_part = parts[-2].lower()
        subdomain = ".".join(parts[:-2]).lower()
        return subdomain, domain_part, suffix, f"{domain_part}.{suffix}"
    return "", domain.lower(), "", domain.lower()


def _check_dns_and_public_ips(domain, timeout=2.0):
    """Resolve DNS safely and ensure all resolved IPs are globally routable."""
    def _resolve():
        infos = socket.getaddrinfo(domain, None, type=socket.SOCK_STREAM)
        ips = []
        for info in infos:
            ip_str = info[4][0]
            ip_obj = ipaddress.ip_address(ip_str)
            ips.append(ip_obj)
        return ips

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            ips = pool.submit(_resolve).result(timeout=timeout)
            if not ips:
                return False, False
            all_public = all(ip.is_global for ip in ips)
            return True, all_public
    except socket.gaierror:
        return False, False
    except Exception:
        return None, None


def _check_site_reachable(url, timeout=3.0):
    """Safely check if a public URL responds over HTTP/TLS without following redirects."""
    session = requests.Session()
    session.trust_env = False
    try:
        resp = session.head(
            url,
            timeout=timeout,
            allow_redirects=False,
            headers={"User-Agent": "Mozilla/5.0 (compatible; ScamShield/1.0)"}
        )
        resp.close()
        return True, None
    except requests.exceptions.SSLError:
        return False, "SSL/TLS certificate verification failed (unsafe or fake HTTPS)"
    except requests.exceptions.Timeout:
        return False, "Website connection timed out (not reachable)"
    except requests.exceptions.RequestException:
        return False, "Website is not reachable"
    finally:
        session.close()


def _detect_brand_impersonation_or_typo(domain_part, subdomain):
    tokens = [
        tok for tok in re.split(r"[-.]", f"{subdomain}.{domain_part}")
        if tok
    ]
    reasons = []
    score = 0

    for brand in BRAND_NAMES:
        if brand in domain_part and domain_part != brand:
            score += 45
            reasons.append(f"Possible brand impersonation: {brand}")
            continue

        if brand in subdomain:
            score += 35
            reasons.append(f"Brand name used in subdomain: {brand}")
            continue

        matched_typo = False
        for tok in tokens:
            if tok == brand:
                continue
            normalized = _normalize_homoglyphs(tok)
            normalized_i = normalized.replace("l", "i")
            if brand in (normalized, normalized_i) or (
                len(brand) >= 4 and (brand in normalized or brand in normalized_i)
            ):
                score += 50
                reasons.append(
                    f"Lookalike or homoglyph domain impersonating '{brand}' ({tok})"
                )
                matched_typo = True
                break

            if len(brand) >= 5 and len(tok) >= 4:
                if _edit_distance(tok, brand) <= 1 or (
                    len(brand) >= 6 and _edit_distance(tok, brand) <= 2
                ):
                    score += 50
                    reasons.append(
                        f"Possible typosquatted domain resembling '{brand}' ({tok})"
                    )
                    matched_typo = True
                    break

        if matched_typo:
            break

    return score, reasons


def analyze_url(url, check_dns=True):

    if not isinstance(url, str) or not url.strip():
        return {
            "status": "Invalid",
            "risk_score": 0,
            "reasons": ["Empty URL"]
        }

    url = url.strip()

    if any(ord(char) < 32 or char.isspace() for char in url):
        return {
            "status": "Invalid",
            "risk_score": 0,
            "reasons": ["URL contains invalid or control characters"]
        }

    if "\\" in url:
        return {
            "status": "Invalid",
            "risk_score": 0,
            "reasons": ["Incorrect URL format (contains backslash)"]
        }

    normalized = url if "://" in url else "https://" + url

    try:
        parsed = urlsplit(normalized)
        domain = parsed.hostname

        if not domain:
            raise ValueError("Missing domain")

        if parsed.scheme.lower() not in ("http", "https"):
            raise ValueError("Unsupported URL scheme")

        domain = domain.lower().rstrip(".")

        if parsed.username or parsed.password:
            raise ValueError("URL contains embedded credentials")

    except ValueError as err:
        return {
            "status": "Invalid",
            "risk_score": 0,
            "reasons": [f"Incorrect URL: {err}"]
        }

    # Check if IP address or domain syntax
    is_ip = False
    try:
        ipaddress.ip_address(domain)
        is_ip = True
    except ValueError:
        is_ip = False

    if not is_ip:
        labels = domain.split(".")
        if (
            len(domain) > 253
            or ".." in domain
            or "." not in domain
            or any(not DOMAIN_LABEL_RE.match(lbl) for lbl in labels)
            or labels[-1].isdigit()
            or len(labels[-1]) < 2
        ):
            return {
                "status": "Invalid",
                "risk_score": 0,
                "reasons": ["Incorrect URL: invalid domain format or missing top-level domain"]
            }

    risk_score = 0
    reasons = []

    # 1. HTTPS verification
    if parsed.scheme.lower() != "https":
        risk_score += 10
        reasons.append("HTTPS is not used")

    # 2. IP address detection
    if is_ip:
        risk_score += 30
        reasons.append("IP address used as hostname")

    # 3. Domain extraction (works even for non-PSL suffixes like .example)
    subdomain, domain_part, suffix, registered_domain = _extract_domain_parts(domain)

    # 4. Suspicious keywords
    decoded_url = unquote(url).lower()
    matched_keywords = []
    for keyword in SUSPICIOUS_KEYWORDS:
        if keyword in decoded_url:
            matched_keywords.append(keyword)
            risk_score += 5
            reasons.append(f"Suspicious keyword: {keyword}")

    if len(matched_keywords) >= 3:
        risk_score += 10
        reasons.append("Multiple phishing-related keywords combined in URL")

    # 5. Shortened URL
    if registered_domain in SHORTENERS:
        risk_score += 25
        reasons.append("URL shortening service detected")

    # 6. Suspicious subdomain depth
    sub_labels = [s for s in subdomain.split(".") if s]
    if len(sub_labels) > 2:
        risk_score += 15
        reasons.append("Multiple subdomains detected")

    # 7. Brand impersonation & typosquatting
    brand_score, brand_reasons = _detect_brand_impersonation_or_typo(
        domain_part,
        subdomain
    )
    risk_score += brand_score
    reasons.extend(brand_reasons)

    # 8. Suspicious TLD
    if suffix in SUSPICIOUS_TLDS:
        risk_score += 15
        reasons.append(f"High-risk top-level domain (.{suffix})")

    # 9. URL length
    if len(url) > 100:
        risk_score += 10
        reasons.append("Unusually long URL")

    # 10. Punycode / IDN homograph
    if "xn--" in domain:
        risk_score += 25
        reasons.append("Punycode domain detected")

    # 11. Hyphenated domain
    if domain_part.count("-") >= 2:
        risk_score += 10
        reasons.append("Multiple hyphens in domain")

    # 12. @ in URL or risky executable download path
    if "@" in url:
        risk_score += 25
        reasons.append("URL contains deceptive '@' symbol")

    if parsed.path.lower().endswith(RISKY_EXTENSIONS):
        risk_score += 25
        reasons.append("URL points to a potentially dangerous executable/package")

    # 13. Safe DNS & HTTP/TLS reachability check (SSRF-safe: public IPs only, no redirects)
    domain_exists = None
    site_reachable = None
    if check_dns and not is_ip and suffix not in RESERVED_TEST_TLDS:
        domain_exists, all_public = _check_dns_and_public_ips(domain)
        if domain_exists is False:
            site_reachable = False
            risk_score += 55
            reasons.append(
                "Domain does not resolve in DNS (fake, mistyped, or non-existent website)"
            )
        elif domain_exists is True and all_public is True:
            site_reachable, reach_reason = _check_site_reachable(normalized)
            if site_reachable is False:
                risk_score += 30
                reasons.append(reach_reason or "Website is not reachable")
        elif domain_exists is True and all_public is False:
            site_reachable = False
            risk_score += 50
            reasons.append("Domain resolves to a non-public IP address")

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
        "domain_exists": domain_exists,
        "site_reachable": site_reachable,
        "status": status,
        "risk_score": risk_score,
        "reasons": reasons
    }


if __name__ == "__main__":

    test_urls = [
        "https://example.com",
        "http://paypal-login-verify.com",
        "https://g00gle-verify.com",
        "https://bit.ly/example",
        "http://192.168.1.1/login",
        "https://google.com",
        "https://not-a-valid-domain"
    ]

    for test_url in test_urls:

        print("\nURL:", test_url)

        result = analyze_url(test_url)

        print("Risk:", result["risk_score"])
        print("Status:", result["status"])
        print("Reasons:", result["reasons"])
