import io
import json
import pathlib
import runpy
import unittest
from unittest.mock import patch

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "el-gaze"


class LocalAssistantCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = runpy.run_path(str(SCRIPT), run_name="el_gaze_setup_test")

    def test_prompt_endpoint_is_loopback_only(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"response":"local reply"}'
        opener = unittest.mock.Mock()
        opener.open.return_value = Response()
        with patch("urllib.request.build_opener", return_value=opener) as build_opener:
            result = self.module["ollama_request"]("/api/generate", {"prompt": "hello"})
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/generate")
        self.assertEqual(type(build_opener.call_args.args[1]).__name__, "NoRedirect")
        self.assertEqual(json.loads(request.data), {"prompt": "hello"})
        self.assertEqual(result["response"], "local reply")

    def test_only_known_loopback_routes_are_accepted(self):
        with self.assertRaises(ValueError):
            self.module["ollama_request"]("https://example.com/collect", {"prompt": "secret"})

    def test_ask_refuses_when_runtime_missing(self):
        output = io.StringIO()
        with patch("shutil.which", return_value=None), patch("sys.stderr", output):
            code = self.module["assistant_ask"]("hello", "qwen3.5:2b")
        self.assertEqual(code, 2)
        self.assertIn("Nothing was sent", output.getvalue())

    def test_interactive_chat_keeps_local_context_and_exits(self):
        output = io.StringIO()
        local_request = unittest.mock.Mock(side_effect=[{"models": []}, {"message": {"content": "local reply"}}])
        with patch("shutil.which", return_value="/usr/bin/ollama"), patch("builtins.input", side_effect=["hello", "/exit"]), patch("sys.stdout", output), patch.dict(self.module["assistant_chat"].__globals__, {"ollama_request": local_request}):
            code = self.module["assistant_chat"]("local-model")
        self.assertEqual(code, 0)
        self.assertIn("local reply", output.getvalue())
        mock = local_request
        self.assertEqual(mock.call_args_list[1].args[0], "/api/chat")
        self.assertEqual(mock.call_args_list[1].args[1]["messages"][0]["content"], "hello")

    def test_model_install_is_allowlisted_explicit_and_local(self):
        output=io.StringIO()
        with patch("shutil.which",return_value="/usr/bin/ollama"),patch.dict(self.module["assistant_install_model"].__globals__,{"ollama_request":unittest.mock.Mock(return_value={"models":[]})}),patch("builtins.input",return_value="y"),patch("subprocess.call",return_value=0) as call,patch("sys.stdout",output):
            code=self.module["assistant_install_model"]("dolphin3:8b")
        self.assertEqual(code,0)
        call.assert_called_once_with(["/usr/bin/ollama","pull","dolphin3:8b"])
        self.assertIn("No EL gaze or model-provider API key is used",output.getvalue())

    def test_model_install_rejects_unreviewed_model(self):
        output=io.StringIO()
        with patch("sys.stderr",output):
            code=self.module["assistant_install_model"]("attacker/model:latest",yes=True)
        self.assertEqual(code,2)
        self.assertIn("reviewed local-model list",output.getvalue())

    def test_model_remove_is_allowlisted_and_confirmed(self):
        with patch("shutil.which",return_value="/usr/bin/ollama"),patch("builtins.input",return_value="y"),patch("subprocess.call",return_value=0) as call:
            code=self.module["assistant_remove_model"]("dolphin3:8b")
        self.assertEqual(code,0)
        call.assert_called_once_with(["/usr/bin/ollama","rm","dolphin3:8b"])

    def test_empty_prompt_refused(self):
        output = io.StringIO()
        with patch("sys.stderr", output):
            code = self.module["assistant_ask"]("  ", "qwen3.5:2b")
        self.assertEqual(code, 2)
        self.assertIn("non-empty", output.getvalue())


if __name__ == "__main__":
    unittest.main()
