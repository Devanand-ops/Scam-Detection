
import unittest

from src.core.assessment_validator import (
    validate_assessment
)


class TestAssessmentValidator(unittest.TestCase):

    def test_valid_low_risk(self):

        assessment = {
            "classification": "NO_OBVIOUS_WARNING_SIGNS",
            "risk_level": "LOW",
            "risk_score": 15,
            "analysis_complete": True,
            "conflict_detected": False
        }

        result = validate_assessment(assessment)

        self.assertTrue(result["valid"])


    def test_valid_high_risk(self):

        assessment = {
            "classification": "POTENTIAL_SCAM",
            "risk_level": "HIGH",
            "risk_score": 70,
            "analysis_complete": True,
            "conflict_detected": False
        }

        result = validate_assessment(assessment)

        self.assertTrue(result["valid"])


    def test_valid_uncertain(self):

        assessment = {
            "classification": "UNCERTAIN",
            "risk_level": "UNKNOWN",
            "risk_score": None,
            "analysis_complete": False,
            "conflict_detected": False
        }

        result = validate_assessment(assessment)

        self.assertTrue(result["valid"])


    def test_invalid_score(self):

        assessment = {
            "classification": "POTENTIAL_SCAM",
            "risk_level": "CRITICAL",
            "risk_score": 150,
            "analysis_complete": True,
            "conflict_detected": False
        }

        result = validate_assessment(assessment)

        self.assertFalse(result["valid"])


    def test_incomplete_reassuring_result(self):

        assessment = {
            "classification": "NO_OBVIOUS_WARNING_SIGNS",
            "risk_level": "LOW",
            "risk_score": 10,
            "analysis_complete": False,
            "conflict_detected": False
        }

        result = validate_assessment(assessment)

        self.assertFalse(result["valid"])


    def test_conflicting_risk(self):

        assessment = {
            "classification": "NO_OBVIOUS_WARNING_SIGNS",
            "risk_level": "CRITICAL",
            "risk_score": 90,
            "analysis_complete": True,
            "conflict_detected": True
        }

        result = validate_assessment(assessment)

        self.assertFalse(result["valid"])


    def test_invalid_classification(self):

        assessment = {
            "classification": "INVALID",
            "risk_level": "LOW",
            "risk_score": 10,
            "analysis_complete": True,
            "conflict_detected": False
        }

        result = validate_assessment(assessment)

        self.assertFalse(result["valid"])


if __name__ == "__main__":

    unittest.main(verbosity=2)
