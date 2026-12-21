import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class ImageOverlaySourceTests(unittest.TestCase):
    def test_overlay_includes_runtime_helpers_services_and_offline_help(self):
        script = (ROOT / "scripts" / "build-vm-image.sh").read_text(encoding="utf-8")
        for required in (
            'cp -a "$ROOT/services"',
            '"$ROOT/scripts/optional_apps.py"',
            '"$ROOT/scripts/desktop_apps.py"',
            'cp -a "$ROOT/docs"',
            '"$ROOT/docs/el-gaze-help.md"',
            '"$ROOT/apps" "$ROOT/assets"',
        ):
            with self.subTest(required=required):
                self.assertIn(required, script)

    def test_offline_help_command_and_source_manual_exist(self):
        cli = (ROOT / "scripts" / "el-gaze").read_text(encoding="utf-8")
        manual = ROOT / "docs" / "el-gaze-help.md"
        self.assertIn('sub.add_parser("help"', cli)
        self.assertIn('"docs" / "el-gaze-help.md"', cli)
        self.assertTrue(manual.is_file())
        self.assertIn("## Research and verification tools", manual.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
