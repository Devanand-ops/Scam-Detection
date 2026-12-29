
import json

from src.hybrid_detector import detect_hybrid_scam


print("\n===== HYBRID SCAM DETECTOR =====")

print("1. URL Detection")
print("2. SMS Detection")
print("3. Email Detection")
print("4. General Message Detection")

choice = input("\nEnter your choice: ")

input_types = {
    "1": "url",
    "2": "sms",
    "3": "email",
    "4": "text"
}

input_type = input_types.get(choice)

if input_type is None:

    print("Invalid choice")

else:

    sender = None
    subject = None

    if input_type == "email":

        sender = input("Enter sender email: ")
        subject = input("Enter email subject: ")

    content = input("Enter suspicious content: ")

    result = detect_hybrid_scam(
        input_type=input_type,
        content=content,
        sender=sender,
        subject=subject
    )

    print("\n===== FINAL SCAM REPORT =====\n")

    print(json.dumps(result, indent=4, default=str))
