from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SHELL = ROOT / "apps" / "shell" / "index.html"


class ShellPrototypeSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = SHELL.read_text(encoding="utf-8")

    def test_shell_is_standalone_and_has_no_external_script_or_style(self):
        self.assertIn("EL gaze · 7th-generation desktop prototype", self.html)
        self.assertNotRegex(self.html, r"<script[^>]+src=")
        self.assertNotRegex(self.html, r"<link[^>]+stylesheet")
        self.assertIn("@media(max-width:600px)", self.html)

    def test_search_is_local_first_and_notes_are_device_local(self):
        self.assertIn("function indexEntries()", self.html)
        self.assertIn("function search(q)", self.html)
        self.assertIn("safeSet('elgaze.notes.v1'", self.html)
        self.assertIn("const safeGet", self.html)
        self.assertIn("Search the web with DuckDuckGo", self.html)
        self.assertIn("No search API or telemetry", (ROOT / "docs" / "app-platform.md").read_text())

    def test_rising_launcher_and_boot_intro_are_present(self):
        self.assertIn('id="appShelf"', self.html)
        self.assertIn('id="shelfTitle">Start', self.html)
        self.assertIn('data-screen-action="sleep"', self.html)
        self.assertIn('class="shelfBody"', self.html)
        self.assertIn('.shelfTabs{flex-direction:column', self.html)
        self.assertIn('data-shelf-tab="pinned"', self.html)
        self.assertIn("e.code==='Space'", self.html)
        self.assertIn('id="bootScreen"', self.html)
        self.assertIn('class="bootSegments"', self.html)
        self.assertIn("function finishBoot()", self.html)

    def test_minimal_desktop_and_wallpaper_controls_are_present(self):
        self.assertIn('class="desktopCanvas"', self.html)
        self.assertIn('class="centerLogo"', self.html)
        self.assertIn('class="taskbar"', self.html)
        self.assertIn('id="wallpaperToggle"', self.html)
        self.assertIn('id="quickSettings"', self.html)
        self.assertIn('id="notificationCenter"', self.html)
        self.assertIn('data-quick-toggle', self.html)
        self.assertIn('Device settings are unchanged', self.html)
        self.assertIn('data-wallpaper-choice="glacier"', self.html)
        self.assertIn('id="wallpaperFile"', self.html)
        self.assertIn('function applyWallpaper(value)', self.html)
        self.assertNotIn('id="homeHero"', self.html)

    def test_brand_assets_and_social_metadata_are_present(self):
        self.assertNotIn('>Eg</div>', self.html)
        self.assertIn('property="og:image"', self.html)
        self.assertTrue((ROOT / "assets" / "el-gaze-symbol.png").is_file())
        self.assertTrue((ROOT / "apps" / "shell" / "og-preview.svg").is_file())

    def test_notepad_has_tabbed_document_controls_and_shortcuts(self):
        self.assertIn('data-note-select', self.html)
        self.assertIn('data-note-close', self.html)
        self.assertIn('function closeTextDoc(id)', self.html)
        self.assertIn("e.key==='Tab'&&tabs.length>1", self.html)
        self.assertIn('Save to device', self.html)

    def test_app_registry_and_safe_integration_statuses_exist(self):
        for expected in ("Gaze Search", "EL Assistant", "Files & Spaces", "Notes", "EL Notepad", "EL Word", "EL Excel", "EL PowerPoint", "Calculator", "Web Browser", "App Center", "Calendar & Clock", "Terminal", "App Foundry", "Focus Workspace", "Security Lab", "Wallpaper Studio", "System Settings"):
            self.assertIn(expected, self.html)
        self.assertIn("state:'Planned'", self.html)
        self.assertIn("No scanners, password tools, exploit tools, or network actions", self.html)

    def test_inline_javascript_parses(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is not installed")
        scripts = re.findall(r"<script>(.*?)</script>", self.html, flags=re.S)
        self.assertEqual(len(scripts), 1)
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as f:
            f.write(scripts[0])
            f.flush()
            subprocess.run([node, "--check", f.name], check=True, capture_output=True, text=True)


if __name__ == "__main__":
    unittest.main()
