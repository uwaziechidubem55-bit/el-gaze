import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "smoke-test-iso.sh"


class IsoSmokeScriptTests(unittest.TestCase):
    def run_with_mock_qemu(self, lightdm_active=True):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            iso = root / "candidate.iso"
            iso.write_bytes(b"fake ISO payload")
            (root / "candidate.iso.sha256").write_text(
                f"{hashlib.sha256(iso.read_bytes()).hexdigest()}  {iso}\n",
                encoding="utf-8",
            )
            bindir = root / "bin"
            bindir.mkdir()
            mock = bindir / "qemu-system-x86_64"
            state = "ActiveState=active" if lightdm_active else "ActiveState=failed"
            mock.write_text(
                "#!/usr/bin/env bash\n"
                "for arg in \"$@\"; do\n"
                "  case \"$arg\" in file:*) log=\"${arg#file:}\";; esac\n"
                "done\n"
                f"printf '%s\\n' '=== END EL GAZE GRAPHICS DIAGNOSTICS ===' '{state}' > \"$log\"\n"
                "sleep 60\n",
                encoding="utf-8",
            )
            mock.chmod(0o755)
            log = root / "qemu.log"
            env = os.environ.copy()
            env["PATH"] = f"{bindir}:{env['PATH']}"
            env["EL_GAZE_QEMU_LOG"] = str(log)
            env["EL_GAZE_QEMU_TIMEOUT"] = "5"
            return subprocess.run(
                ["bash", str(SCRIPT), str(iso)],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                timeout=10,
            )

    def test_accepts_checksum_verified_boot_with_active_lightdm(self):
        result = self.run_with_mock_qemu(lightdm_active=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("LightDM was active", result.stdout)

    def test_rejects_boot_diagnostics_when_lightdm_failed(self):
        result = self.run_with_mock_qemu(lightdm_active=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("LightDM did not report active", result.stderr)


if __name__ == "__main__":
    unittest.main()
