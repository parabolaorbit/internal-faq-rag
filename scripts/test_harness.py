import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harness_diagnostics import redact

ROOT = Path(__file__).resolve().parents[1]

class HarnessTests(unittest.TestCase):
    def test_redaction(self):
        with patch.dict(os.environ, {"CODEX_API_KEY": "test-secret"}):
            self.assertEqual(redact("error test-secret"), "error [REDACTED]")
        self.assertNotIn("user:password", redact("postgresql://user:password@localhost/db"))

    def test_gate_shell_syntax(self):
        subprocess.run(["bash", "-n", str(ROOT / "scripts/quality-gate.sh")], check=True)

    def test_missing_tests_fails_before_python(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(["bash", str(ROOT / "scripts/quality-gate.sh")],
                                    cwd=directory, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Missing tests directory", result.stdout)

    def test_patch_with_secret_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source"
            target = Path(directory) / "target"
            source.write_text("test-secret")
            result = subprocess.run(["python", str(ROOT / "scripts/harness_diagnostics.py"),
                                     str(source), str(target), "--patch"],
                                    env={**os.environ, "CODEX_API_KEY": "test-secret"})
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(target.exists())

if __name__ == "__main__":
    unittest.main()
