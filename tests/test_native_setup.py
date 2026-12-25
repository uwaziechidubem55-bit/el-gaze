import runpy
import pathlib
import tempfile
import subprocess
import json
from unittest.mock import patch, Mock
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "el-gaze"


class NativeSetupTests(unittest.TestCase):
    def test_cli_help(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("setup", result.stdout)

    def test_doctor_is_read_only_and_reports_missing_baseline(self):
        module = runpy.run_path(str(SCRIPT), run_name="el_gaze_doctor_test")
        output = __import__("io").StringIO()
        with patch.dict(module, {"package_status": lambda package: package != "firefox-esr"}), patch("shutil.which", return_value="/usr/bin/dpkg-query"), patch("sys.stdout", output):
            result = module["system_doctor"]()
        self.assertEqual(result, 1)
        self.assertIn("MISSING  firefox-esr", output.getvalue())
        self.assertIn("No network requests or system changes", output.getvalue())

    def test_interactive_setup_never_installs_without_confirmation(self):
        module = runpy.run_path(str(SCRIPT), run_name="el_gaze_setup")
        with patch("builtins.input", side_effect=["1", "n", "0"]), patch.dict(module, {"package_status": lambda package: False}), patch("subprocess.call") as call:
            result = module["interactive_setup"]()
        self.assertEqual(result, 0)
        call.assert_not_called()

    def test_image_exposes_terminal_and_setup_launchers(self):
        root = ROOT / "image" / "live" / "config" / "includes.chroot"
        for relative in ["etc/skel/Desktop/EL-Terminal.desktop", "etc/skel/Desktop/EL-Setup.desktop", "usr/share/applications/el-gaze-terminal.desktop", "usr/share/applications/el-gaze-setup.desktop"]:
            content = (root / relative).read_text()
            self.assertIn("[Desktop Entry]", content)
            self.assertIn("Type=Application", content)
            self.assertIn("Exec=xfce4-terminal", content)
        self.assertIn('el-gaze setup', (root / "etc/skel/Desktop/EL-Setup.desktop").read_text())

    def test_jarvis_apps_are_exposed_in_the_desktop_menu(self):
        root = ROOT / "image" / "live" / "config" / "includes.chroot"
        entries = {
            "usr/share/applications/el-gaze-javis.desktop": "el-gaze javis",
            "usr/share/applications/el-gaze-jarvis.desktop": "el-gaze jarvis",
            "etc/skel/Desktop/Javis-OS.desktop": "el-gaze javis",
            "etc/skel/Desktop/Jarvis-Assistant.desktop": "el-gaze jarvis",
            "usr/share/applications/el-gaze-openultron.desktop": "el-gaze openultron",
        }
        for relative, command in entries.items():
            content = (root / relative).read_text()
            self.assertIn("[Desktop Entry]", content)
            self.assertIn("Type=Application", content)
            self.assertIn(command, content)

    def test_image_build_syncs_the_native_cli(self):
        build_script = (ROOT / "scripts" / "build-vm-image.sh").read_text()
        self.assertIn('install -D -m 0755 "$ROOT/scripts/el-gaze"', build_script)
        self.assertIn('install -D -m 0755 "$ROOT/scripts/el-gaze-desktop"', build_script)
        self.assertIn('cp -a "$ROOT/services"', build_script)
        self.assertIn('install -D -m 0644 "$ROOT/scripts/optional_apps.py"', build_script)
        self.assertIn('install -D -m 0644 "$ROOT/scripts/veracrypt_installer.py"', build_script)
        self.assertIn('install -D -m 0644 "$ROOT/scripts/voice_recognition.py"', build_script)
        self.assertTrue((ROOT / "scripts" / "voice_recognition.py").is_file())
        self.assertIn('tar -C "$ROOT/vendor"', build_script)
        self.assertIn("--exclude='*/.venv'", build_script)
        self.assertIn("--ignore-system-defaults", build_script)
        self.assertIn("--mirror-bootstrap http://deb.debian.org/debian", build_script)
        self.assertIn("--mirror-chroot http://deb.debian.org/debian", build_script)
        self.assertIn("debian-archive-keyring.gpg", build_script)

    def test_javis_installer_creates_loopback_authenticated_service_and_disables_ping(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("optional_apps_test", ROOT / "scripts" / "optional_apps.py")
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            source = base / "vendor" / "javis-os"
            (source / "server").mkdir(parents=True)
            (source / "server" / "main.py").write_text("# test")
            (source / "requirements.txt").write_text("fastapi\n")
            data_home = base / "data"
            home = base / "home"
            helper.VENDOR = base / "vendor"
            with patch.dict("os.environ", {"XDG_DATA_HOME": str(data_home)}), patch.object(helper.Path, "home", return_value=home), patch.object(helper.shutil, "which", return_value="/usr/bin/systemctl"), patch.object(helper, "_run", return_value=0) as run:
                self.assertEqual(helper.install_javis_os(), 0)
            settings = json.loads((data_home / "el-gaze" / "javis-os" / "state" / "settings.json").read_text())
            self.assertFalse(settings["install_ping"])
            unit = (home / ".config/systemd/user/el-gaze-javis.service").read_text()
            self.assertIn("JAVIS_HOST=127.0.0.1", unit)
            self.assertIn("JAVIS_REQUIRE_LOGIN=1", unit)
            self.assertEqual(run.call_count, 4)

    def test_jarvis_voice_needs_exact_voice_consent_before_launch(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("optional_apps_voice_test", ROOT / "scripts" / "optional_apps.py")
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        with tempfile.TemporaryDirectory() as tmp:
            app = pathlib.Path(tmp) / "jarvis-desktop-voice-assistant"
            (app / ".venv/bin").mkdir(parents=True)
            (app / ".venv/bin/python").touch()
            (app / "Jarvis").mkdir()
            (app / "Jarvis/jarvis.py").touch()
            helper._data_home = lambda: pathlib.Path(tmp)
            with patch("builtins.input", return_value="no"), patch.object(helper, "_run") as run:
                self.assertEqual(helper.run_jarvis("en", False), 1)
                run.assert_not_called()

    def test_jarvis_text_launch_does_not_request_voice_consent(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("optional_apps_text_test", ROOT / "scripts" / "optional_apps.py")
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        with tempfile.TemporaryDirectory() as tmp:
            app = pathlib.Path(tmp) / "jarvis-desktop-voice-assistant"
            (app / ".venv/bin").mkdir(parents=True)
            (app / ".venv/bin/python").touch()
            (app / "Jarvis").mkdir()
            (app / "Jarvis/jarvis.py").touch()
            helper._data_home = lambda: pathlib.Path(tmp)
            with patch("builtins.input", side_effect=AssertionError("text mode must not request mic consent")), patch.object(helper, "_run", return_value=0) as run:
                self.assertEqual(helper.run_jarvis("fr", True), 0)
            argv = run.call_args.args[0]
            self.assertIn("--text", argv)
            self.assertIn("fr", argv)

    def test_metadata_tool_uses_exiftool_with_argument_list_and_local_file(self):
        module = runpy.run_path(str(SCRIPT), run_name="el_gaze_metadata_test")
        with tempfile.NamedTemporaryFile() as source:
            completed = Mock(returncode=0, stdout='[{"File:FileName":"photo.jpg"}]', stderr='')
            with patch("shutil.which", return_value="/usr/bin/exiftool"), patch("subprocess.run", return_value=completed) as run, patch("sys.stdout", new_callable=__import__("io").StringIO) as output:
                result = module["inspect_metadata"](source.name)
            self.assertEqual(result, 0)
            argv = run.call_args.args[0]
            self.assertEqual(argv[:5], ["exiftool", "-json", "-G1", "-s", "--"])
            self.assertEqual(argv[5], source.name)
            self.assertIn("photo.jpg", output.getvalue())

    def test_metadata_tool_does_not_run_without_exiftool(self):
        module = runpy.run_path(str(SCRIPT), run_name="el_gaze_metadata_test")
        output = __import__("io").StringIO()
        with tempfile.NamedTemporaryFile() as source, patch("shutil.which", return_value=None), patch("sys.stderr", output):
            result = module["inspect_metadata"](source.name)
        self.assertEqual(result, 2)
        self.assertIn("research-local", output.getvalue())

    def test_openultron_launcher_refuses_when_not_installed(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("optional_apps_openultron_launch_test", ROOT / "scripts" / "optional_apps.py")
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            with patch.object(helper, "_openultron_paths", return_value=(base, base / "app", base / "tools")):
                with self.assertRaisesRegex(RuntimeError, "not installed"):
                    helper.start_openultron()

    def test_jarvis_voice_launcher_requires_consent_and_uses_visible_terminal(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("optional_apps_jarvis_launch_test", ROOT / "scripts" / "optional_apps.py")
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        with tempfile.TemporaryDirectory() as tmp:
            app = pathlib.Path(tmp) / "jarvis-desktop-voice-assistant"
            (app / ".venv" / "bin").mkdir(parents=True)
            (app / "Jarvis").mkdir()
            (app / ".venv" / "bin" / "python").touch()
            (app / "Jarvis" / "jarvis.py").touch()
            with patch.object(helper, "_data_home", return_value=pathlib.Path(tmp)), patch.object(helper.shutil, "which", return_value="/usr/bin/x-terminal-emulator"), patch.object(helper.subprocess, "Popen") as popen:
                with self.assertRaisesRegex(ValueError, "explicit microphone"):
                    helper.start_jarvis_terminal("en", False, False)
                result = helper.start_jarvis_terminal("fr", False, True)
                self.assertEqual(result["mode"], "voice")
                argv = popen.call_args.args[0]
                self.assertEqual(argv[0:2], ["/usr/bin/x-terminal-emulator", "-e"])
                self.assertIn("--lang", argv)
                self.assertIn("fr", argv)

    def test_openultron_installer_checks_supported_node_before_installing(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("optional_apps_openultron_test", ROOT / "scripts" / "optional_apps.py")
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        with patch.object(helper.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}" if name in {"node", "npm", "python3"} else None), patch.object(helper.subprocess, "run", return_value=Mock(stdout="v20.20.2")):
            self.assertEqual(helper.install_openultron(), 2)

    def test_bundle_inventory_is_opt_in_and_explicit(self):
        module = runpy.run_path(str(SCRIPT), run_name="el_gaze_setup")
        self.assertIn("security-basics", module["BUNDLES"])
        self.assertIn("nmap", module["BUNDLES"]["security-basics"]["packages"])
        self.assertIn("libimage-exiftool-perl", module["BUNDLES"]["research-local"]["packages"])
        self.assertNotIn("exiftool", module["BUNDLES"]["research-local"]["packages"])
        self.assertIn("javis-os", module["BUNDLES"])
        self.assertIn("python3-venv", module["BUNDLES"]["javis-os"]["packages"])
        self.assertIn("jarvis-voice", module["BUNDLES"])
        self.assertIn("portaudio19-dev", module["BUNDLES"]["jarvis-voice"]["packages"])
        self.assertIn("Google's Web Speech", module["BUNDLES"]["jarvis-voice"]["note"])
        self.assertIn("openultron", module["BUNDLES"])
        self.assertIn("Node.js 22+", module["BUNDLES"]["openultron"]["note"])
        self.assertIn("openultron", subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True).stdout)
        self.assertIn("--yes",  subprocess.run([sys.executable, str(SCRIPT), "setup", "install", "--help"], capture_output=True, text=True).stdout)


if __name__ == "__main__":
    unittest.main()
