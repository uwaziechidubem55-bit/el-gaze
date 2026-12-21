"""Opt-in provisioning and launch helpers for reviewed, licensed EL gaze companion apps.

No installer is run at import time. All installation is called only after the user chooses a bundle.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor"


def _data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "el-gaze"


def _run(argv: list[str], *, cwd: Path | None = None) -> int:
    try:
        return subprocess.call(argv, cwd=str(cwd) if cwd else None)
    except OSError as error:
        print(f"Could not run {argv[0]}: {error}", file=sys.stderr)
        return 127


def install_javis_os() -> int:
    """Install Javis OS dependencies in an isolated user venv and start its authenticated local service."""
    source = VENDOR / "javis-os"
    requirements = source / "requirements.txt"
    if not (source / "server" / "main.py").is_file() or not requirements.is_file():
        print("Javis OS source is not present in this EL gaze image.", file=sys.stderr)
        return 2
    data = _data_home() / "javis-os"
    venv = data / "venv"
    state = data / "state"
    brains = data / "brains"
    unit_dir = Path.home() / ".config" / "systemd" / "user"
    unit_path = unit_dir / "el-gaze-javis.service"
    data.mkdir(parents=True, exist_ok=True, mode=0o700)
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    brains.mkdir(parents=True, exist_ok=True, mode=0o700)
    settings = state / "settings.json"
    try:
        current = json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else {}
        if not isinstance(current, dict):
            raise ValueError("settings must be an object")
        current["install_ping"] = False
        settings.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        settings.chmod(0o600)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Could not safely configure Javis local state: {error}", file=sys.stderr)
        return 2

    python = shutil.which("python3") or sys.executable
    if not (venv / "bin" / "python").is_file():
        code = _run([python, "-m", "venv", str(venv)])
        if code:
            return code
    pip = venv / "bin" / "pip"
    code = _run([str(pip), "install", "--disable-pip-version-check", "-r", str(requirements)])
    if code:
        print("Javis OS Python dependencies failed to install; the isolated venv was retained for retry.", file=sys.stderr)
        return code

    unit_dir.mkdir(parents=True, exist_ok=True)
    unit = f"""[Unit]
Description=EL gaze Javis OS local assistant dashboard
After=network.target

[Service]
Type=simple
WorkingDirectory={source / 'server'}
Environment=JAVIS_HOST=127.0.0.1
Environment=JAVIS_PORT=7777
Environment=JAVIS_REQUIRE_LOGIN=1
Environment=JAVIS_STATE_DIR={state}
Environment=BRAINS_DIR={brains}
ExecStart={venv / 'bin' / 'python'} -m uvicorn main:app --app-dir {source / 'server'} --host 127.0.0.1 --port 7777
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
"""
    unit_path.write_text(unit, encoding="utf-8")
    unit_path.chmod(0o600)
    if not shutil.which("systemctl"):
        print(f"Javis dependencies are installed. Start manually with: {venv}/bin/python -m uvicorn main:app --app-dir {source / 'server'} --host 127.0.0.1 --port 7777")
        return 0
    for argv in (["systemctl", "--user", "daemon-reload"], ["systemctl", "--user", "enable", "--now", "el-gaze-javis.service"]):
        code = _run(list(argv))
        if code:
            print("Javis files are installed, but the user service could not be started. See: systemctl --user status el-gaze-javis.service", file=sys.stderr)
            return code
    print("Javis OS is running at http://127.0.0.1:7777. Sign in/create the owner account in the local dashboard.")
    print("Install-count ping is disabled. No AI provider/CLI or API key was installed or configured.")
    return 0


def install_jarvis_voice() -> int:
    """Install the upstream Jarvis desktop assistant into a private per-user venv."""
    source = VENDOR / "jarvis-desktop-voice-assistant"
    if not (source / "Jarvis" / "jarvis.py").is_file() or not (source / "requirements.txt").is_file():
        print("Jarvis Desktop Voice Assistant source is not present in this EL gaze image.", file=sys.stderr)
        return 2
    destination = _data_home() / "jarvis-desktop-voice-assistant"
    if not destination.exists():
        shutil.copytree(source, destination, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", "build", "dist"))
    venv = destination / ".venv"
    python = shutil.which("python3") or sys.executable
    if not (venv / "bin" / "python").is_file():
        code = _run([python, "-m", "venv", str(venv)])
        if code:
            return code
    code = _run([str(venv / "bin" / "pip"), "install", "--disable-pip-version-check", "-r", str(destination / "requirements.txt")])
    if code:
        print("Jarvis dependencies failed to install. Check PortAudio/eSpeak packages, then retry.", file=sys.stderr)
        return code
    print("Jarvis Desktop Voice Assistant is installed for this user.")
    print("Voice uses Google Web Speech recognition; EL gaze asks for consent before starting it.")
    return 0


def run_jarvis(language: str = "en", text_mode: bool = False) -> int:
    app = _data_home() / "jarvis-desktop-voice-assistant"
    python = app / ".venv" / "bin" / "python"
    script = app / "Jarvis" / "jarvis.py"
    if not python.is_file() or not script.is_file():
        print("Jarvis is not installed. Run: el-gaze setup install jarvis-voice", file=sys.stderr)
        return 2
    if not text_mode:
        print("Voice privacy notice: Jarvis sends microphone audio to Google Web Speech for recognition.")
        print("It also needs microphone access and local audio support. No recording is made until you confirm.")
        try:
            answer = input("Start voice recognition? Type YES to continue: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("Cancelled; microphone was not opened.")
            return 1
        if answer != "YES":
            print("Cancelled; microphone was not opened.")
            return 1
    args = [str(python), str(script), "--lang", language]
    if text_mode:
        args.append("--text")
    return _run(args, cwd=app)


def open_javis_os() -> int:
    url = "http://127.0.0.1:7777"
    running = False
    try:
        request = urllib.request.Request(url, headers={"Accept": "text/html"})
        with urllib.request.urlopen(request, timeout=1) as response:
            running = response.status == 200
    except (OSError, urllib.error.URLError, TimeoutError):
        pass
    if not running and shutil.which("systemctl") and os.environ.get("XDG_RUNTIME_DIR"):
        status = subprocess.run(["systemctl", "--user", "is-active", "--quiet", "el-gaze-javis.service"], check=False, capture_output=True)
        running = status.returncode == 0
    if not running:
        print("Javis OS is not running. Install/start it with: el-gaze setup install javis-os", file=sys.stderr)
        return 2
    browser = shutil.which("xdg-open")
    if not browser:
        print(f"Open {url} in your browser.")
        return 0
    return _run([browser, url])
