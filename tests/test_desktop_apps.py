import importlib.util
import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("el_gaze_desktop_apps", ROOT / "scripts" / "desktop_apps.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class InstalledDesktopAppTests(unittest.TestCase):
    def test_lists_visible_installed_games_and_omits_hidden_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            apps = pathlib.Path(tmp) / "applications"
            apps.mkdir()
            (apps / "org.example.Game.desktop").write_text("[Desktop Entry]\nType=Application\nName=Example Game\nCategories=Game;\nExec=example-game\n")
            (apps / "org.example.Hidden.desktop").write_text("[Desktop Entry]\nType=Application\nName=Hidden\nHidden=true\nExec=hidden\n")
            with patch.object(module, "_desktop_app_roots", return_value=[apps]):
                result = module.list_installed_desktop_apps()
            self.assertEqual([item["name"] for item in result], ["Example Game"])
            self.assertEqual(result[0]["id"], "org.example.Game")

    def test_user_hidden_override_suppresses_system_app_with_same_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            user = pathlib.Path(tmp) / "user"
            system = pathlib.Path(tmp) / "system"
            user.mkdir(); system.mkdir()
            (user / "org.example.App.desktop").write_text("[Desktop Entry]\nType=Application\nName=Hidden override\nHidden=true\n")
            (system / "org.example.App.desktop").write_text("[Desktop Entry]\nType=Application\nName=Visible system app\nExec=app\n")
            with patch.object(module, "_desktop_app_roots", return_value=[user, system]):
                self.assertEqual(module.list_installed_desktop_apps(), [])

    def test_lists_all_discoverable_entries_without_a_500_app_truncation(self):
        with tempfile.TemporaryDirectory() as tmp:
            apps = pathlib.Path(tmp) / "applications"
            apps.mkdir()
            for index in range(505):
                (apps / f"org.example.App{index}.desktop").write_text(f"[Desktop Entry]\nType=Application\nName=App {index}\nExec=app{index}\n")
            with patch.object(module, "_desktop_app_roots", return_value=[apps]):
                result = module.list_installed_desktop_apps()
            self.assertEqual(len(result), 505)

    def test_launch_requires_enumerated_id_and_never_uses_a_shell(self):
        item = {"id": "org.example.Game", "name": "Game", "icon": "game", "categories": "Game;"}
        with patch.object(module, "list_installed_desktop_apps", return_value=[item]), patch.object(module.shutil, "which", return_value="/usr/bin/gtk-launch"), patch.object(module.subprocess, "Popen") as popen:
            module.launch_desktop_app("org.example.Game")
            popen.assert_called_once()
            self.assertEqual(popen.call_args.args[0], ["/usr/bin/gtk-launch", "org.example.Game"])
            self.assertNotIn("shell", popen.call_args.kwargs)
        with patch.object(module, "list_installed_desktop_apps", return_value=[]):
            with self.assertRaisesRegex(ValueError, "no longer installed"):
                module.launch_desktop_app("org.example.Game")

    def test_rejects_option_like_or_invalid_desktop_ids(self):
        for app_id in ("--help", "bad id", "../../game"):
            with self.subTest(app_id=app_id), self.assertRaises(ValueError):
                module.launch_desktop_app(app_id)
