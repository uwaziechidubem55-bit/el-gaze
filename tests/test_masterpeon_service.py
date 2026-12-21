import importlib.util
import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("el_gaze_masterpeon_service", ROOT / "scripts" / "masterpeon_service.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class MasterPeonServiceTests(unittest.TestCase):
    def test_prepare_generates_private_local_only_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(module, "data_home", return_value=pathlib.Path(tmp) / "el-gaze" / "masterpeon"):
                env_path = module.prepare()
                values = module._read_env(env_path)
                self.assertEqual(set(values), {"MP_POSTGRES_PASSWORD", "MP_SECRET_KEY", "MP_ADMIN_USERNAME", "MP_ADMIN_PASSWORD"})
                self.assertEqual(env_path.stat().st_mode & 0o777, 0o600)
                self.assertEqual(env_path.parent.stat().st_mode & 0o777, 0o700)
                first = values.copy()
                module.prepare()
                self.assertEqual(module._read_env(env_path), first)
                self.assertTrue(all("PAYMENT" not in key and "API_KEY" not in key for key in values))

    def test_credentials_reveal_only_generated_local_login(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(module, "data_home", return_value=pathlib.Path(tmp) / "el-gaze" / "masterpeon"):
                module.prepare()
                login = module.credentials()
                self.assertEqual(login["username"], "el-admin")
                self.assertGreaterEqual(len(login["password"]), 32)

    def test_admin_approval_requires_authorized_matching_scope_and_audits_it(self):
        admin = (module.SERVICE_DIR / "backend/routers/admin_api.py").read_text(encoding="utf-8")
        models = (module.SERVICE_DIR / "backend/models.py").read_text(encoding="utf-8")
        ui = (module.SERVICE_DIR / "static/js/admin.js").read_text(encoding="utf-8")
        auth = (module.SERVICE_DIR / "static/js/auth.js").read_text(encoding="utf-8")
        self.assertIn("authorized is not True", admin)
        self.assertIn("confirmed_scope.casefold() not in", admin)
        self.assertIn("ToolApprovalAudit", admin)
        self.assertIn('@router.post("/run-tool")', admin)
        self.assertIn('"/audit"', admin)
        self.assertIn("async def run_tool", admin)
        self.assertIn("Tool arguments must be bounded strings", admin)
        self.assertIn("class ToolApprovalAudit", models)
        self.assertIn("explicit written authorization", ui)
        self.assertIn("/api/admin/run-tool", ui)
        self.assertIn("/api/admin/audit", ui)
        html = (module.SERVICE_DIR / "templates/stealth_admin.html").read_text(encoding="utf-8")
        self.assertIn('data-tab="t-audit"', html)
        self.assertIn("JSON.stringify({ authorized:true, scope })", ui)
        self.assertIn("sessionStorage.setItem", auth)
        self.assertNotIn("localStorage.setItem(this.TOKEN_KEY", auth)

    def test_admin_page_is_routed_and_signup_is_absent(self):
        main = (module.SERVICE_DIR / "backend/main.py").read_text(encoding="utf-8")
        admin_page = (module.SERVICE_DIR / "templates/stealth_admin.html").read_text(encoding="utf-8")
        self.assertIn('@app.get("/admin", include_in_schema=False)', main)
        self.assertIn('"args": r.args', main)
        self.assertIn("stealth_admin.html", main)
        self.assertNotIn("register", admin_page.lower())

    def test_compose_profile_is_loopback_only_and_excludes_caddy(self):
        compose = module.COMPOSE_FILE.read_text(encoding="utf-8")
        self.assertIn('"127.0.0.1:7810:8000"', compose)
        self.assertNotIn("80:80", compose)
        self.assertNotIn("443:443", compose)
        self.assertNotIn("caddy:", compose)
        self.assertNotIn("/sdcard/", compose)
        self.assertIn('LLM_API_KEY: ""', compose)
        self.assertIn('MINIMAX_API_KEY: ""', compose)
        self.assertIn('BRAVE_API_KEY: ""', compose)
        dockerignore = (module.SERVICE_DIR / ".dockerignore").read_text(encoding="utf-8")
        self.assertIn(".git", dockerignore)
        self.assertIn(".env", dockerignore)
        self.assertIn("__pycache__/", dockerignore)

    def test_upstream_edits_keep_login_all_tools_and_no_artificial_caps(self):
        main = (ROOT / "vendor/masterpeon/backend/main.py").read_text(encoding="utf-8")
        terminal = (ROOT / "vendor/masterpeon/backend/routers/terminal.py").read_text(encoding="utf-8")
        settings = (ROOT / "vendor/masterpeon/config/settings.py").read_text(encoding="utf-8")
        self.assertIn('@app.post("/api/auth/login")', main)
        self.assertIn("settings.el_gaze_origin", main)
        self.assertIn("el_gaze_origin:", settings)
        self.assertIn('"chats": 0', settings)
        self.assertIn('"tool_calls": 0', settings)
        self.assertIn('"ALL"', settings)
        self.assertIn("Depends(get_current_user)", terminal)
        self.assertNotIn("@router.post(\"/register\")", main)

    def test_status_parses_compose_running_state(self):
        completed = __import__('subprocess').CompletedProcess([], 0, '[{"State":"running"}]', '')
        with patch.object(module, "env_file_path", return_value=pathlib.Path("/tmp/mp.env")), patch.object(pathlib.Path, "is_file", return_value=True), patch.object(module, "_compose_args", return_value=(['docker','compose'], {})), patch.object(module.subprocess, "run", return_value=completed):
            self.assertTrue(module.service_status()["running"])

    def test_start_requires_explicit_confirmation(self):
        with patch("builtins.input", return_value="no"), patch.object(module, "_compose_args") as compose:
            self.assertEqual(module.service_action("up"), 1)
            compose.assert_not_called()

    def test_compose_env_is_loaded_only_from_generated_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(module, "data_home", return_value=pathlib.Path(tmp) / "el-gaze" / "masterpeon"), patch.object(module.shutil, "which", return_value="/usr/bin/docker"):
                module.prepare()
                args, env = module._compose_args()
                self.assertEqual(args[0:2], ["/usr/bin/docker", "compose"])
                self.assertEqual(env["MASTERPEON_ENV_FILE"], str(module.env_file_path()))
                self.assertTrue(env["MP_SECRET_KEY"])
