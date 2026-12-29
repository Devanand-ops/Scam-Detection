
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.url_detection.combined_detector import detect_scam_url

print("TEST FILE STARTED")

def test_url(url):
    print("\n" + "=" * 60)
    print("Testing URL:", url)
    print("=" * 60)

    try:
        result = detect_scam_url(url)

        for key, value in result.items():
            print(f"{key}: {value}")

    except Exception as e:
        print("Detection error:", str(e))


if __name__ == "__main__":
    print("Starting URL detection tests...")

    test_urls = [
        "https://www.google.com",
        "https://example.com",
        "http://login-security-example.com"
    ]

    for url in test_urls:
        test_url(url)

    print("\nALL TESTS COMPLETED")
