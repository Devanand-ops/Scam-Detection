
import requests
import json

API_URL = "http://127.0.0.1:8000/api/detect"

urls = [
    "https://account-unblock.example/login",
    "https://github.com"
]

for url in urls:

    print("\n" + "=" * 60)
    print("Testing URL:", url)

    response = requests.post(
        API_URL,
        json={
            "input_type": "url",
            "content": url
        },
        timeout=180
    )

    print("HTTP Status:", response.status_code)

    data = response.json()

    print("Backend Status:", data.get("status"))

    print("\nTRADITIONAL DETECTION:")
    print(json.dumps(
        data.get("traditional_detection"),
        indent=4
    ))

    print("\nAI ASSESSMENT:")
    print(json.dumps(
        data.get("ai_assessment"),
        indent=4
    ))

    print("\nFINAL ASSESSMENT:")
    print(json.dumps(
        data.get("final_assessment"),
        indent=4
    ))

    if data.get("status") == "PARTIAL":
        print("\nRAG ANALYSIS:")
        print(json.dumps(
            data.get("rag_analysis"),
            indent=4
        ))
