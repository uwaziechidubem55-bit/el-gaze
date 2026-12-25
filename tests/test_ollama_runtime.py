import hashlib
import importlib.util
import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("ollama_runtime",ROOT/"scripts"/"ollama_runtime.py")
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class OllamaRuntimeTests(unittest.TestCase):
    def test_official_installer_digest_is_checked_before_returning_script(self):
        script=b"#!/bin/sh\necho official\n"
        digest=hashlib.sha256(script).hexdigest()
        metadata={"tag_name":"v1.2.3","draft":False,"prerelease":False,"assets":[{"name":"install.sh","digest":"sha256:"+digest}]}
        with patch.object(module,"_read",side_effect=[json.dumps(metadata).encode(),script]):
            tag,body,actual=module.verified_installer_script()
        self.assertEqual(tag,"v1.2.3")
        self.assertEqual(body,script)
        self.assertEqual(actual,digest)

    def test_mismatch_and_prerelease_fail_closed(self):
        script=b"#!/bin/sh\n"
        metadata={"tag_name":"v1.2.3","assets":[{"name":"install.sh","digest":"sha256:"+"0"*64}]}
        with patch.object(module,"_read",side_effect=[json.dumps(metadata).encode(),script]),self.assertRaisesRegex(RuntimeError,"digest"):
            module.verified_installer_script()
        metadata.update(tag_name="v1.2.4-rc1",prerelease=True)
        with patch.object(module,"_read",return_value=json.dumps(metadata).encode()),self.assertRaisesRegex(RuntimeError,"stable"):
            module.verified_installer_script()

    def test_runtime_installer_requires_confirmation_and_invokes_verified_script(self):
        with patch.object(module.sys,"platform","linux"),patch.object(module.shutil,"which",side_effect=lambda item:"/usr/bin/sudo" if item=="sudo" else None),patch.object(module.os,"geteuid",return_value=1000),patch.object(module,"verified_installer_script",return_value=("v1.2.3",b"#!/bin/sh\n", "a"*64)),patch("builtins.input",return_value="y"),patch.object(module.subprocess,"call",return_value=0) as call:
            result=module.install_ollama_runtime()
        self.assertEqual(result,0)
        args=call.call_args.args[0]
        self.assertEqual(args[:2],["/usr/bin/sudo","bash"])
        self.assertTrue(pathlib.Path(args[2]).name=="install.sh")

    def test_runtime_install_can_be_cancelled_without_running_installer(self):
        with patch.object(module.sys,"platform","linux"),patch.object(module.shutil,"which",side_effect=lambda item:"/usr/bin/sudo" if item=="sudo" else None),patch.object(module.os,"geteuid",return_value=1000),patch.object(module,"verified_installer_script",return_value=("v1.2.3",b"#!/bin/sh\n", "a"*64)),patch("builtins.input",return_value="n"),patch.object(module.subprocess,"call") as call:
            result=module.install_ollama_runtime()
        self.assertEqual(result,1)
        call.assert_not_called()

if __name__=="__main__":unittest.main()
