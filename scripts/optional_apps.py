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


def _openultron_paths() -> tuple[Path, Path, Path]:
    source = VENDOR / "openultron"
    destination = _data_home() / "openultron"
    uv_env = _data_home() / "openultron-tools"
    return source, destination, uv_env


def install_openultron() -> int:
    """Provision OpenUltron's upstream CLI, voice, browser, and HUD stack per user."""
    source, destination, uv_env = _openultron_paths()
    if not (source / "LICENSE").is_file() or not (source / "pyproject.toml").is_file():
        print("OpenUltron source and Apache license are not present in this EL gaze image.", file=sys.stderr)
        return 2
    if not (3, 11) <= sys.version_info[:2] < (3, 14):
        print("OpenUltron requires Python 3.11–3.13. Install a supported Python and retry.", file=sys.stderr)
        return 2
    node = shutil.which("node")
    npm = shutil.which("npm")
    if not node or not npm:
        print("OpenUltron's HUD requires Node.js 22+ and npm. Install them, then retry.", file=sys.stderr)
        return 2
    try:
        version = subprocess.run([node, "--version"], check=True, text=True, capture_output=True, timeout=10).stdout.strip().lstrip("v")
        major = int(version.split(".", 1)[0])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        print("Could not verify Node.js. OpenUltron requires Node.js 22+.", file=sys.stderr)
        return 2
    if major < 22:
        print(f"Node.js {version} is too old; OpenUltron requires Node.js 22+.", file=sys.stderr)
        return 2
    if not destination.exists():
        try:
            shutil.copytree(source, destination, ignore=shutil.ignore_patterns(".git", ".venv", "node_modules", "__pycache__", "*.pyc", "dist", "build", ".pytest_cache"))
        except OSError as error:
            print(f"Could not copy OpenUltron source: {error}", file=sys.stderr)
            return 2
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    python = shutil.which("python3") or sys.executable
    bootstrap = uv_env / "bin" / "python"
    if not bootstrap.is_file():
        code = _run([python, "-m", "venv", str(uv_env)])
        if code:
            return code
    uv = uv_env / "bin" / "uv"
    if not uv.is_file():
        code = _run([str(uv_env / "bin" / "pip"), "install", "--disable-pip-version-check", "uv"])
        if code:
            print("Could not install the isolated uv package manager.", file=sys.stderr)
            return code
    # Enable the upstream Linux-capable assistant, voice, HUD, browser, model,
    # search, memory, and messaging integrations. Platform/hardware-specific
    # inference and research/mining extras are intentionally not installed.
    extras = [
        "desktop", "voice", "ultron-desktop", "browser", "tools-search",
        "inference-cloud", "inference-google", "inference-litellm",
        "memory-bm25", "memory-pdf", "channel-gmail", "channel-discord",
        "channel-slack", "channel-line", "channel-viber", "channel-messenger",
        "channel-reddit", "channel-mastodon", "channel-xmpp",
        "channel-rocketchat", "channel-zulip", "channel-twitter",
        "channel-twitch", "channel-nostr", "channel-twilio",
    ]
    code = _run([str(uv), "sync", "--no-dev", *[arg for extra in extras for arg in ("--extra", extra)]], cwd=destination)
    if code:
        print("OpenUltron Python dependencies did not finish installing; retry after reviewing the reported error.", file=sys.stderr)
        return code
    code = _run([npm, "ci", "--no-audit", "--no-fund"], cwd=destination / "frontend")
    if code:
        print("OpenUltron HUD dependencies did not install. Check Node/npm and retry.", file=sys.stderr)
        return code
    print("OpenUltron's upstream Python, voice, browser, and HUD components are installed in a per-user environment.")
    print("Launch with `el-gaze openultron`. Windows-only orb/Pilot controls are not available on Linux; provider keys and microphone access are not configured automatically.")
    return 0


def openultron_status() -> dict:
    try:
        with urllib.request.urlopen("http://127.0.0.1:5173/ultron", timeout=1) as response:
            return {"available": response.status == 200, "url": "http://127.0.0.1:5173/ultron"}
    except (OSError, urllib.error.URLError, TimeoutError):
        return {"available": False, "url": "http://127.0.0.1:5173/ultron"}


def start_openultron() -> dict:
    """Start the local OpenUltron GUI without exposing it beyond loopback."""
    _, destination, uv_env = _openultron_paths()
    uv = uv_env / "bin" / "uv"
    if not uv.is_file() or not (destination / ".venv" / "bin" / "python").is_file() or not (destination / "frontend" / "node_modules" / ".bin" / "vite").is_file():
        raise RuntimeError("OpenUltron is not installed. Run `el-gaze setup install openultron` first.")
    if openultron_status()["available"]:
        return {"started": True, "alreadyRunning": True, "url": "http://127.0.0.1:5173/ultron"}
    argv = [str(uv), "run", "--no-sync", "ultron", "gui", "--no-browser"]
    try:
        process = subprocess.Popen(argv, cwd=destination, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=(os.name != "nt"))
    except OSError as error:
        raise RuntimeError(f"Could not start OpenUltron: {error}") from error
    return {"started": True, "alreadyRunning": False, "pid": process.pid, "url": "http://127.0.0.1:5173/ultron"}


def run_openultron() -> int:
    """Start the upstream local OpenUltron GUI from its isolated environment."""
    _, destination, uv_env = _openultron_paths()
    uv = uv_env / "bin" / "uv"
    if not uv.is_file() or not (destination / "frontend" / "package.json").is_file():
        print("OpenUltron is not installed. Run: el-gaze setup install openultron", file=sys.stderr)
        return 2
    return _run([str(uv), "run", "--no-sync", "ultron", "gui"], cwd=destination)


def install_speaker_recognition() -> int:
    """Install local-only CPU speaker verification runtime; model weights download on first enrollment."""
    import venv
    app_dir = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "el-gaze" / "speaker-recognition"
    app_dir.mkdir(parents=True, exist_ok=True)
    environment = app_dir / ".venv"
    if not (environment / "bin/python").is_file():
        venv.EnvBuilder(with_pip=True).create(environment)
    python = environment / "bin/python"
    env = dict(os.environ, PIP_DISABLE_PIP_VERSION_CHECK="1", PIP_NO_INPUT="1")
    result = subprocess.run([str(python), "-m", "pip", "install", "--index-url", "https://download.pytorch.org/whl/cpu", "torch==2.7.1", "torchaudio==2.7.1"], env=env, check=False, timeout=1800)
    if result.returncode:
        print("CPU PyTorch runtime installation failed; no audio was captured.")
        return result.returncode
    result = subprocess.run([str(python), "-m", "pip", "install", "speechbrain==1.0.3", "huggingface_hub==0.29.3"], env=env, check=False, timeout=1200)
    if result.returncode:
        print("SpeechBrain installation failed; no audio was captured.")
        return result.returncode
    print("Local speaker verification runtime installed. First enrollment downloads the pinned SpeechBrain ECAPA model from Hugging Face; speech audio is processed locally. Confirm model-weight terms before redistribution.")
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


def start_jarvis_terminal(language: str = "en", text_mode: bool = False, confirmed: bool = False) -> dict:
    """Launch installed Jarvis in a visible terminal; voice mode needs explicit UI consent."""
    if language not in ("en", "fr"):
        raise ValueError("Jarvis language must be en or fr.")
    if not text_mode and confirmed is not True:
        raise ValueError("Voice mode requires explicit microphone and Google Web Speech consent.")
    app = _data_home() / "jarvis-desktop-voice-assistant"
    python = app / ".venv" / "bin" / "python"
    script = app / "Jarvis" / "jarvis.py"
    if not python.is_file() or not script.is_file():
        raise RuntimeError("Jarvis is not installed. Run `el-gaze setup install jarvis-voice` first.")
    terminal = shutil.which("x-terminal-emulator")
    if not terminal:
        raise RuntimeError("No x-terminal-emulator was found. Run `el-gaze jarvis --lang " + language + (" --text" if text_mode else "") + "` from EL gaze Terminal.")
    argv = [terminal, "-e", str(python), str(script), "--lang", language]
    if text_mode:
        argv.append("--text")
    try:
        process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=(os.name != "nt"))
    except OSError as error:
        raise RuntimeError(f"Could not launch Jarvis in a terminal: {error}") from error
    return {"started": True, "pid": process.pid, "mode": "text" if text_mode else "voice", "language": language}


def start_javis_dashboard() -> dict:
    """Start the already-installed, authenticated loopback Javis user service."""
    url = "http://127.0.0.1:7777"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept":"text/html"}), timeout=1) as response:
            if response.status == 200:
                return {"started": True, "alreadyRunning": True, "url": url}
    except (OSError, urllib.error.URLError, TimeoutError):
        pass
    if not shutil.which("systemctl") or not os.environ.get("XDG_RUNTIME_DIR"):
        raise RuntimeError("Javis is installed but not reachable. Start its user service with `systemctl --user start el-gaze-javis.service`.")
    unit = Path.home() / ".config/systemd/user/el-gaze-javis.service"
    if not unit.is_file():
        raise RuntimeError("Javis is not installed. Run `el-gaze setup install javis-os` first.")
    result = subprocess.run(["systemctl", "--user", "start", "el-gaze-javis.service"], check=False, capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise RuntimeError("Could not start Javis user service. Check `systemctl --user status el-gaze-javis.service`.")
    return {"started": True, "alreadyRunning": False, "url": url}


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
