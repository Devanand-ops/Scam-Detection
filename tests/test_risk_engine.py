
from src.core.risk_engine import assess_risk


TEST_CASES = [

    {
        "name": "Normal Message",
        "traditional": None,
        "ai": {
            "classification": "NO_OBVIOUS_WARNING_SIGNS",
            "risk_level": "LOW"
        },
        "expected": "NO_OBVIOUS_WARNING_SIGNS"
    },

    {
        "name": "Lottery Scam",
        "traditional": None,
        "ai": {
            "classification": "POTENTIAL_SCAM",
            "risk_level": "HIGH"
        },
        "expected": "POTENTIAL_SCAM"
    },

    {
        "name": "Conflicting Evidence",
        "traditional": {
            "risk_score": 75
        },
        "ai": {
            "classification": "NO_OBVIOUS_WARNING_SIGNS",
            "risk_level": "LOW"
        },
        "expected": "UNCERTAIN"
    },

    {
        "name": "Malicious URL",
        "traditional": {
            "risk_score": 30,
            "threat_intelligence": {
                "is_malicious": True
            }
        },
        "ai": {
            "classification": "NO_OBVIOUS_WARNING_SIGNS",
            "risk_level": "LOW"
        },
        "expected": "POTENTIAL_SCAM"
    },

    {
        "name": "Unavailable Detection",
        "traditional": None,
        "ai": None,
        "complete": False,
        "expected": "UNCERTAIN"
    },

    {
        "name": "Suspicious Message",
        "traditional": {
            "risk_score": 40
        },
        "ai": {
            "classification": "UNCERTAIN",
            "risk_level": "MEDIUM"
        },
        "expected": "UNCERTAIN"
    },

    {
        "name": "Incomplete Low Risk Analysis",
        "traditional": {
            "risk_score": 10
        },
        "ai": {
            "classification": "NO_OBVIOUS_WARNING_SIGNS",
            "risk_level": "LOW"
        },
        "complete": False,
        "expected": "UNCERTAIN"
    }

]


def main():

    passed = 0

    print("===== HYBRID RISK ENGINE TEST =====")

    for test in TEST_CASES:

        result = assess_risk(
            traditional_result=test["traditional"],
            ai_analysis=test["ai"],
            analysis_complete=test.get("complete", True)
        )

        actual = result["classification"]

        success = actual == test["expected"]

        print("\nTesting:", test["name"])
        print("Risk Score:", result["risk_score"])
        print("Risk Level:", result["risk_level"])
        print("Expected:", test["expected"])
        print("Actual:", actual)
        print("Result:", "PASSED" if success else "FAILED")

        if success:
            passed += 1

    total = len(TEST_CASES)

    print("\n===== FINAL REPORT =====")
    print("Total:", total)
    print("Passed:", passed)
    print("Failed:", total - passed)

    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
