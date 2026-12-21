"""EL gaze-owned, loopback-only lifecycle helpers for the vendored MasterPeon service."""
from __future__ import annotations

import os
import json
import secrets
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVICE_DIR = ROOT / "vendor" / "masterpeon"
COMPOSE_FILE = SERVICE_DIR / "docker-compose.el-gaze.yml"


def data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "el-gaze" / "masterpeon"


def env_file_path() -> Path:
    return data_home() / "runtime.env"


def _read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def prepare() -> Path:
    """Create strong local-only service credentials; never create provider/payment keys."""
    if not COMPOSE_FILE.is_file():
        raise RuntimeError("The EL gaze MasterPeon Compose profile is missing from this image.")
    path = env_file_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        path.parent.chmod(0o700)
    except OSError:
        pass
    if not path.exists():
        values = {
            "MP_POSTGRES_PASSWORD": secrets.token_urlsafe(36),
            "MP_SECRET_KEY": secrets.token_urlsafe(48),
            "MP_ADMIN_USERNAME": "el-admin",
            "MP_ADMIN_PASSWORD": secrets.token_urlsafe(32),
        }
        temporary = path.with_suffix(".tmp")
        temporary.write_text("".join(f"{key}={value}\n" for key, value in values.items()), encoding="utf-8")
        temporary.chmod(0o600)
        os.replace(temporary, path)
    else:
        path.chmod(0o600)
        values = _read_env(path)
        required = {"MP_POSTGRES_PASSWORD", "MP_SECRET_KEY", "MP_ADMIN_USERNAME", "MP_ADMIN_PASSWORD"}
        if not required.issubset(values) or any(not values[key] for key in required):
            raise RuntimeError("Existing MasterPeon credentials file is incomplete; back it up and remove it to regenerate.")
    return path


def credentials() -> dict[str, str]:
    path = env_file_path()
    if not path.is_file():
        raise RuntimeError("MasterPeon is not prepared yet. Run `el-gaze masterpeon prepare` first.")
    values = _read_env(path)
    return {"username": values["MP_ADMIN_USERNAME"], "password": values["MP_ADMIN_PASSWORD"]}


def _compose_args() -> tuple[list[str], dict[str, str]]:
    docker = shutil.which("docker")
    if not docker:
        raise RuntimeError("Docker is not installed. Install Docker Engine and the Compose plugin before starting MasterPeon.")
    path = prepare()
    env = os.environ.copy()
    env["MASTERPEON_ENV_FILE"] = str(path)
    for key, value in _read_env(path).items():
        env[key] = value
    return [docker, "compose", "--env-file", str(path), "-f", str(COMPOSE_FILE), "--project-directory", str(SERVICE_DIR)], env


def service_status() -> dict:
    path = env_file_path()
    if not path.is_file():
        return {"prepared": False, "running": False, "message": "Run el-gaze masterpeon prepare first."}
    try:
        args, env = _compose_args()
    except (OSError, RuntimeError) as error:
        return {"prepared": True, "running": False, "message": str(error)}
    try:
        result = subprocess.run(args + ["ps", "--format", "json"], cwd=SERVICE_DIR, env=env, check=False, text=True, capture_output=True, timeout=15)
        try:
            rows = json.loads(result.stdout) if result.returncode == 0 and result.stdout.strip() else []
        except json.JSONDecodeError:
            rows = [json.loads(line) for line in result.stdout.splitlines() if line.strip()] if result.returncode == 0 else []
        if isinstance(rows, dict):
            rows = [rows]
        running = any(isinstance(row, dict) and str(row.get("State", row.get("state", ""))).lower() == "running" for row in rows)
        return {"prepared": True, "running": running, "message": "MasterPeon is running." if running else "MasterPeon is stopped or still building.", "composeExitCode": result.returncode}
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"prepared": True, "running": False, "message": f"Could not inspect Docker Compose: {error}"}


def start_background() -> dict:
    """Start an explicit Compose build asynchronously; no tools/scans are launched."""
    status = service_status()
    if status.get("running"):
        return {"started": True, "alreadyRunning": True, "message": "MasterPeon is already running."}
    args, env = _compose_args()
    log_path = data_home() / "compose.log"
    log_stream = log_path.open("ab", buffering=0)
    try:
        process = subprocess.Popen(args + ["up", "-d", "--build"], cwd=SERVICE_DIR, env=env, stdin=subprocess.DEVNULL, stdout=log_stream, stderr=subprocess.STDOUT, start_new_session=(os.name != "nt"))
    except OSError:
        log_stream.close()
        raise
    log_stream.close()
    return {"started": True, "pid": process.pid, "message": "MasterPeon image build/service startup started. No scans are run."}


def stop_background() -> dict:
    if not env_file_path().is_file():
        return {"stopped": True, "message": "MasterPeon is not prepared; nothing to stop."}
    args, env = _compose_args()
    result = subprocess.run(args + ["stop"], cwd=SERVICE_DIR, env=env, check=False, text=True, capture_output=True, timeout=60)
    if result.returncode:
        raise RuntimeError((result.stderr or "Docker Compose could not stop MasterPeon.")[-500:])
    return {"stopped": True, "message": "MasterPeon containers stopped; named data volumes remain."}


def service_action(action: str, *, confirmed: bool = False) -> int:
    if action == "prepare":
        path = prepare()
        print(f"Generated local-only credentials at {path} (permissions 0600).")
        print("No payment or external-provider credentials were added. Retrieve the local login with `el-gaze masterpeon credentials`.")
        return 0
    if action == "credentials":
        try:
            login = credentials()
        except (OSError, KeyError, RuntimeError) as error:
            print(str(error))
            return 2
        print(f"MasterPeon local login\nUsername: {login['username']}\nPassword: {login['password']}\nKeep these credentials private; no registration flow is enabled.")
        return 0
    if action not in {"up", "stop", "status"}:
        print("Supported actions: prepare, up, stop, status, credentials")
        return 2
    if action == "up" and not confirmed:
        print("Starting builds the vendored MasterPeon Kali image and starts its authenticated API bound to 127.0.0.1:7810.")
        try:
            answer = input("Type START to continue (no scans will be run): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("Cancelled; no service started.")
            return 1
        if answer != "START":
            print("Cancelled; no service started.")
            return 1
    try:
        args, env = _compose_args()
    except (OSError, RuntimeError) as error:
        print(str(error))
        return 2
    compose_action = "up" if action == "up" else ("stop" if action == "stop" else "ps")
    command = args + (["up", "-d", "--build"] if action == "up" else (["stop"] if action == "stop" else ["ps"]))
    try:
        result = subprocess.run(command, cwd=SERVICE_DIR, env=env, check=False)
    except OSError as error:
        print(f"Could not invoke Docker Compose: {error}")
        return 2
    if result.returncode == 0 and action == "up":
        print("MasterPeon API is exposed only on loopback at http://127.0.0.1:7810. It still requires its local account credentials.")
        print("The arbitrary terminal API remains powerful. Use only on a trusted, single-user local machine; no scan is run during startup.")
    return result.returncode
