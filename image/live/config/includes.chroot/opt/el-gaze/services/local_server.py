#!/usr/bin/env python3
"""Loopback-only EL gaze shell host and constrained local Ollama chat bridge."""
import http.client
import json
import re
import ipaddress
import socket
import urllib.error
import urllib.parse
import urllib.request
import time
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
PORT = 8765
ORIGIN = f"http://{HOST}:{PORT}"
MAX_BODY = 64 * 1024
MODEL_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,100}$")


def ollama_get_tags():
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=3)
    try:
        conn.request("GET", "/api/tags", headers={"Accept": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            return None
        data = json.loads(response.read(2 * 1024 * 1024))
        return [x.get("name", "") for x in data.get("models", []) if isinstance(x, dict)]
    except (OSError, ValueError, http.client.HTTPException):
        return None
    finally:
        conn.close()


def validate_archive_target(value):
    if not isinstance(value, str) or len(value) > 2048 or any(ord(ch) < 32 for ch in value):
        raise ValueError("Enter a valid public HTTP or HTTPS URL.")
    try:
        parsed = urllib.parse.urlsplit(value.strip())
        host = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Enter a valid public HTTP or HTTPS URL.") from exc
    if parsed.scheme not in ("http", "https") or not host or parsed.username or parsed.password:
        raise ValueError("Only public HTTP/HTTPS URLs without embedded credentials are accepted.")
    try:
        host = host.encode("idna").decode("ascii").lower().rstrip(".")
    except UnicodeError as exc:
        raise ValueError("Enter a valid public hostname.") from exc
    if host in ("localhost",) or host.endswith((".localhost", ".local", ".internal", ".lan")) or "." not in host:
        raise ValueError("Local, single-label, or private hostnames are not accepted.")
    try:
        address = ipaddress.ip_address(host.strip("[]"))
        if not address.is_global:
            raise ValueError("Private or reserved IP targets are not accepted.")
        if address.version == 6:
            raise ValueError("IPv6 URL targets are not currently supported.")
    except ValueError as exc:
        if "not accepted" in str(exc):
            raise
        # Not an IP address; treat it as a hostname.
        pass
    if port is not None and not 1 <= port <= 65535:
        raise ValueError("Invalid port.")
    netloc = host + (f":{port}" if port else "")
    return urllib.parse.urlunsplit((parsed.scheme, netloc, parsed.path or "/", parsed.query, ""))


def fetch_archive_snapshots(value):
    target = validate_archive_target(value)
    query = urllib.parse.urlencode({"url": target, "output": "json", "fl": "timestamp,original,statuscode,digest", "filter": "statuscode:200", "collapse": "digest"})
    request = urllib.request.Request("https://web.archive.org/cdx/search/cdx?" + query, headers={"User-Agent": "EL-gaze-archive-search/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=20) as response:
        payload = response.read(2 * 1024 * 1024 + 1)
    if len(payload) > 2 * 1024 * 1024:
        raise RuntimeError("Archive response exceeded the size limit")
    rows = json.loads(payload.decode("utf-8"))
    if not isinstance(rows, list) or not rows:
        return []
    header = rows[0] if isinstance(rows[0], list) else []
    snapshots = []
    for row in rows[1:501]:
        if not isinstance(row, list):
            continue
        record = dict(zip(header, row))
        timestamp = record.get("timestamp", "")
        if not re.fullmatch(r"\d{14}", timestamp):
            continue
        snapshots.append({"timestamp": timestamp, "original": record.get("original", ""), "status": record.get("statuscode", ""), "url": f"https://web.archive.org/web/{timestamp}/{urllib.parse.quote(record.get('original',''), safe=':/?&=%#')}"})
    return snapshots


_nominatim_lock = threading.Lock()
_last_nominatim = 0.0


class DenyRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def query_nominatim(query):
    global _last_nominatim
    if not isinstance(query, str) or len(query.strip()) < 2 or len(query) > 200 or any(ord(c) < 32 for c in query):
        raise ValueError("Enter a place query between 2 and 200 characters.")
    with _nominatim_lock:
        wait = 1.0 - (time.monotonic() - _last_nominatim)
        if wait > 0:
            time.sleep(wait)
        params = urllib.parse.urlencode({"q": query.strip(), "format": "jsonv2", "limit": "10", "addressdetails": "1"})
        request = urllib.request.Request("https://nominatim.openstreetmap.org/search?" + params, headers={"User-Agent": "EL-gaze/0.1 (user-initiated local map research)", "Accept": "application/json"})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), DenyRedirects())
        try:
            with opener.open(request, timeout=20) as response:
                payload = response.read(1024 * 1024 + 1)
            _last_nominatim = time.monotonic()
        except (OSError, urllib.error.URLError, TimeoutError, http.client.HTTPException) as exc:
            raise RuntimeError("OpenStreetMap geocoding service is unavailable") from exc
    if len(payload) > 1024 * 1024:
        raise RuntimeError("Map provider response exceeded the size limit")
    data = json.loads(payload.decode("utf-8"))
    if not isinstance(data, list):
        raise RuntimeError("Map provider returned invalid data")
    results = []
    for item in data[:10]:
        if not isinstance(item, dict):
            continue
        try:
            lat, lon = float(item["lat"]), float(item["lon"])
        except (KeyError, ValueError, TypeError):
            continue
        results.append({"name": str(item.get("display_name", ""))[:500], "latitude": lat, "longitude": lon, "category": str(item.get("category", ""))[:80], "type": str(item.get("type", ""))[:80], "osmType": str(item.get("osm_type", "")), "osmId": str(item.get("osm_id", ""))})
    return results


def ollama_chat(payload):
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=180)
    try:
        body = json.dumps(payload).encode("utf-8")
        conn.request("POST", "/api/chat", body=body, headers={"Content-Type": "application/json"})
        response = conn.getresponse()
        data = response.read(1024 * 1024)
        if response.status != 200:
            raise RuntimeError(f"Local model service returned HTTP {response.status}")
        result = json.loads(data)
        message = result.get("message", {})
        text = message.get("content", "") if isinstance(message, dict) else ""
        if not isinstance(text, str):
            raise RuntimeError("Local model returned an invalid response")
        return text
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise RuntimeError("Local Ollama is unavailable or returned invalid data") from exc
    finally:
        conn.close()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):
        # Never log prompt or response bodies.
        print("EL gaze local service: " + (fmt % args))

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        super().end_headers()

    def _json(self, status, value):
        encoded = json.dumps(value).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        if self.path == "/api/assistant/status":
            models = ollama_get_tags()
            return self._json(200, {"available": models is not None, "models": models or [], "localOnly": True})
        if self.path.startswith("/api/research/map?"):
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}" or self.headers.get("X-EL-Consent") != "user-confirmed":
                return self._json(403, {"error": "Request origin or consent rejected"})
            params = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            try:
                query = params.get("query", [""])[0]
                results = query_nominatim(query)
                return self._json(200, {"query": query, "results": results, "provider": "Nominatim / OpenStreetMap", "attribution": "© OpenStreetMap contributors", "networkDisclosure": "The search text was sent to nominatim.openstreetmap.org."})
            except ValueError as exc:
                return self._json(400, {"error": str(exc)})
            except (RuntimeError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                return self._json(502, {"error": str(exc)})
        if self.path.startswith("/api/research/archive?"):
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}" or self.headers.get("X-EL-Consent") != "user-confirmed":
                return self._json(403, {"error": "Request origin or consent rejected"})
            params = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            try:
                target = params.get("url", [""])[0]
                snapshots = fetch_archive_snapshots(target)
                return self._json(200, {"target": validate_archive_target(target), "snapshots": snapshots, "provider": "Internet Archive Wayback Machine", "networkDisclosure": "The submitted URL was sent to web.archive.org."})
            except ValueError as exc:
                return self._json(400, {"error": str(exc)})
            except (OSError, urllib.error.URLError, TimeoutError, RuntimeError, json.JSONDecodeError) as exc:
                return self._json(502, {"error": f"Internet Archive request failed: {exc}"})
        super().do_GET()

    def do_POST(self):
        if self.path != "/api/assistant/chat":
            return self._json(404, {"error": "Not found"})
        if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}":
            return self._json(403, {"error": "Request origin rejected"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._json(400, {"error": "Invalid content length"})
        if size < 1 or size > MAX_BODY:
            return self._json(413, {"error": "Message is empty or exceeds the local request limit"})
        try:
            data = json.loads(self.rfile.read(size))
            model = data.get("model", "qwen3.5:2b")
            messages = data.get("messages")
            if not isinstance(model, str) or not MODEL_RE.fullmatch(model):
                raise ValueError
            if not isinstance(messages, list) or not 1 <= len(messages) <= 20:
                raise ValueError
            clean = []
            total = 0
            for message in messages:
                if not isinstance(message, dict) or message.get("role") not in ("user", "assistant") or not isinstance(message.get("content"), str):
                    raise ValueError
                text = message["content"]
                total += len(text)
                clean.append({"role": message["role"], "content": text})
            if total > 48_000:
                return self._json(413, {"error": "Conversation exceeds the local request limit"})
        except (ValueError, TypeError, json.JSONDecodeError):
            return self._json(400, {"error": "Invalid local chat request"})
        try:
            text = ollama_chat({"model": model, "messages": clean, "stream": False})
            return self._json(200, {"reply": text, "localOnly": True})
        except RuntimeError as exc:
            return self._json(503, {"error": str(exc)})


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.daemon_threads = True
    print(f"EL gaze local service listening only on {HOST}:{PORT}")
    server.serve_forever()

if __name__ == "__main__":
    main()
