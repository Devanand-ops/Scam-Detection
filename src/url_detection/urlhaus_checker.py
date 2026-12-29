
import os
import requests
from dotenv import load_dotenv

load_dotenv()

URLHAUS_API = "https://urlhaus-api.abuse.ch/v1/url/"


def check_urlhaus(url):

    api_key = os.getenv("URLHAUS_AUTH_KEY")

    if not api_key:
        return {
            "status": "API_KEY_MISSING",
            "is_malicious": None,
            "message": "URLhaus API key is not configured"
        }

    headers = {
        "Auth-Key": api_key
    }

    data = {
        "url": url
    }

    try:
        response = requests.post(
            URLHAUS_API,
            headers=headers,
            data=data,
            timeout=15
        )

        response.raise_for_status()
        result = response.json()

        query_status = result.get("query_status")

        if query_status == "ok":

            return {
                "status": "FOUND",
                "is_malicious": True,
                "url_status": result.get("url_status"),
                "threat": result.get("threat"),
                "tags": result.get("tags", []),
                "message": "URL found in URLhaus threat database"
            }

        elif query_status == "no_results":

            return {
                "status": "NOT_FOUND",
                "is_malicious": None,
                "message": "URL not found in URLhaus database"
            }

        else:

            return {
                "status": "API_ERROR",
                "is_malicious": None,
                "message": f"URLhaus returned: {query_status}"
            }

    except requests.exceptions.Timeout:

        return {
            "status": "TIMEOUT",
            "is_malicious": None,
            "message": "URLhaus request timed out"
        }

    except requests.exceptions.RequestException:

        return {
            "status": "CONNECTION_ERROR",
            "is_malicious": None,
            "message": "Could not connect to URLhaus"
        }

    except ValueError:

        return {
            "status": "INVALID_RESPONSE",
            "is_malicious": None,
            "message": "Invalid API response"
        }


if __name__ == "__main__":

    print("Starting URLhaus checker...")

    test_url = "http://example.com"

    result = check_urlhaus(test_url)

    print("\nURLhaus Verification")
    print("--------------------")

    for key, value in result.items():
        print(f"{key}: {value}")

    print("\nExecution completed!")
