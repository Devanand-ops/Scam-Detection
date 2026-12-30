
from src.core.security import (
    validate_url,
    validate_content
)


TEST_CASES = [

    ("Public URL", "https://example.com", True),

    ("Localhost", "http://localhost", False),

    ("Loopback IP", "http://127.0.0.1", False),

    ("Private IP", "http://192.168.1.1", False),

    ("Internal IP", "http://10.0.0.1", False),

    ("Link-local IP", "http://169.254.169.254", False),

    ("IPv6 Loopback", "http://[::1]", False),

    ("File Protocol", "file:///example.txt", False),

    ("FTP Protocol", "ftp://example.com", False),

    ("URL Credentials", "https://user:pass@example.com", False),

    ("Invalid Port", "https://example.com:8080", False),

    ("Empty URL", "", False),

    ("Invalid URL", "not-a-url", False),

    ("Missing TLD URL", "https://fakewebsite", False),

    ("Consecutive Dots URL", "https://google..com", False),

    ("Numeric TLD URL", "https://google.123", False)

]


def main():

    passed = 0
    total = 0

    print("===== BACKEND SECURITY TEST =====")

    for name, url, expected in TEST_CASES:

        total += 1

        try:

            validate_url(url)
            actual = True

        except ValueError:

            actual = False

        success = actual == expected

        print("\nTesting:", name)
        print("Expected:", expected)
        print("Actual:", actual)

        print(
            "Result:",
            "PASSED" if success else "FAILED"
        )

        if success:
            passed += 1

    # Content validation tests

    content_cases = [

        ("Normal content", "Hello world", True),

        ("Empty content", "", False),

        ("Oversized content", "A" * 10001, False),

        ("Null character", "Hello\x00world", False)

    ]

    for name, content, expected in content_cases:

        total += 1

        try:

            validate_content(content)
            actual = True

        except ValueError:

            actual = False

        success = actual == expected

        print(
            "\nTesting:", name,
            "- PASSED" if success else "- FAILED"
        )

        if success:
            passed += 1

    print("\n===== FINAL SECURITY REPORT =====")

    print("Total Tests:", total)
    print("Passed:", passed)
    print("Failed:", total - passed)

    print(
        f"Pass Rate: {passed / total * 100:.2f}%"
    )

    return 0 if passed == total else 1


if __name__ == "__main__":

    raise SystemExit(main())
