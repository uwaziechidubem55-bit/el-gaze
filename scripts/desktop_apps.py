"""Google Chrome and user-scoped Flathub app-center helpers.

All install operations are explicit CLI/API actions. Flatpak apps are installed per-user.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

GOOGLE_FINGERPRINT = "EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796"
FLATPAK_ID_RE = re.compile(r"^[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+){1,8}$")
WEB_APPS = {
    "whatsapp": ("WhatsApp", "https://web.whatsapp.com/"),
    "facebook": ("Facebook", "https://www.facebook.com/"),
}


def _privileged_prefix() -> list[str] | None:
    if os.geteuid() == 0:
        return []
    sudo = shutil.which("sudo")
    if sudo:
        return [sudo]
    print("This system install needs root privileges. Run from EL Terminal with sudo available.")
    return None


def _run(argv: list[str], *, timeout: int = 900, capture: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(argv, check=False, text=True, capture_output=capture, timeout=timeout)


def install_google_chrome() -> int:
    """Configure Google's signed, amd64-only APT repository after verifying the primary key fingerprint."""
    if os.uname().machine not in ("x86_64", "amd64"):
        print("Google Chrome's official Debian package is currently supported here on amd64/x86_64 only.")
        return 2
    prefix = _privileged_prefix()
    if prefix is None:
        return 2
    if not shutil.which("gpg"):
        code = _run(prefix + ["apt-get", "update"])
        if code.returncode:
            return code.returncode
        code = _run(prefix + ["apt-get", "install", "-y", "gnupg", "ca-certificates"])
        if code.returncode:
            return code.returncode
    try:
        request = urllib.request.Request("https://dl.google.com/linux/linux_signing_key.pub", headers={"User-Agent":"EL-gaze-package-setup/1.0"})
        with urllib.request.urlopen(request, timeout=20) as response:
            if urllib.parse.urlsplit(response.geturl()).hostname != "dl.google.com":
                print("Google signing key redirected to an unexpected host; refusing.")
                return 2
            key = response.read(1024 * 1024 + 1)
        if not key or len(key) > 1024 * 1024:
            print("Google signing key download was empty or too large; refusing.")
            return 2
    except (OSError, urllib.error.URLError, TimeoutError) as error:
        print(f"Could not download Google's signing key: {error}")
        return 2
    with tempfile.TemporaryDirectory(prefix="el-gaze-chrome-") as tmp:
        tmpdir = Path(tmp)
        key_path = tmpdir / "google.asc"
        ring_path = tmpdir / "google-chrome.gpg"
        source_path = tmpdir / "google-chrome.list"
        key_path.write_bytes(key)
        inspect = _run(["gpg", "--batch", "--with-colons", "--show-keys", str(key_path)], capture=True)
        fingerprints = [line.split(":")[9].upper() for line in inspect.stdout.splitlines() if line.startswith("fpr:") and len(line.split(":")) > 9]
        if inspect.returncode or GOOGLE_FINGERPRINT not in fingerprints:
            print("Google signing key fingerprint did not match the published primary key; refusing to add the repository.")
            return 2
        dearmor = _run(["gpg", "--batch", "--yes", "--dearmor", "--output", str(ring_path), str(key_path)], capture=True)
        if dearmor.returncode or not ring_path.is_file():
            print("Could not convert Google's verified signing key.")
            return 2
        source_path.write_text("deb [arch=amd64 signed-by=/usr/share/keyrings/google-chrome.gpg] https://dl.google.com/linux/chrome/deb/ stable main\n", encoding="utf-8")
        for argv in (
            prefix + ["install", "-D", "-m", "0644", str(ring_path), "/usr/share/keyrings/google-chrome.gpg"],
            prefix + ["install", "-D", "-m", "0644", str(source_path), "/etc/apt/sources.list.d/google-chrome.list"],
            prefix + ["apt-get", "update"],
            prefix + ["apt-get", "install", "-y", "--", "google-chrome-stable"],
        ):
            result = _run(argv)
            if result.returncode:
                return result.returncode
    print("Google Chrome Stable installed from Google's signed APT repository.")
    return 0


def ensure_flathub_user_remote() -> int:
    flatpak = shutil.which("flatpak")
    if not flatpak:
        print("Flatpak is not installed. Run: el-gaze setup install desktop-apps")
        return 2
    result = _run([flatpak, "remotes", "--user"], capture=True)
    if result.returncode:
        return result.returncode
    if any(line.split()[0:1] == ["flathub"] for line in result.stdout.splitlines()[1:] if line.split()):
        return 0
    print("Adding Flathub as a per-user Flatpak source. No system-wide remote is changed.")
    return _run([flatpak, "remote-add", "--user", "--if-not-exists", "flathub", "https://dl.flathub.org/repo/flathub.flatpakrepo"], timeout=180).returncode


def search_flathub(query: str) -> list[dict]:
    if not isinstance(query, str) or not 2 <= len(query.strip()) <= 80 or any(ord(c) < 32 for c in query):
        raise ValueError("Enter an app search between 2 and 80 characters.")
    code = ensure_flathub_user_remote()
    if code:
        raise RuntimeError("Could not prepare the per-user Flathub remote. Install Flatpak and check network access.")
    flatpak = shutil.which("flatpak")
    result = _run([flatpak, "search", "--user", "--columns=application", query.strip()], timeout=120, capture=True)
    if result.returncode:
        raise RuntimeError("Flatpak search failed. Check that Flathub is reachable.")
    ids = []
    for line in result.stdout.splitlines():
        candidate = line.strip()
        if FLATPAK_ID_RE.fullmatch(candidate) and candidate not in ids:
            ids.append(candidate)
        if len(ids) >= 20:
            break
    return [{"id": app_id, "name": app_id.rsplit(".", 1)[-1].replace("-", " ").title(), "source": "Flathub"} for app_id in ids]


def install_flatpak_app(app_id: str, confirmed: bool = False) -> int:
    if not isinstance(app_id, str) or not FLATPAK_ID_RE.fullmatch(app_id):
        print("Invalid Flatpak application ID.")
        return 2
    code = ensure_flathub_user_remote()
    if code:
        return code
    flatpak = shutil.which("flatpak")
    verify = _run([flatpak, "remote-info", "--user", "flathub", app_id], timeout=120, capture=True)
    if verify.returncode:
        print("This ID was not found in the configured Flathub remote; no app was installed.")
        return verify.returncode
    if not confirmed:
        print(f"Install {app_id} from the per-user Flathub remote? It will not be installed system-wide.")
        try:
            if input("Type INSTALL to continue: ").strip() != "INSTALL":
                print("Cancelled; no app installed.")
                return 1
        except (EOFError, KeyboardInterrupt):
            print("Cancelled; no app installed.")
            return 1
    return _run([flatpak, "install", "--user", "--noninteractive", "--assumeyes", "flathub", app_id], timeout=900).returncode


def _desktop_app_roots() -> list[Path]:
    data_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return [data_home / "applications", data_home / "flatpak/exports/share/applications", Path("/usr/local/share/applications"), Path("/usr/share/applications"), Path("/var/lib/flatpak/exports/share/applications")]


def list_installed_desktop_apps() -> list[dict]:
    """List visible user/system .desktop launchers without executing their contents."""
    roots = _desktop_app_roots()
    found: dict[str, dict] = {}
    seen_ids: set[str] = set()
    for root in roots:
        if not root.is_dir():
            continue
        try:
            files = list(root.rglob("*.desktop"))
        except OSError:
            continue
        for file in files:
            try:
                rel = file.relative_to(root).as_posix()
                app_id = rel.replace("/", "-")[:-8]
                if not re.fullmatch(r"[A-Za-z0-9_.-]{1,180}", app_id) or app_id in seen_ids:
                    continue
                seen_ids.add(app_id)
                text = file.read_text(encoding="utf-8", errors="replace")
                section = re.search(r"(?ms)^\[Desktop Entry\]\s*\n(.*?)(?=^\[|\Z)", text)
                if not section:
                    continue
                entries = {}
                for line in section.group(1).splitlines():
                    if "=" in line and not line.lstrip().startswith("#"):
                        key, value = line.split("=", 1); entries.setdefault(key, value.strip())
                if entries.get("Type") != "Application" or entries.get("Hidden", "false").lower() == "true" or entries.get("NoDisplay", "false").lower() == "true":
                    continue
                name = entries.get("Name", "").strip()
                if not name or any(ord(c) < 32 for c in name):
                    continue
                found[app_id] = {"id": app_id, "name": name[:120], "icon": entries.get("Icon", "application-x-executable")[:160], "categories": entries.get("Categories", "")[:200]}
            except (OSError, ValueError):
                continue
    return sorted(found.values(), key=lambda item: item["name"].casefold())


def launch_desktop_app(app_id: str) -> None:
    """Launch only a freshly enumerated desktop entry via gtk-launch; never invoke a shell."""
    if not isinstance(app_id, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,180}", app_id):
        raise ValueError("Invalid application identifier.")
    if not any(item["id"] == app_id for item in list_installed_desktop_apps()):
        raise ValueError("That application is no longer installed or is not launchable from this user session.")
    launcher = shutil.which("gtk-launch")
    if not launcher:
        raise RuntimeError("gtk-launch is unavailable in this desktop session.")
    try:
        subprocess.Popen([launcher, app_id], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=(os.name != "nt"))
    except OSError as error:
        raise RuntimeError(f"Could not launch the selected app: {error}") from error


def launch_chrome(url: str = "https://www.google.com/") -> int:
    chrome = shutil.which("google-chrome-stable") or shutil.which("google-chrome")
    if not chrome:
        print("Google Chrome is not installed. Run: el-gaze setup install google-chrome")
        return 2
    try:
        parsed = urllib.parse.urlsplit(url)
    except ValueError:
        print("Enter a valid HTTP or HTTPS address.")
        return 2
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        print("Only HTTP/HTTPS addresses without embedded credentials can be opened.")
        return 2
    try:
        subprocess.Popen([chrome, "--new-window", url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError as error:
        print(f"Could not launch Google Chrome: {error}")
        return 2
    return 0


def create_web_shortcut(app: str) -> int:
    if app not in WEB_APPS:
        print("Supported web apps: whatsapp, facebook")
        return 2
    name, url = WEB_APPS[app]
    chrome = shutil.which("google-chrome-stable") or shutil.which("google-chrome")
    if not chrome:
        print("Google Chrome is not installed. Run: el-gaze setup install google-chrome")
        return 2
    desktop_dir = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "applications"
    desktop_dir.mkdir(parents=True, exist_ok=True)
    target = desktop_dir / f"el-gaze-{app}.desktop"
    target.write_text("[Desktop Entry]\n" + f"Name={name} (Google Chrome)\nComment=Open {name} as a Chrome web app; sign-in is handled by {name}.\n" + f"Exec={chrome} --app={url}\nIcon=web-browser\nTerminal=false\nType=Application\nCategories=Network;\n", encoding="utf-8")
    target.chmod(0o644)
    print(f"Created {name} launcher at {target}. You may sign in to {name} when it opens.")
    return 0
