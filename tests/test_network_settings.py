import importlib.util
import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("network_settings",ROOT/"scripts"/"network_settings.py")
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class NetworkSettingsTests(unittest.TestCase):
    def test_configure_proxy_persists_mode_600_and_sets_process_environment(self):
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ,{},clear=False):
            result=module.configure_proxy("http://proxy.example:8080","https://secure.example:8443","socks5h://localhost:1080","localhost,.internal.example",home=home)
            path=pathlib.Path(home)/module.PROXY_FILE
            self.assertTrue(result["restartRequired"])
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            text=path.read_text()
            self.assertIn('HTTP_PROXY="http://proxy.example:8080"',text)
            self.assertNotIn("password",text.lower())
            self.assertEqual(os.environ["http_proxy"],"http://proxy.example:8080")
            self.assertEqual(os.environ["NO_PROXY"],"localhost,.internal.example")
            module.clear_proxy(home=home)
            self.assertFalse(path.exists())
            self.assertNotIn("HTTP_PROXY",os.environ)

    def test_rejects_bad_scheme_credentials_and_injection(self):
        bad=["file:///tmp/x","http://user:pass@proxy.example:8080","http://proxy.example:8080/path","http://proxy.example:99999","http://proxy.example:8080\nNO_PROXY=*","http://proxy.example"]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValueError):
                module.configure_proxy(value,home="/tmp/el-gaze-test-unused")
        with self.assertRaises(ValueError):
            module.configure_proxy("http://proxy.example:8080",no_proxy="localhost;touch /tmp/nope",home="/tmp/el-gaze-test-unused")

    def test_status_reports_presence_without_disclosing_proxy_values(self):
        with tempfile.TemporaryDirectory() as home:
            self.assertFalse(module.proxy_status(home)["configured"])
            path=pathlib.Path(home)/module.PROXY_FILE;path.parent.mkdir(parents=True);path.write_text('HTTP_PROXY="http://secret.example:8888"')
            result=module.proxy_status(home)
            self.assertTrue(result["configured"])
            self.assertNotIn("secret",str(result))

if __name__=="__main__": unittest.main()
