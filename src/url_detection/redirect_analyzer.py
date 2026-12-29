
import socket
import ipaddress
import requests

from urllib.parse import urlparse, urljoin


REDIRECT_CODES = [301, 302, 303, 307, 308]

MAX_REDIRECTS = 5


def is_public_host(hostname):

    try:
        addresses = socket.getaddrinfo(
            hostname, None, type=socket.SOCK_STREAM
        )

        if not addresses:
            return False

        for address in addresses:

            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                return False

        return True

    except (socket.gaierror, ValueError):
        return False


def validate_url(url):

    try:
        parsed = urlparse(url)

        if parsed.scheme not in ["http", "https"]:
            return False

        if not parsed.hostname:
            return False

        if parsed.username or parsed.password:
            return False

        if parsed.port not in [None, 80, 443]:
            return False

        if not is_public_host(parsed.hostname):
            return False

        return True

    except ValueError:
        return False


def analyze_redirects(url):

    current_url = url
    redirect_chain = []

    session = requests.Session()

    # Avoid using system proxy configuration
    session.trust_env = False

    try:

        for step in range(MAX_REDIRECTS + 1):

            if not validate_url(current_url):

                return {
                    "status": "BLOCKED",
                    "message": "Unsafe URL or destination blocked",
                    "redirect_chain": redirect_chain
                }

            response = session.get(
                current_url,
                allow_redirects=False,
                timeout=(5, 10),
                stream=True,
                headers={
                    "User-Agent": "ScamDetector/1.0"
                }
            )

            try:

                redirect_chain.append({
                    "url": current_url,
                    "status_code": response.status_code
                })

                if response.status_code not in REDIRECT_CODES:

                    return {
                        "status": "COMPLETED",
                        "original_url": url,
                        "final_url": current_url,
                        "total_redirects": len(redirect_chain) - 1,
                        "redirect_chain": redirect_chain
                    }

                location = response.headers.get("Location")

                if not location:

                    return {
                        "status": "INCOMPLETE",
                        "message": "Redirect location missing",
                        "redirect_chain": redirect_chain
                    }

                next_url = urljoin(current_url, location)

            finally:
                response.close()

            if step == MAX_REDIRECTS:

                return {
                    "status": "LIMIT_REACHED",
                    "message": "Maximum redirects exceeded",
                    "redirect_chain": redirect_chain
                }

            current_url = next_url

    except requests.exceptions.RequestException as error:

        return {
            "status": "CONNECTION_ERROR",
            "message": str(error),
            "redirect_chain": redirect_chain
        }

    finally:
        session.close()


if __name__ == "__main__":

    test_url = "https://example.com"

    result = analyze_redirects(test_url)

    print("\nURL REDIRECT ANALYSIS")
    print("---------------------")

    for key, value in result.items():
        print(f"{key}: {value}")
