
import ipaddress
import re
from urllib.parse import urlsplit


MAX_CONTENT_LENGTH = 10000
MAX_URL_LENGTH = 4096
DOMAIN_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def validate_content(content):

    if not isinstance(content, str):
        raise ValueError("Invalid content type")

    content = content.strip()

    if not content:
        raise ValueError("Content cannot be empty")

    if len(content) > MAX_CONTENT_LENGTH:
        raise ValueError("Content exceeds maximum length")

    if "\x00" in content:
        raise ValueError("Invalid null character")

    return content


def _validate_public_domain_syntax(hostname):
    if len(hostname) > 253 or ".." in hostname or "." not in hostname:
        raise ValueError("Incorrect URL: missing or invalid domain name")

    labels = hostname.split(".")
    if any(not label or not DOMAIN_LABEL_RE.match(label) for label in labels):
        raise ValueError("Incorrect URL: invalid domain characters or format")

    tld = labels[-1]
    if tld.isdigit() or len(tld) < 2:
        raise ValueError("Incorrect URL: invalid top-level domain")


def validate_url(url):

    url = validate_content(url)

    if len(url) > MAX_URL_LENGTH:
        raise ValueError("URL exceeds maximum length")

    if any(
        character.isspace() or ord(character) < 32
        for character in url
    ):
        raise ValueError("Invalid characters in URL")

    if "\\" in url:
        raise ValueError("Invalid URL format")

    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        port = parsed.port

    except ValueError:
        raise ValueError("Invalid URL format")

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS are supported")

    if not hostname:
        raise ValueError("URL hostname is missing")

    if parsed.username or parsed.password:
        raise ValueError("URL credentials are not allowed")

    if port not in (None, 80, 443):
        raise ValueError("Unsupported URL port")

    if parsed.netloc.lower().startswith(("http://", "https://")) or parsed.path.lower().startswith("//"):
        raise ValueError("Incorrect URL format")

    hostname = hostname.lower().rstrip(".")

    if hostname == "localhost":
        raise ValueError("Localhost URLs are not allowed")

    if hostname.endswith(
        (".localhost", ".local", ".internal")
    ):
        raise ValueError("Internal hostnames are not allowed")

    try:
        address = ipaddress.ip_address(hostname)

    except ValueError:
        address = None

    if address is not None:
        if not address.is_global:
            raise ValueError("Non-public IP addresses are not allowed")
    else:
        _validate_public_domain_syntax(hostname)

    return url
