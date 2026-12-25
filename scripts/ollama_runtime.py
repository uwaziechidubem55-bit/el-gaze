"""Opt-in verified bootstrap for the official Ollama Linux runtime."""
from __future__ import annotations
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

RELEASE_API="https://api.github.com/repos/ollama/ollama/releases/latest"
RELEASE_BASE="https://github.com/ollama/ollama/releases/download"
MAX_SCRIPT=1024*1024


def _read(url,limit,headers=None):
    request=urllib.request.Request(url,headers={"User-Agent":"EL-gaze-Ollama-setup/1",**(headers or {})})
    with urllib.request.urlopen(request,timeout=30) as response:
        data=response.read(limit+1)
    if len(data)>limit:
        raise RuntimeError("Ollama installer download exceeded the size limit.")
    return data


def verified_installer_script():
    """Fetch the latest stable official installer and verify its release asset digest."""
    try:
        metadata=json.loads(_read(RELEASE_API,2*1024*1024,{"Accept":"application/vnd.github+json"}).decode("utf-8"))
    except (UnicodeDecodeError,json.JSONDecodeError) as exc:
        raise RuntimeError("GitHub returned invalid Ollama release metadata.") from exc
    tag=metadata.get("tag_name","")
    if metadata.get("draft") or metadata.get("prerelease") or not re.fullmatch(r"v\d+\.\d+\.\d+",tag):
        raise RuntimeError("Could not identify a stable Ollama release.")
    asset=next((item for item in metadata.get("assets",[]) if item.get("name")=="install.sh"),None)
    digest=asset.get("digest","") if isinstance(asset,dict) else ""
    if not isinstance(digest,str) or not re.fullmatch(r"sha256:[0-9a-fA-F]{64}",digest):
        raise RuntimeError("Ollama release does not publish a SHA-256 digest for install.sh; refusing to run it.")
    script=_read(f"{RELEASE_BASE}/{tag}/install.sh",MAX_SCRIPT)
    actual=hashlib.sha256(script).hexdigest()
    if actual.lower()!=digest.split(":",1)[1].lower():
        raise RuntimeError("Downloaded Ollama installer does not match GitHub's release digest.")
    if not script.startswith(b"#!/"):
        raise RuntimeError("Downloaded Ollama installer is not a shell script.")
    return tag,script,actual


def install_ollama_runtime(yes=False):
    """Install the verified official Ollama script only after explicit user confirmation."""
    if sys.platform != "linux":
        print("The EL gaze Ollama runtime installer supports Linux only.",file=sys.stderr)
        return 2
    if shutil.which("ollama"):
        print("Ollama is already installed. Check `ollama --version` and `el-gaze assistant status`.")
        return 0
    auth=shutil.which("sudo") or shutil.which("pkexec")
    if os.geteuid()!=0 and not auth:
        print("Administrator authorization is required to install the official Ollama runtime.",file=sys.stderr)
        return 2
    try:
        tag,script,digest=verified_installer_script()
        with tempfile.TemporaryDirectory(prefix="el-gaze-ollama-") as temp:
            path=Path(temp)/"install.sh"
            path.write_bytes(script);path.chmod(0o700)
            print(f"Ollama {tag} official installer · SHA-256 {digest}")
            print("This system-level install may add binaries, libraries, and a systemd service. The Ollama default service is local; EL gaze will use only local models unless you separately choose otherwise. No model is downloaded by this step.")
            if not yes and input("Install the verified Ollama runtime from its official GitHub release? [y/N] ").strip().lower()!="y":
                print("Cancelled; runtime not installed.")
                return 1
            command=["bash",str(path)]
            if os.geteuid()!=0:
                command=[auth,*command]
            return subprocess.call(command)
    except (OSError,urllib.error.URLError,TimeoutError,subprocess.SubprocessError,RuntimeError) as error:
        print(f"Ollama runtime was not installed: {error}",file=sys.stderr)
        return 2
