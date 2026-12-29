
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


if __name__ == "__main__":
    test_suspicious_url()
    test_empty_url()
    test_normal_url()

    print("All URL detection tests passed!")
