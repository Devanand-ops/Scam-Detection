
import importlib.util
import os

from huggingface_hub import hf_hub_download
from src.core.model_manager import get_sms_classifier

MODEL_NAME = "rasheq/scam-shield-distilbert"
MODEL_VERSION = "v2.0.0"

_text_utils = None


def _get_text_utils():
    global _text_utils
    if _text_utils is None:
        utility_path = hf_hub_download(
            repo_id=MODEL_NAME,
            filename="text_utils.py",
            revision=MODEL_VERSION
        )
        spec = importlib.util.spec_from_file_location(
            "text_utils",
            utility_path
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _text_utils = mod
    return _text_utils


def detect_sms(message):

    if not message or not message.strip():
        return {"status": "INVALID", "message": "Enter a valid SMS."}

    if len(message.split()) < 3:
        return {
            "status": "REVIEW",
            "message": "SMS is too short for reliable classification."
        }

    if (os.getenv("LOW_MEMORY_MODE") or os.getenv("RENDER", "false")).lower() == "true":
        return {
            "status": "SKIPPED",
            "classification": "UNKNOWN",
            "confidence": 0,
            "message": "Transformer classifier skipped in low-memory mode."
        }

    try:
        text_utils = _get_text_utils()
        cleaned_message = text_utils.prepare_v2(message)

        classifier = get_sms_classifier()

        predictions = classifier(
            cleaned_message,
            truncation=True,
            max_length=256
        )

        if predictions and isinstance(predictions[0], list):
            predictions = predictions[0]

        best_prediction = max(
            predictions,
            key=lambda item: item["score"]
        )

        return {
            "original_message": message,
            "classification": best_prediction["label"],
            "confidence": round(best_prediction["score"] * 100, 2),
            "all_predictions": {
                item["label"]: round(item["score"] * 100, 2)
                for item in predictions
            }
        }

    except Exception as error:
        return {
            "status": "ERROR",
            "message": str(error)
        }


if __name__ == "__main__":

    messages = [
        "Congratulations! You won a free prize. Claim your reward now.",
        "Your bank account will be blocked. Verify your details immediately.",
        "Hello, how are you? Are we meeting tomorrow?",
        "Get amazing discounts on our products today. Shop now!"
    ]

    for message in messages:
        print("\n" + "=" * 60)
        print("SMS:", message)
        print("RESULT:", detect_sms(message))
