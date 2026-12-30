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

    def test_shell_uses_only_its_local_assistant_script_and_no_external_styles(self):
        self.assertIn("EL gaze · 7th-generation desktop prototype", self.html)
        script_sources = re.findall(r'<script[^>]+src="([^"]+)"', self.html)
        self.assertEqual(script_sources, ["./assistant-core.js", "./speaker-audio.js", "./capability-router.js", "./research-metadata.js", "./image-tools.js", "./calendar-core.js", "./files-core.js", "./presentation-core.js", "./privacy-audit.js", "./ooxml-core.js", "./local-backup.js", "./hologram-core.js", "./desktop-actions.js"] )
        for source in script_sources:
            self.assertTrue((ROOT / "apps" / "shell" / source).is_file())
        self.assertNotRegex(self.html, r"<link[^>]+stylesheet")
        self.assertIn("@media(max-width:600px)", self.html)

    def test_search_is_local_first_and_notes_are_device_local(self):
        self.assertIn("function indexEntries()", self.html)
        self.assertIn("function search(q)", self.html)
        self.assertIn("safeSet('elgaze.notes.v1'", self.html)
        self.assertIn("const safeGet", self.html)
        self.assertIn("EL Action Search", self.html)
        self.assertNotIn("duckduckgo.com/?q=", self.html)
        self.assertIn("No local app or action matches", self.html)
        self.assertIn("No search API or telemetry", (ROOT / "docs" / "app-platform.md").read_text())

    def test_rising_launcher_and_boot_intro_are_present(self):
        self.assertIn('id="appShelf"', self.html)
        self.assertIn('id="shelfTitle">Start', self.html)
        self.assertIn('data-shelf-tab="all"', self.html)
        self.assertIn("loadNativeDesktopApps()", self.html)
        self.assertIn('id="desktopInstalledApps"', self.html)
        self.assertIn("renderDesktopInstalledApps()", self.html)
        self.assertIn("await loadNativeDesktopApps()", self.html)
        self.assertIn("nativeDesktopApps.map(app", self.html)
        self.assertIn("data-native-app", self.html)
        self.assertIn('id="settingVoiceLanguage"', self.html)
        self.assertIn('id="settingCallPhrase"', self.html)
        self.assertIn('id="openHostBiometricSettings"', self.html)
        self.assertIn("voiceLanguage||'en-NG'", self.html)
        self.assertIn('id="enrollVoiceProfile"', self.html)
        self.assertIn('id="clearVoiceProfile"', self.html)
        self.assertIn('id="masterpeonStart"', self.html)
        self.assertIn("function startMasterPeonFromShell()", self.html)
        self.assertIn('id="masterpeonLoginButton"', self.html)
        self.assertIn('id="launchJarvisVoice"', self.html)
        self.assertIn('id="openJavisDashboard"', self.html)
        self.assertIn('id="enrollVoiceProfile"', self.html)
        self.assertIn('id="checkVoiceProfile"', self.html)
        self.assertIn("async function captureVoiceWav()", self.html)
        self.assertIn('src="./speaker-audio.js"', self.html)
        self.assertIn("ECAPA-TDNN", self.html)
        self.assertIn("/api/voice/profile/verify", self.html)
        self.assertIn("not sufficient alone for account security", self.html)
        self.assertIn("function openJavisDashboard()", self.html)
        self.assertIn('id="overpassQL"', self.html)
        self.assertIn("function runOverpassQL()", self.html)
        self.assertIn("/api/research/overpass/ql", self.html)
        self.assertIn("function launchJarvis(textMode=false)", self.html)
        self.assertIn("Google Web Speech for recognition until you exit", self.html)
        self.assertIn('id="masterpeonSend"', self.html)
        self.assertIn('id="masterpeonRefreshRequests"', self.html)
        self.assertIn("/api/tool_requests/mine", self.html)
        self.assertIn("Authorization':`Bearer ${masterPeonToken}`", self.html)
        self.assertIn("function signOutMasterPeon()", self.html)
        self.assertIn("X-EL-Consent':'user-confirmed'", self.html)
        self.assertIn("launchNativeDesktopApp", self.html)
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
        self.assertNotIn('class="centerLogo"', self.html)
        self.assertIn("el-gaze-desktop-wallpaper.jpg", self.html)
        self.assertIn('class="pulseDock"', self.html)
        self.assertIn('id="minimizeWindow"', self.html)
        self.assertIn('id="maximizeWindow"', self.html)
        self.assertIn('id="runningApps"', self.html)
        self.assertIn('function closeActiveWindow()', self.html)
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
        for expected in ("Gaze Search", "EL Action Search", "Google Chrome", "EL Assistant", "Javis OS · AI Workforce", "Jarvis Desktop Voice Assistant", "EL Hologram Studio", "EL Research Suite", "EL Files · Local Vault", "Notes", "EL Notepad", "EL Word", "EL Excel", "EL PowerPoint", "Calculator", "App Center", "EL Calendar", "Terminal", "App Foundry", "Focus Workspace", "Security Lab", "Wallpaper Studio", "System Settings"):
            self.assertIn(expected, self.html)
        self.assertIn("state:'Planned'", self.html)
        self.assertIn("No scanners, password tools, exploit tools, or network actions", self.html)

    def test_javis_and_jarvis_are_findable_and_have_native_install_commands(self):
        for item in ("name:'Javis OS · AI Workforce'", "name:'Jarvis Desktop Voice Assistant'", "id:'javis'", "id:'jarvis'"):
            self.assertIn(item, self.html)
        self.assertIn("el-gaze setup install javis-os", self.html)
        self.assertIn("el-gaze setup install jarvis-voice", self.html)
        self.assertIn("name:'OpenUltron AI Assistant'", self.html)
        self.assertIn("el-gaze setup install openultron", self.html)
        self.assertIn("el-gaze openultron", self.html)
        self.assertIn("Google Web Speech", self.html)
        self.assertIn("Start/open local Javis dashboard", self.html)

    def test_unified_el_assistant_routes_voice_or_text_intents_to_capabilities(self):
        self.assertIn('id="assistantCall"', self.html)
        self.assertIn("function routeELRequest(q)", self.html)
        self.assertIn("ELGazeCapabilityRouter?.resolve(q)", self.html)
        self.assertIn("route.moduleId", self.html)
        self.assertIn("button.click()", self.html)
        self.assertIn("id:'masterpeon'", self.html)
        self.assertIn("id=\"launchOpenUltron\"", self.html)
        self.assertIn("function launchOpenUltron()", self.html)
        self.assertIn("setTimeout(()=>launchOpenUltron(),0)", self.html)
        self.assertIn("openUltronStatus()", self.html)

    def test_system_settings_controls_persist_local_accessibility_and_storage_preferences(self):
        for control in ('id="settingTextScale"', 'id="settingReduceMotion"', 'id="settingHighContrast"', 'id="settingsStorageEstimate"'):
            self.assertIn(control, self.html)
        self.assertIn("function initShellSettings()", self.html)
        self.assertIn("function applyShellPreferences()", self.html)
        self.assertIn("elgaze.settings.v1", self.html)
        self.assertIn('data-open="wallpaper"', self.html)
        self.assertIn('data-open="store"', self.html)
        self.assertIn('data-open="research"', self.html)

    def test_local_backup_restore_has_clear_scope_and_confirmation(self):
        self.assertIn('id="backupExport"', self.html)
        self.assertIn('id="backupImport"', self.html)
        self.assertIn('This JSON file is unencrypted', self.html)
        self.assertIn('cannot be undone', self.html)

    def test_basic_office_format_exports_are_available(self):
        self.assertIn('data-writer-action="export-docx"', self.html)
        self.assertIn('data-sheet-action="xlsx"', self.html)
        self.assertIn('data-presentation-action="export-pptx"', self.html)
        self.assertIn('function createDocx', (ROOT / 'apps/shell/ooxml-core.js').read_text())

    def test_research_suite_is_native_module_catalog_not_external_link_list(self):
        self.assertIn("name:'EL Research Suite'", self.html)
        self.assertIn("else if(id==='research')", self.html)
        for name in ("ADSB.lol Flight Monitor", "Broadcastify Radio", "WiGLE Signal Map", "Overpass Turbo · Open Map Query", "TinEye Image Search + Local Match", "Jimpl Metadata Inspector", "Forensically · Image Analysis", "Wayback Machine Archive Search", "URLScan.io + Blacklight Web Inspector", "EL Privacy Audit", "CanaryTokens Monitor", "GrayHatWarfare Cloud Search"): 
            self.assertIn(name, self.html)
        self.assertIn("Planned built-in feature", self.html)
        self.assertIn("data-research-module", self.html)
        research_view = self.html.split("else if(id==='research'){", 1)[1].split("else if(id==='security')", 1)[0]
        self.assertNotIn('href=', research_view)
        self.assertNotIn('target="_blank"', research_view)

    def test_asset_monitor_is_explicitly_scoped_and_hourly_local(self):
        self.assertIn("EL Asset Monitor", self.html)
        self.assertIn("No subnet discovery or all-port scan", self.html)
        self.assertIn("hourly while EL gaze is open", self.html)
        self.assertIn("/api/monitor/assets/add", (ROOT / "apps/shell/desktop-actions.js").read_text(encoding="utf-8"))

    def test_el_gaze_home_uses_launcher_popovers_and_local_widgets(self):
        for selector in (
            'class="desktopUI"', 'class="pulseTopBar"', 'id="homeCommandInput"',
            'id="btn-workspace"', 'id="btn-drop"', 'id="btn-scratchpad"',
            'id="panel-workspace"', 'id="panel-drop"', 'id="panel-scratchpad"',
            'id="toolsLauncherToggle"', 'id="workspaceToolsMenu"',
            'id="homeScratchpad"', 'id="homeFocusToggle"', 'id="homeDropInput"',
            'data-home-mode="deep"', 'data-home-mode="studio"', 'data-home-mode="lounge"',
        ):
            self.assertIn(selector, self.html)
        self.assertIn('src="../../assets/el-gaze-symbol.png"', self.html)
        self.assertIn("--cyan:#79eedb", self.html)
        self.assertIn("elgaze.home-scratchpad.v1", self.html)
        self.assertIn("ELGazeFiles.importFiles(chosen)", self.html)
        self.assertIn("function togglePanel(id)", self.html)
        self.assertIn("classList.add('is-open')", self.html)
        self.assertIn(".drawer-launcher-row{display:none", self.html)
        self.assertIn("workspaceToolsMenu", self.html)
        self.assertIn("aria-controls=\"workspaceToolsMenu\"", self.html)
        self.assertNotIn("data-home-view=", self.html)
        self.assertNotIn("PulseOS", self.html)
        live_copy = ROOT / "image/live/config/includes.chroot/opt/el-gaze/apps/shell/index.html"
        self.assertEqual(live_copy.read_text(encoding="utf-8"), self.html)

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
