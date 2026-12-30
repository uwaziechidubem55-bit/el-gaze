from pathlib import Path
import hashlib
import os
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SMOKE = ROOT / "scripts" / "smoke-test-iso.sh"


class QemuSmokeHarnessTests(unittest.TestCase):
    def test_qemu_logs_use_a_dedicated_temp_directory_and_are_uploaded(self):
        smoke = SMOKE.read_text(encoding="utf-8")
        workflow = (ROOT / ".github" / "workflows" / "build-iso.yml").read_text(encoding="utf-8")
        self.assertIn("RUNNER_TEMP", smoke)
        self.assertIn(': > "${LOG}.qemu-stderr"', smoke)
        self.assertIn('printf \'%s\\n\' "$qemu_status" > "$QEMU_EXIT_FILE"', smoke)
        self.assertIn("Upload QEMU boot diagnostics", workflow)
        self.assertIn("if: always()", workflow)
        self.assertIn("el-gaze-qemu-${{ github.run_id }}/*", workflow)

    def test_early_qemu_failure_is_reported_without_waiting_for_timeout(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            qemu = bin_dir / "qemu-system-x86_64"
            qemu.write_text("#!/bin/sh\necho MOCK_QEMU_FAILURE >&2\nexit 7\n", encoding="utf-8")
            qemu.chmod(0o755)
            iso = root / "test.iso"
            iso.write_bytes(b"mock ISO")
            digest = hashlib.sha256(iso.read_bytes()).hexdigest()
            Path(f"{iso}.sha256").write_text(f"{digest}  {iso.name}\n", encoding="utf-8")
            log = root / "new" / "nested" / "qemu.log"
            env = os.environ.copy()
            env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
            env["EL_GAZE_QEMU_LOG"] = str(log)
            env["EL_GAZE_QEMU_TIMEOUT"] = "15"
            started = time.monotonic()
            result = subprocess.run(
                ["bash", str(SMOKE), str(iso)],
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=8,
                check=False,
            )
            elapsed = time.monotonic() - started
            self.assertNotEqual(result.returncode, 0)
            self.assertLess(elapsed, 8)
            self.assertIn("QEMU/timeout exit status: 7", result.stdout)
            self.assertIn("MOCK_QEMU_FAILURE", result.stdout)
            self.assertTrue(Path(f"{log}.qemu-stderr").is_file())
