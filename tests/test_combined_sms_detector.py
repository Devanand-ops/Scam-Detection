
from src.text_detection.combined_sms_detector import detect_combined_sms


test_cases = [
    {
        "type": "KYC Scam",
        "message": "Your bank account will be blocked. Update your KYC immediately."
    },
    {
        "type": "UPI Scam",
        "message": "Scan this QR code to receive your UPI payment."
    },
    {
        "type": "OTP Safety",
        "message": "Your OTP is 456789. Do not share it with anyone."
    },
    {
        "type": "Lottery Scam",
        "message": "Congratulations! You won a lottery prize. Pay processing fees."
    },
    {
        "type": "Normal Message",
        "message": "Hello, how are you? Have a nice day."
    }
]


if __name__ == "__main__":

    print("\n========== COMBINED SMS DETECTOR ==========")

    for index, test in enumerate(test_cases, start=1):

        print("\n" + "=" * 60)
        print("TEST:", index)
        print("TYPE:", test["type"])
        print("MESSAGE:", test["message"])

        result = detect_combined_sms(test["message"])

        print("FINAL STATUS:", result["final_status"])
        print("MATCHED CATEGORIES:", result.get("matched_categories", []))

    print("\n========== TESTING COMPLETED ==========")
