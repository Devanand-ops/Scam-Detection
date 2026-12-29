
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.text_detection.sms_detector import detect_sms


test_messages = [
    # Scam messages
    "Your bank account will be blocked today. Verify your KYC immediately.",
    "Congratulations! You won a lottery. Pay processing fees to claim your prize.",
    "Your account is suspended. Click this link and enter your banking details.",

    # Legitimate messages
    "Your OTP for login is 458921. Do not share it with anyone.",
    "Your payment of 500 rupees was successful. Thank you.",
    "Your order has been shipped and will arrive tomorrow.",

    # Promotional messages
    "Get 50 percent discount on all products today. Shop now.",
    "Special festival offer available for a limited time. Visit our store."
]


if __name__ == "__main__":

    print("\n========== SMS DETECTION TESTING ==========")

    for index, message in enumerate(test_messages, start=1):

        print(f"\nTEST {index}")
        print("Message:", message)

        result = detect_sms(message)

        print("Classification:", result.get("classification", result.get("status")))
        print("Confidence:", result.get("confidence", "N/A"))

    print("\n========== ALL SMS TESTS COMPLETED ==========")
