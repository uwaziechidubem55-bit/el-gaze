import importlib.util
import pathlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("veracrypt_installer",ROOT/"scripts"/"veracrypt_installer.py")
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class VeraCryptInstallerTests(unittest.TestCase):
    def test_signature_verification_requires_pinned_key_and_valid_signature(self):
        with tempfile.TemporaryDirectory() as temp:
            home=pathlib.Path(temp)/"gnupg";home.mkdir()
            key=pathlib.Path(temp)/"key.asc";sig=pathlib.Path(temp)/"package.sig";deb=pathlib.Path(temp)/"package.deb"
            for file in (key,sig,deb):file.write_text("fixture")
            fpr_line="fpr:::::::::"+module.FINGERPRINT+":"
            valid_line="[GNUPG:] VALIDSIG "+module.FINGERPRINT+" 20261220 1 0 4 0 1 10 00"
            with patch.object(module.subprocess,"run",side_effect=[subprocess.CompletedProcess([],0,fpr_line,""),subprocess.CompletedProcess([],0,"","") ,subprocess.CompletedProcess([],0,valid_line,"")]):
                module.verify_signature(key,sig,deb,gpg="gpg",home=home)
            with patch.object(module.subprocess,"run",return_value=subprocess.CompletedProcess([],0,"fpr:::::::::"+"0"*40+":","")):
                with self.assertRaisesRegex(RuntimeError,"fingerprint"):
                    module.verify_signature(key,sig,deb,gpg="gpg",home=home)

    def test_download_rejects_oversized_file(self):
        class Response:
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def read(self,n):return b"x"*10 if n else b""
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(module.urllib.request,"urlopen",return_value=Response()):
                with self.assertRaisesRegex(RuntimeError,"safety limit"):
                    module._download("https://example.invalid/file",pathlib.Path(temp)/"f",5)

    def test_install_never_calls_package_manager_when_signature_check_fails(self):
        with patch.object(module.shutil,"which",return_value="/usr/bin/gpg"),patch.object(module,"_download",side_effect=lambda url,path,limit:path.write_text("x")),patch.object(module,"verify_signature",side_effect=RuntimeError("bad signature")),patch.object(module.subprocess,"call") as call:
            self.assertEqual(module.install_veracrypt(),2)
        call.assert_not_called()

    def test_install_uses_os_authorization_only_after_verification(self):
        with patch.object(module.shutil,"which",side_effect=lambda name:"/usr/bin/gpg" if name=="gpg" else "/usr/bin/pkexec"),patch.object(module,"_download",side_effect=lambda url,path,limit:path.write_text("x")),patch.object(module,"verify_signature") as verify,patch.object(module.os,"geteuid",return_value=1000),patch.object(module.subprocess,"call",return_value=0) as call:
            self.assertEqual(module.install_veracrypt(),0)
        verify.assert_called_once()
        command=call.call_args.args[0]
        self.assertEqual(command[:3],["/usr/bin/pkexec","apt-get","install"])
        self.assertTrue(command[-1].endswith(module.DEB_NAME))

if __name__=="__main__":unittest.main()
