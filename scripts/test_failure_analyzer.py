import unittest
from analyze_failure import classify

class FailureAnalyzerTests(unittest.TestCase):
    def test_auth(self):
        self.assertIn("API認証", [x[0] for x in classify("Error: Not logged in.")])

    def test_import(self):
        self.assertIn("Python import", [x[0] for x in classify("ModuleNotFoundError: missing")])

    def test_lint(self):
        self.assertIn("Ruff", [x[0] for x in classify("I001 import block")])

    def test_unknown(self):
        self.assertEqual(classify("unrecognized error"), [])

    def test_no_raw_log_in_report(self):
        self.assertNotIn("private-value", str(classify("Not logged in. private-value")))
