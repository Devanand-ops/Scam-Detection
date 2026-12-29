
import os
import json

from src.llm.groq_client import call_groq_with_retry
from src.llm.prompts import SYSTEM_PROMPT
from src.llm.response_validator import parse_and_validate_llm_response


MODEL_NAME = os.getenv("GROQ_MODEL")


def analyze_with_llm(content):

    if not content or not content.strip():
        return {
            "status": "INVALID",
            "message": "Content cannot be empty"
        }

    if not MODEL_NAME:
        return {
            "status": "ERROR",
            "message": "GROQ_MODEL is missing in .env"
        }

    call_result = call_groq_with_retry(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": json.dumps({
                    "content_to_analyze": content
                })
            }
        ],
        temperature=0.1,
        max_completion_tokens=1500,
        response_format={
            "type": "json_object"
        }
    )

    if call_result.get("status") != "SUCCESS":
        return {
            "status": "ERROR",
            "error_type": call_result.get("error_type", "API_ERROR"),
            "message": call_result.get("message", "Groq API request failed"),
            "attempts": call_result.get("attempts", 1)
        }

    response = call_result["response"]
    choices = getattr(response, "choices", None) or []
    raw_content = getattr(getattr(choices[0], "message", None), "content", None) if choices else None

    validation = parse_and_validate_llm_response(raw_content)

    if validation["malformed"] or validation["analysis"] is None:
        return {
            "status": "ERROR",
            "error_type": "MALFORMED_RESPONSE",
            "message": "; ".join(validation["errors"])
        }

    return {
        "status": "SUCCESS",
        "analysis": validation["analysis"],
        "response_validation": {
            "valid": validation["valid"],
            "incomplete": validation["incomplete"],
            "errors": validation["errors"]
        }
    }


if __name__ == "__main__":

    content = input("Enter suspicious content: ")

    result = analyze_with_llm(content)

    print("\n===== AI SCAM ANALYSIS =====\n")

    print(json.dumps(result, indent=4))
