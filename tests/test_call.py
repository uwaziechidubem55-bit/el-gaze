from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class CallLauncherTests(unittest.TestCase):
    def run_call(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "call"), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            env={"PATH": "/usr/bin:/bin"},
        )

    def test_rejects_unrecognized_phrase_without_starting_service(self):
        result = self.run_call("someone")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Usage: call EL", result.stderr)

    def test_fails_closed_when_native_service_is_missing(self):
        result = self.run_call("EL")
        self.assertEqual(result.returncode, 3)
        self.assertIn("native session service is not installed", result.stderr)
        self.assertIn("no microphone, camera", result.stderr)


if __name__ == "__main__":
    unittest.main()
