import json
import unittest

from assistant.validator import ValidationError, parse_and_validate

GOOD = {"category": "laboratory", "confidence": 0.9, "priority": "low", "summary": "Lab booking."}


def code_of(raw):
    with unittest.TestCase().assertRaises(ValidationError) as cm:
        parse_and_validate(raw)
    return cm.exception.code


class ValidatorTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(parse_and_validate(json.dumps(GOOD))["category"], "laboratory")

    def test_empty_variants(self):
        for raw in ("", "   \n", None, 123):
            self.assertEqual(code_of(raw), "EMPTY_RESPONSE")

    def test_malformed_and_prose(self):
        self.assertEqual(code_of('{"category": '), "MALFORMED_JSON")
        self.assertEqual(code_of("Sure! " + json.dumps(GOOD)), "MALFORMED_JSON")
        self.assertEqual(code_of("```json\n" + json.dumps(GOOD) + "\n```"), "MALFORMED_JSON")

    def test_not_object(self):
        self.assertEqual(code_of("[1,2]"), "NOT_AN_OBJECT")

    def test_invalid_category(self):
        self.assertEqual(code_of(json.dumps({**GOOD, "category": "sports"})), "INVALID_CATEGORY")
        self.assertEqual(code_of(json.dumps({**GOOD, "category": "Laboratory"})), "INVALID_CATEGORY")

    def test_missing_and_extra(self):
        bad = dict(GOOD); del bad["priority"]
        self.assertEqual(code_of(json.dumps(bad)), "MISSING_FIELD")
        self.assertEqual(code_of(json.dumps({**GOOD, "x": 1})), "UNEXPECTED_FIELD")

    def test_confidence_priority_summary(self):
        for conf in (1.7, -0.1, "0.9", True, None):
            self.assertEqual(code_of(json.dumps({**GOOD, "confidence": conf})), "INVALID_CONFIDENCE")
        self.assertEqual(code_of('{"category":"billing","confidence":NaN,"priority":"low","summary":"x"}'),
                         "INVALID_CONFIDENCE")
        self.assertEqual(code_of(json.dumps({**GOOD, "priority": "urgent"})), "INVALID_PRIORITY")
        self.assertEqual(code_of(json.dumps({**GOOD, "summary": "  "})), "INVALID_SUMMARY")
        self.assertEqual(code_of(json.dumps({**GOOD, "summary": "x" * 201})), "INVALID_SUMMARY")


if __name__ == "__main__":
    unittest.main()
