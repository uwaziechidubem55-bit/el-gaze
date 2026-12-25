"""Opt-in, signature-verified VeraCrypt installer for Debian 13 amd64."""
from __future__ import annotations
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

VERSION = "1.26.31"
FINGERPRINT = "5069A233D55A0EEB174A5FC3821ACD02680D16DE"
BASE = f"https://github.com/veracrypt/VeraCrypt/releases/download/VeraCrypt_{VERSION}/"
DEB_NAME = f"veracrypt-{VERSION}-Debian-13-amd64.deb"
SIG_NAME = DEB_NAME + ".sig"
KEY_URL = "https://amcrypto.jp/VeraCrypt/VeraCrypt_PGP_public_key.asc"
MAX_DEB_BYTES = 100 * 1024 * 1024


def _download(url: str, path: Path, limit: int) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "EL-gaze-VeraCrypt-setup/1", "Accept": "application/octet-stream"})
    with urllib.request.urlopen(request, timeout=45) as response, path.open("wb") as out:
        total = 0
        while True:
            chunk = response.read(min(1024 * 1024, limit + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > limit:
                raise RuntimeError("Downloaded VeraCrypt file exceeds the safety limit.")
            out.write(chunk)
    if path.stat().st_size == 0:
        raise RuntimeError("Downloaded VeraCrypt file is empty.")


def verify_signature(key_file: Path, signature_file: Path, deb_file: Path, *, gpg: str = "gpg", home: Path) -> None:
    """Check the downloaded key against the pinned official fingerprint, then verify the package signature."""
    shown = subprocess.run([gpg, "--batch", "--no-options", "--with-colons", "--show-keys", str(key_file)], capture_output=True, text=True, timeout=20)
    fingerprints = [line.split(":")[9].upper() for line in shown.stdout.splitlines() if line.startswith("fpr:") and len(line.split(":")) > 9]
    if shown.returncode or FINGERPRINT not in fingerprints:
        raise RuntimeError("VeraCrypt signing key fingerprint did not match the pinned official key; refusing installation.")
    imported = subprocess.run([gpg, "--batch", "--no-options", "--homedir", str(home), "--import", str(key_file)], capture_output=True, text=True, timeout=20)
    if imported.returncode:
        raise RuntimeError("Could not import the verified VeraCrypt signing key.")
    checked = subprocess.run([gpg, "--batch", "--no-options", "--homedir", str(home), "--status-fd=1", "--verify", str(signature_file), str(deb_file)], capture_output=True, text=True, timeout=30)
    valid = []
    for line in checked.stdout.splitlines():
        if line.startswith("[GNUPG:] VALIDSIG "):
            fields=line.split()
            if len(fields) > 2:
                valid.extend((fields[2].upper(),fields[-1].upper()))
    if checked.returncode or FINGERPRINT not in valid:
        raise RuntimeError("VeraCrypt package signature did not verify with the pinned key; refusing installation.")


def install_veracrypt() -> int:
    """Download the official Debian 13 GUI package, verify its PGP signature, then ask OS auth to install."""
    gpg = shutil.which("gpg")
    if not gpg:
        print("GnuPG is required to verify the VeraCrypt package signature. Install `gnupg` and retry.", file=sys.stderr)
        return 2
    try:
        with tempfile.TemporaryDirectory(prefix="el-gaze-veracrypt-") as temp:
            work = Path(temp)
            os.chmod(work, 0o700)
            deb, sig, key = work / DEB_NAME, work / SIG_NAME, work / "veracrypt-key.asc"
            _download(BASE + DEB_NAME, deb, MAX_DEB_BYTES)
            _download(BASE + SIG_NAME, sig, 64 * 1024)
            _download(KEY_URL, key, 1024 * 1024)
            home = work / "gnupg"
            home.mkdir(mode=0o700)
            verify_signature(key, sig, deb, gpg=gpg, home=home)
            if os.geteuid() == 0:
                command = ["apt-get", "install", "-y", str(deb)]
            else:
                auth = shutil.which("pkexec") or shutil.which("sudo")
                if not auth:
                    print("A verified package is ready, but administrator authentication is unavailable. Install pkexec or sudo and retry.", file=sys.stderr)
                    return 2
                command = [auth, "apt-get", "install", "-y", str(deb)]
            print(f"Signature verified against VeraCrypt signing-key fingerprint {FINGERPRINT}.")
            print("The OS may ask for administrator authentication to install VeraCrypt.")
            return subprocess.call(command)
    except (OSError, urllib.error.URLError, TimeoutError, subprocess.SubprocessError, RuntimeError) as error:
        print(f"VeraCrypt was not installed: {error}", file=sys.stderr)
        return 2
