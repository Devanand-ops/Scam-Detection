
import sys
from pathlib import Path

# Add project root to Python import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.url_detection.url_analyzer import analyze_url


def test_suspicious_url():
    result = analyze_url(
        "http://example-login-verify.com"
    )

    assert result["risk_score"] > 0
    assert result["status"] != "Invalid"


def test_empty_url():
    result = analyze_url("")

    assert result["status"] == "Invalid"


def test_normal_url():
    result = analyze_url("https://example.com")

    assert result["status"] == "No obvious warning signs"


def test_typosquatted_and_brand_impersonation_urls():
    typo = analyze_url("https://g00gle-login-verify.com", check_dns=False)
    assert typo["risk_score"] >= 50
    assert typo["status"] == "Suspicious"

    impersonation = analyze_url("http://sbi-kyc-verify-account.example/login", check_dns=False)
    assert impersonation["risk_score"] >= 50
    assert impersonation["status"] == "Suspicious"


def test_incorrect_malformed_urls():
    no_tld = analyze_url("https://notarealdomain", check_dns=False)
    assert no_tld["status"] == "Invalid"

    double_dot = analyze_url("https://google..com", check_dns=False)
    assert double_dot["status"] == "Invalid"

    bad_scheme = analyze_url("ftp://example.com", check_dns=False)
    assert bad_scheme["status"] == "Invalid"


def test_nonexistent_dns_fake_domain():
    fake = analyze_url("https://fake-nonexistent-domain-xyz987654.com", check_dns=True)
    assert fake["domain_exists"] is False
    assert fake["site_reachable"] is False
    assert fake["risk_score"] >= 50
    assert fake["status"] == "Suspicious"
    assert any("DNS" in r for r in fake["reasons"])


def test_amazon_vs_amason_fake_unreachable():
    real_site = analyze_url("https://www.amazon.com/", check_dns=True)
    assert real_site["status"] == "No obvious warning signs"
    assert real_site["risk_score"] == 0

    fake_site = analyze_url("https://www.amason.com/", check_dns=True)
    assert fake_site["risk_score"] >= 70
    assert fake_site["status"] == "Suspicious"
    assert fake_site["site_reachable"] is False


if __name__ == "__main__":
    test_suspicious_url()
    test_empty_url()
    test_normal_url()
    test_typosquatted_and_brand_impersonation_urls()
    test_incorrect_malformed_urls()
    test_nonexistent_dns_fake_domain()
    test_amazon_vs_amason_fake_unreachable()

    print("All URL detection tests passed!")
