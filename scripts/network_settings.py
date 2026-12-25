"""Safe per-user proxy environment configuration for EL gaze-launched apps."""
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

PROXY_FILE = ".config/environment.d/90-el-gaze-proxy.conf"


def _proxy_uri(value, label):
    if not isinstance(value, str) or len(value) > 512 or any(c.isspace() for c in value):
        raise ValueError(f"{label} must be a simple proxy URL without spaces or credentials.")
    parsed = urlsplit(value)
    if parsed.scheme.lower() not in ("http", "https", "socks5", "socks5h") or not parsed.hostname:
        raise ValueError(f"{label} must use http, https, socks5, or socks5h and include a host.")
    if parsed.username or parsed.password or parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise ValueError(f"{label} cannot contain credentials, a path, query, or fragment.")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError(f"{label} has an invalid port.") from exc
    if not port or not 1 <= port <= 65535:
        raise ValueError(f"{label} must include a valid port.")
    if not re.fullmatch(r"[A-Za-z0-9.\-:\[\]]+", parsed.netloc):
        raise ValueError(f"{label} contains unsupported characters.")
    return f"{parsed.scheme.lower()}://{parsed.netloc}"


def _no_proxy(value):
    if not isinstance(value, str) or len(value) > 1000:
        raise ValueError("Bypass list is too long.")
    entries=[]
    for raw in value.split(","):
        item=raw.strip()
        if not item:
            continue
        if not re.fullmatch(r"(?:\*\.)?[A-Za-z0-9.-]+|\*|(?:\[[0-9A-Fa-f:]+\]|[0-9A-Fa-f:.]+)(?:/\d{1,3})?", item):
            raise ValueError("Bypass entries must be hostnames, IP addresses, CIDRs, or *.")
        entries.append(item)
    return ",".join(entries)


def _env_file(home=None):
    return (Path(home) if home else Path.home()) / PROXY_FILE


def configure_proxy(http_proxy, https_proxy="", all_proxy="", no_proxy="", home=None):
    values={}
    for key, value in (("HTTP_PROXY",http_proxy),("HTTPS_PROXY",https_proxy),("ALL_PROXY",all_proxy)):
        if value:
            values[key]=_proxy_uri(value,key)
    if not values:
        raise ValueError("Enter at least one proxy URL.")
    bypass=_no_proxy(no_proxy)
    if bypass:
        values["NO_PROXY"]=bypass
    lines=[f'{key}="{value}"' for key,value in values.items()]
    path=_env_file(home)
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(prefix=".el-gaze-proxy-",dir=str(path.parent),text=True)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as stream:
            stream.write("# EL gaze per-user proxy settings. Edit through EL gaze Settings.\n")
            stream.write("\n".join(lines)+"\n")
        os.chmod(temp,0o600)
        os.replace(temp,path)
    except Exception:
        try: os.unlink(temp)
        except OSError: pass
        raise
    for key in ("HTTP_PROXY","HTTPS_PROXY","ALL_PROXY","NO_PROXY"):
        os.environ.pop(key,None); os.environ.pop(key.lower(),None)
    for key,value in values.items():
        os.environ[key]=value; os.environ[key.lower()]=value
    return {"configured":True,"scope":"EL gaze-launched applications and future user sessions","restartRequired":True,"path":str(path)}


def proxy_status(home=None):
    path=_env_file(home)
    return {"configured":path.is_file(),"scope":"EL gaze-launched applications and future user sessions","restartRequired":True}


def clear_proxy(home=None):
    path=_env_file(home)
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        raise RuntimeError("Could not remove the per-user proxy settings file.") from exc
    for key in ("HTTP_PROXY","HTTPS_PROXY","ALL_PROXY","NO_PROXY"):
        os.environ.pop(key,None); os.environ.pop(key.lower(),None)
    return {"configured":False,"restartRequired":True}
