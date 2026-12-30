
from src.core.model_manager import predict_with_custom_model
from src.text_detection.sms_detector import detect_sms
from src.text_detection.india_scam_rules import detect_indian_scam_signals


def detect_combined_sms(message):

    # Step 1: Hugging Face model prediction
    model_result = detect_sms(message)

    # Step 2: Indian scam rule analysis
    rule_result = detect_indian_scam_signals(message)

    # Optional retrained TF-IDF + LogisticRegression model prediction
    custom_result = predict_with_custom_model(message)

    # Handle model errors
    if model_result.get("status") in ["ERROR", "INVALID"]:
        return {
            "final_status": "REVIEW",
            "model_analysis": model_result,
            "rule_analysis": rule_result,
            "custom_model_analysis": custom_result
        }

    matched_categories = rule_result.get(
        "matched_categories", []
    )

    if model_result.get("status") == "SKIPPED":
        rule_status = rule_result.get("status", "NO RULE MATCH")
        custom_scam = (
            custom_result
            and custom_result.get("classification") == "scam"
            and (custom_result.get("confidence") or 0) >= 75
        )
        if rule_status == "HIGH RISK" or len(matched_categories) >= 2 or custom_scam:
            final_status = "POTENTIAL SCAM"
        elif rule_status == "REVIEW" or len(matched_categories) == 1:
            final_status = "REVIEW REQUIRED"
        else:
            final_status = "NO OBVIOUS WARNING SIGNS"
        return {
            "original_message": message,
            "final_status": final_status,
            "model_analysis": model_result,
            "rule_analysis": rule_result,
            "custom_model_analysis": custom_result,
            "matched_categories": matched_categories
        }

    model_label = model_result.get(
        "classification", ""
    ).lower()

    model_confidence = model_result.get("confidence", 0)

    # Step 3: Combine both results
    if (
        model_label == "scam" and model_confidence >= 70
    ) or len(matched_categories) >= 2:

        final_status = "POTENTIAL SCAM"

    elif (
        model_label == "scam"
        or len(matched_categories) >= 1
    ):

        final_status = "REVIEW REQUIRED"

    elif model_label == "safe":

        final_status = "NO OBVIOUS WARNING SIGNS"

    elif model_label == "spam":

        final_status = "SPAM"

    else:
        final_status = "REVIEW REQUIRED"

    return {
        "original_message": message,
        "final_status": final_status,
        "model_analysis": model_result,
        "rule_analysis": rule_result,
        "custom_model_analysis": custom_result,
        "matched_categories": matched_categories
    }


if __name__ == "__main__":

    messages = [
        "Your bank account will be blocked. Update your KYC immediately.",
        "Scan this QR code to receive your UPI payment.",
        "Your OTP is 456789. Do not share it with anyone.",
        "Congratulations! You won a lottery prize.",
        "Hello, how are you? Have a nice day."
    ]

    for message in messages:

        print("\n" + "=" * 60)
        print("SMS:", message)

        result = detect_combined_sms(message)

        print("FINAL RESULT:", result["final_status"])
        print("MODEL:", result["model_analysis"])
        print("RULES:", result["rule_analysis"])
