#!/usr/bin/env python3
"""Loopback-only EL gaze shell host and constrained local Ollama chat bridge."""
import http.client
import ssl
import os
import tempfile
import uuid
from datetime import datetime, timezone
import json
import os
import re
import ipaddress
import socket
import urllib.error
import urllib.parse
import urllib.request
import time
import threading
import subprocess
import shutil
import sys
import base64
import math
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from desktop_apps import search_flathub, install_flatpak_app, FLATPAK_ID_RE, launch_chrome, list_installed_desktop_apps, launch_desktop_app
from optional_apps import start_openultron, openultron_status, start_jarvis_terminal, start_javis_dashboard
from masterpeon_service import service_status as masterpeon_status, start_background as start_masterpeon, stop_background as stop_masterpeon
from voice_recognition import enroll as enroll_voice_profile, verify as verify_voice_profile, delete_profile as delete_voice_profile, profile_status as voice_profile_status
from network_settings import configure_proxy, clear_proxy, proxy_status
HOST = "127.0.0.1"
PORT = 8765
ORIGIN = f"http://{HOST}:{PORT}"
MAX_BODY = 64 * 1024
MODEL_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,100}$")
CENSYS_PAT_RE = re.compile(r"^[!-~]{16,512}$")
_censys_lock = threading.Lock()
_last_censys = 0.0
ASSET_MONITOR_MAX_ASSETS = 25
ASSET_MONITOR_MAX_PORTS = 8
ASSET_MONITOR_TIMEOUT = 2.0
ASSET_MONITOR_INTERVAL = 3600
_asset_monitor_lock = threading.RLock()

_LOCAL_MODEL_IDS = {"dolphin3:8b"}
_model_pull_lock = threading.Lock()
_model_pull_process = None
_model_pull_model = None
_model_pull_log = None


def start_local_model_pull(model):
    global _model_pull_process, _model_pull_model, _model_pull_log
    if model not in _LOCAL_MODEL_IDS:
        raise ValueError("That model is not on EL gaze's reviewed local-model list.")
    ollama = shutil.which("ollama")
    if not ollama:
        raise RuntimeError("Ollama is not installed. Set up the local Ollama runtime before downloading a model.")
    installed = ollama_get_tags()
    if installed is None:
        raise RuntimeError("Ollama is installed but its local service is not running.")
    if any(name == model or name == model + ":latest" for name in installed):
        return {"started": False, "installed": True, "model": model}
    with _model_pull_lock:
        if _model_pull_process is not None and _model_pull_process.poll() is None:
            if _model_pull_model == model:
                return {"started": True, "alreadyRunning": True, "model": model}
            raise RuntimeError("Another EL gaze model download is already running.")
        log_dir = Path.home() / ".local" / "share" / "el-gaze" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            log_dir.chmod(0o700)
        except OSError:
            pass
        log_path = log_dir / "local-model-pull.log"
        with log_path.open("wb") as log:
            os.chmod(log_path, 0o600)
            process = subprocess.Popen([ollama, "pull", model], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=(os.name != "nt"))
        _model_pull_process, _model_pull_model, _model_pull_log = process, model, log_path
        return {"started": True, "alreadyRunning": False, "model": model}


def local_model_pull_status():
    with _model_pull_lock:
        process, model, log_path = _model_pull_process, _model_pull_model, _model_pull_log
        if process is None:
            return {"running": False, "state": "idle"}
        code = process.poll()
        try:
            with log_path.open("rb") as log:
                log.seek(max(0, log.seek(0, 2) - 4096))
                output = log.read().decode("utf-8", errors="replace")[-2048:]
        except OSError:
            output = ""
        return {"running": code is None, "state": "running" if code is None else ("complete" if code == 0 else "failed"), "model": model, "exitCode": code, "output": output}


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


def query_adsb(latitude, longitude, radius_nm=25):
    """Fetch bounded live aircraft observations around user-supplied coordinates."""
    try:
        lat, lon, radius = float(latitude), float(longitude), int(radius_nm)
    except (TypeError, ValueError) as exc:
        raise ValueError("Enter valid latitude, longitude, and radius values.") from exc
    if not (-90 <= lat <= 90 and -180 <= lon <= 180 and 1 <= radius <= 250):
        raise ValueError("Latitude/longitude are out of range; radius must be 1–250 nautical miles.")
    params = urllib.parse.urlencode({"lat": f"{lat:.5f}", "lon": f"{lon:.5f}", "dist": str(radius)})
    request = urllib.request.Request("https://api.adsb.lol/v2/lat/" + f"{lat:.5f}" + "/lon/" + f"{lon:.5f}" + "/dist/" + str(radius), headers={"User-Agent":"EL-gaze-flight/1.0", "Accept":"application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), DenyRedirects())
    try:
        with opener.open(request, timeout=20) as response:
            payload = response.read(2 * 1024 * 1024 + 1)
    except (OSError, urllib.error.URLError, TimeoutError, http.client.HTTPException) as exc:
        raise RuntimeError("ADSB.lol is unavailable or the request failed.") from exc
    if len(payload) > 2 * 1024 * 1024:
        raise RuntimeError("Flight-data response exceeded the size limit.")
    data = json.loads(payload.decode("utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("aircraft", []), list):
        raise RuntimeError("ADSB.lol returned invalid data.")
    aircraft = []
    for item in data.get("aircraft", [])[:100]:
        if not isinstance(item, dict):
            continue
        aircraft.append({"hex": str(item.get("hex", ""))[:16], "callsign": str(item.get("flight", "")).strip()[:16], "latitude": item.get("lat") if isinstance(item.get("lat"), (int, float)) else None, "longitude": item.get("lon") if isinstance(item.get("lon"), (int, float)) else None, "altitudeFeet": item.get("alt_baro") if isinstance(item.get("alt_baro"), (int, float)) else None, "groundSpeedKnots": item.get("gs") if isinstance(item.get("gs"), (int, float)) else None, "trackDegrees": item.get("track") if isinstance(item.get("track"), (int, float)) else None, "squawk": str(item.get("squawk", ""))[:8], "seenSeconds": item.get("seen") if isinstance(item.get("seen"), (int, float)) else None})
    return {"aircraft": aircraft, "count": len(aircraft), "provider": "ADSB.lol", "center": {"latitude": lat, "longitude": lon}, "radiusNm": radius, "disclosure": "Coordinates and radius were sent to api.adsb.lol. Data is public receiver-network data and may be incomplete or delayed."}


def query_overpass(term, location, radius_m=2000):
    """Search named OSM features near a place using a bounded Overpass query."""
    if not isinstance(term, str) or not 2 <= len(term.strip()) <= 80 or any(ord(c) < 32 for c in term):
        raise ValueError("Enter a feature name between 2 and 80 characters.")
    if not isinstance(location, str) or not 2 <= len(location.strip()) <= 200 or any(ord(c) < 32 for c in location):
        raise ValueError("Enter a location between 2 and 200 characters.")
    try:
        radius = int(radius_m)
    except (ValueError, TypeError) as exc:
        raise ValueError("Radius must be a number of meters.") from exc
    if not 100 <= radius <= 10000:
        raise ValueError("Radius must be between 100 and 10,000 meters.")
    places = query_nominatim(location)
    if not places:
        return {"results": [], "provider": "Overpass API / OpenStreetMap", "attribution": "© OpenStreetMap contributors", "disclosure": "Feature and location terms were sent to Nominatim and Overpass."}
    lat, lon = places[0]["latitude"], places[0]["longitude"]
    escaped = re.escape(term.strip()).replace("/", r"\\/")
    ql = f"[out:json][timeout:20];(node(around:{radius},{lat},{lon})[name~\"{escaped}\",i];way(around:{radius},{lat},{lon})[name~\"{escaped}\",i];relation(around:{radius},{lat},{lon})[name~\"{escaped}\",i];);out center tags 100;"
    request = urllib.request.Request("https://overpass-api.de/api/interpreter", data=ql.encode("utf-8"), headers={"User-Agent":"EL-gaze-overpass/1.0", "Content-Type":"application/x-www-form-urlencoded", "Accept":"application/json"}, method="POST")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), DenyRedirects())
    try:
        with opener.open(request, timeout=30) as response:
            payload = response.read(2 * 1024 * 1024 + 1)
    except (OSError, urllib.error.URLError, TimeoutError, http.client.HTTPException) as exc:
        raise RuntimeError("Overpass service is unavailable or the query failed.") from exc
    if len(payload) > 2 * 1024 * 1024:
        raise RuntimeError("Overpass response exceeded the size limit.")
    data = json.loads(payload.decode("utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("elements", []), list):
        raise RuntimeError("Overpass returned invalid data.")
    results = []
    for item in data.get("elements", [])[:100]:
        if not isinstance(item, dict):
            continue
        tags = item.get("tags") if isinstance(item.get("tags"), dict) else {}
        center = item.get("center") if isinstance(item.get("center"), dict) else item
        results.append({"type": str(item.get("type", ""))[:12], "id": str(item.get("id", ""))[:32], "name": str(tags.get("name", ""))[:160], "latitude": center.get("lat"), "longitude": center.get("lon"), "tags": {str(k)[:60]: str(v)[:160] for k,v in list(tags.items())[:20]}})
    return {"results": results, "provider": "Overpass API / OpenStreetMap", "attribution": "© OpenStreetMap contributors", "center": {"latitude": lat, "longitude": lon}, "disclosure": "Feature and location terms were sent to Nominatim and Overpass."}


def query_overpass_ql(query):
    """Run a bounded read-only Overpass QL query against the official API."""
    if not isinstance(query, str) or not 12 <= len(query.strip()) <= 5000 or any(ord(ch) < 32 and ch not in "\n\t\r" for ch in query):
        raise ValueError("Enter Overpass QL between 12 and 5000 characters.")
    ql = query.strip()
    if not re.search(r"\[out\s*:\s*json\s*\]", ql, re.I):
        raise ValueError("For EL gaze results, include the Overpass directive [out:json].")
    if re.search(r"\b(make|convert|foreach)\b", ql, re.I):
        raise ValueError("This EL connector accepts read-only map queries and does not allow make, convert, or foreach statements.")
    timeout_matches = re.findall(r"\[timeout\s*:\s*(\d+)\s*\]", ql, re.I)
    if any(int(value) > 25 for value in timeout_matches):
        raise ValueError("Query timeout cannot exceed 25 seconds.")
    if not timeout_matches:
        ql = re.sub(r"(\[out\s*:\s*json\s*\])", r"\1[timeout:25]", ql, count=1, flags=re.I)
    maxsize_matches = re.findall(r"\[maxsize\s*:\s*(\d+)\s*\]", ql, re.I)
    if any(int(value) > 10000000 for value in maxsize_matches):
        raise ValueError("Query maxsize cannot exceed 10 MB.")
    if not maxsize_matches:
        ql = re.sub(r"(\[out\s*:\s*json\s*\])", r"\1[maxsize:10000000]", ql, count=1, flags=re.I)
    request = urllib.request.Request("https://overpass-api.de/api/interpreter", data=ql.encode("utf-8"), headers={"User-Agent":"EL-gaze-overpass/1.0", "Content-Type":"application/x-www-form-urlencoded", "Accept":"application/json"}, method="POST")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), DenyRedirects())
    try:
        with opener.open(request, timeout=35) as response:
            payload = response.read(2 * 1024 * 1024 + 1)
    except (OSError, urllib.error.URLError, TimeoutError, http.client.HTTPException) as exc:
        raise RuntimeError("Overpass service is unavailable, the query failed, or its time limit was reached.") from exc
    if len(payload) > 2 * 1024 * 1024:
        raise RuntimeError("Overpass response exceeded the 2 MB limit.")
    data = json.loads(payload.decode("utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("elements"), list):
        raise RuntimeError("Overpass returned invalid JSON results.")
    results = []
    for item in data.get("elements", [])[:200]:
        if not isinstance(item, dict):
            continue
        tags = item.get("tags") if isinstance(item.get("tags"), dict) else {}
        center = item.get("center") if isinstance(item.get("center"), dict) else item
        results.append({"type": str(item.get("type", ""))[:12], "id": str(item.get("id", ""))[:32], "name": str(tags.get("name", ""))[:160], "latitude": center.get("lat"), "longitude": center.get("lon"), "tags": {str(k)[:60]: str(v)[:160] for k,v in list(tags.items())[:20]}})
    return {"results": results, "query": ql, "provider": "Overpass API / OpenStreetMap", "attribution": "© OpenStreetMap contributors", "disclosure": "The Overpass QL text was sent to overpass-api.de; the response was capped at 2 MB and 200 displayed results."}


def query_grayhatware(bucket_scope, keywords, api_key):
    """Search only a user-specified bucket scope; return metadata, never object contents or fetch URLs."""
    if not isinstance(bucket_scope, str) or not re.fullmatch(r"(?:[A-Za-z0-9_-]{1,40}|[A-Za-z0-9][A-Za-z0-9.-]{1,180}(?:/[A-Za-z0-9._/-]{1,180})?)", bucket_scope) or ".." in bucket_scope:
        raise ValueError("Enter a bucket ID or bucket hostname/path you own or are authorized to assess.")
    if not isinstance(keywords, str) or not 2 <= len(keywords.strip()) <= 100 or any(ord(ch) < 32 for ch in keywords):
        raise ValueError("Enter search terms between 2 and 100 characters.")
    if not isinstance(api_key, str) or not re.fullmatch(r"[A-Za-z0-9._~-]{16,200}", api_key):
        raise ValueError("Enter a valid GrayHatWarfare API key. EL gaze will not save it.")
    params = urllib.parse.urlencode({"keywords": keywords.strip(), "buckets": bucket_scope, "limit": "50", "start": "0"})
    request = urllib.request.Request("https://buckets.grayhatwarfare.com/api/v2/files?" + params, headers={"Authorization":"Bearer " + api_key, "User-Agent":"EL-gaze-grayhat/1.0", "Accept":"application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), DenyRedirects())
    try:
        with opener.open(request, timeout=30) as response:
            body = response.read(2 * 1024 * 1024 + 1)
    except (OSError, urllib.error.URLError, TimeoutError, http.client.HTTPException) as exc:
        raise RuntimeError("GrayHatWarfare search failed. Check API access, scope, quota, or network.") from exc
    if len(body) > 2 * 1024 * 1024:
        raise RuntimeError("GrayHatWarfare response exceeded the size limit.")
    data = json.loads(body.decode("utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("files", []), list):
        raise RuntimeError("GrayHatWarfare returned invalid data.")
    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    files = []
    for item in data.get("files", [])[:50]:
        if not isinstance(item, dict):
            continue
        files.append({"bucket": str(item.get("bucket", ""))[:240], "filename": str(item.get("filename", ""))[:240], "path": str(item.get("fullPath", ""))[:500], "sizeBytes": item.get("size") if isinstance(item.get("size"), int) else None, "type": str(item.get("type", ""))[:24], "lastModified": item.get("lastModified") if isinstance(item.get("lastModified"), int) else None})
    return {"scope": bucket_scope, "total": max(0, int(meta.get("results", len(files)))), "files": files, "provider": "GrayHatWarfare", "disclosure": "Scoped keyword search terms, bucket scope, and API key were sent to GrayHatWarfare. EL gaze did not save the key. Results contain metadata only; EL gaze does not fetch object contents."}


def query_tineye(image_url, api_key):
    image = validate_archive_target(image_url)
    if not isinstance(api_key, str) or not 16 <= len(api_key) <= 200 or any(ord(ch) < 33 for ch in api_key):
        raise ValueError("Enter a valid TinEye API key. EL gaze will not save it.")
    params = urllib.parse.urlencode({"image_url": image, "limit": 25})
    request = urllib.request.Request("https://api.tineye.com/rest/search/?" + params, headers={"X-API-KEY":api_key, "User-Agent":"EL-gaze-tineye/1.0", "Accept":"application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), DenyRedirects())
    try:
        with opener.open(request, timeout=30) as response:
            body = response.read(2 * 1024 * 1024 + 1)
    except (OSError, urllib.error.URLError, TimeoutError, http.client.HTTPException) as exc:
        raise RuntimeError("TinEye request failed. Check the paid API key, quota, or network.") from exc
    if len(body) > 2 * 1024 * 1024:
        raise RuntimeError("TinEye response exceeded the size limit.")
    data = json.loads(body.decode("utf-8"))
    result = data.get("result", {}) if isinstance(data, dict) else {}
    if not isinstance(result, dict):
        raise RuntimeError("TinEye returned invalid results.")
    matches = []
    for item in result.get("matches", [])[:25]:
        if not isinstance(item, dict):
            continue
        backlinks = item.get("backlinks", []) if isinstance(item.get("backlinks", []), list) else []
        matches.append({"domain": str(item.get("domain", ""))[:160], "imageUrl": str(item.get("image_url", ""))[:1000], "width": item.get("width") if isinstance(item.get("width"), (int,float)) else None, "height": item.get("height") if isinstance(item.get("height"), (int,float)) else None, "tags": [str(t)[:60] for t in item.get("tags", [])[:8] if isinstance(t, str)], "backlinks": [{"url": str(link.get("url", ""))[:1000], "crawlDate": str(link.get("crawl_date", ""))[:40]} for link in backlinks[:5] if isinstance(link, dict)]})
    return {"matches": matches, "total": max(0, int(result.get("total_results", len(matches)))), "provider": "TinEye", "disclosure": "The image URL and TinEye API key were sent to api.tineye.com. API searches may consume paid credits; EL gaze did not save the key."}


def submit_urlscan(target_url, api_key, visibility):
    target = validate_archive_target(target_url)
    if not isinstance(api_key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{16,160}", api_key):
        raise ValueError("Enter a valid URLScan API key. EL gaze will not save it.")
    if visibility not in ("private", "unlisted", "public"):
        raise ValueError("Choose private, unlisted, or public visibility.")
    payload = json.dumps({"url": target, "visibility": visibility}).encode("utf-8")
    request = urllib.request.Request("https://urlscan.io/api/v1/scan/", data=payload, headers={"Content-Type":"application/json", "api-key":api_key, "User-Agent":"EL-gaze-urlscan/1.0", "Accept":"application/json"}, method="POST")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), DenyRedirects())
    try:
        with opener.open(request, timeout=30) as response:
            body = response.read(512 * 1024 + 1)
    except (OSError, urllib.error.URLError, TimeoutError, http.client.HTTPException) as exc:
        raise RuntimeError("URLScan submission failed. Check the API key, provider quota, or network.") from exc
    if len(body) > 512 * 1024:
        raise RuntimeError("URLScan response exceeded the size limit.")
    data = json.loads(body.decode("utf-8"))
    uuid = data.get("uuid", "") if isinstance(data, dict) else ""
    if not isinstance(uuid, str) or not re.fullmatch(r"[0-9a-fA-F-]{20,50}", uuid):
        raise RuntimeError("URLScan returned an invalid scan identifier.")
    return {"uuid": uuid, "visibility": str(data.get("visibility", visibility))[:16], "url": target, "resultUrl": f"https://urlscan.io/result/{uuid}/", "provider": "URLScan.io", "disclosure": f"The URL and scan content were sent to URLScan.io with {visibility} visibility. The API key was not stored."}


def get_urlscan_result(uuid, api_key):
    if not isinstance(uuid, str) or not re.fullmatch(r"[0-9a-fA-F-]{20,50}", uuid):
        raise ValueError("Enter a valid URLScan scan ID.")
    if not isinstance(api_key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{16,160}", api_key):
        raise ValueError("Enter a valid URLScan API key.")
    request = urllib.request.Request(f"https://urlscan.io/api/v1/result/{uuid}/", headers={"api-key":api_key, "User-Agent":"EL-gaze-urlscan/1.0", "Accept":"application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), DenyRedirects())
    try:
        with opener.open(request, timeout=25) as response:
            body = response.read(2 * 1024 * 1024 + 1)
    except (OSError, urllib.error.URLError, TimeoutError, http.client.HTTPException) as exc:
        raise RuntimeError("URLScan result is not ready or could not be retrieved. Wait briefly and retry.") from exc
    if len(body) > 2 * 1024 * 1024:
        raise RuntimeError("URLScan result exceeded the size limit.")
    data = json.loads(body.decode("utf-8"))
    if not isinstance(data, dict):
        raise RuntimeError("URLScan returned invalid result data.")
    page = data.get("page") if isinstance(data.get("page"), dict) else {}
    task = data.get("task") if isinstance(data.get("task"), dict) else {}
    verdicts = data.get("verdicts") if isinstance(data.get("verdicts"), dict) else {}
    overall = verdicts.get("overall") if isinstance(verdicts.get("overall"), dict) else {}
    return {"uuid": uuid, "page": {key: str(page.get(key, ""))[:240] for key in ("url", "domain", "ip", "country", "server", "title")}, "task": {key: str(task.get(key, ""))[:240] for key in ("time", "visibility", "source")}, "verdict": {key: overall.get(key) for key in ("malicious", "score", "categories") if key in overall}, "resultUrl": f"https://urlscan.io/result/{uuid}/", "provider": "URLScan.io", "disclosure": "Result metadata was retrieved from URLScan.io; scan visibility is controlled by URLScan and the submitting account."}


def query_wigle(latitude, longitude, radius_km, username, api_key):
    """Search WiGLE's contributed network index within a bounded area using user-provided credentials."""
    try:
        lat, lon, radius = float(latitude), float(longitude), float(radius_km)
    except (TypeError, ValueError) as exc:
        raise ValueError("Enter valid coordinates and search radius.") from exc
    if not (-90 <= lat <= 90 and -180 <= lon <= 180 and 0.1 <= radius <= 5):
        raise ValueError("Coordinates are out of range; radius must be 0.1–5 km.")
    if not isinstance(username, str) or not re.fullmatch(r"[A-Za-z0-9_.@-]{3,80}", username):
        raise ValueError("Enter a valid WiGLE username.")
    if not isinstance(api_key, str) or not re.fullmatch(r"[A-Za-z0-9_=-]{16,160}", api_key):
        raise ValueError("Enter a valid WiGLE API key. EL gaze will not save it.")
    delta_lat = radius / 111.32
    cos_lat = max(0.01, abs(math.cos(math.radians(lat))))
    delta_lon = min(180, radius / (111.32 * cos_lat))
    params = urllib.parse.urlencode({"latrange1": lat-delta_lat, "latrange2": lat+delta_lat, "longrange1": lon-delta_lon, "longrange2": lon+delta_lon, "resultsPerPage": "100", "onlymine": "false", "freenet": "false", "paynet": "false"})
    token = base64.b64encode(f"{username}:{api_key}".encode()).decode("ascii")
    request = urllib.request.Request("https://api.wigle.net/api/v2/network/search?" + params, headers={"Authorization": "Basic " + token, "User-Agent":"EL-gaze-wigle/1.0", "Accept":"application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), DenyRedirects())
    try:
        with opener.open(request, timeout=25) as response:
            payload = response.read(2 * 1024 * 1024 + 1)
    except (OSError, urllib.error.URLError, TimeoutError, http.client.HTTPException) as exc:
        raise RuntimeError("WiGLE request failed. Check credentials, network access, and provider quota.") from exc
    if len(payload) > 2 * 1024 * 1024:
        raise RuntimeError("WiGLE response exceeded the size limit.")
    data = json.loads(payload.decode("utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("results", []), list):
        raise RuntimeError("WiGLE returned invalid data.")
    results = []
    for item in data.get("results", [])[:100]:
        if not isinstance(item, dict):
            continue
        results.append({"ssid": str(item.get("ssid", ""))[:100], "networkId": str(item.get("netid", ""))[:32], "latitude": item.get("trilat") if isinstance(item.get("trilat"), (int, float)) else None, "longitude": item.get("trilong") if isinstance(item.get("trilong"), (int, float)) else None, "encryption": str(item.get("encryption", ""))[:40], "channel": item.get("channel") if isinstance(item.get("channel"), (int, float)) else None, "lastUpdated": str(item.get("lastupdt", ""))[:40]})
    return {"results": results, "count": len(results), "provider": "WiGLE", "disclosure": "The search area and WiGLE username/API key were sent to api.wigle.net over HTTPS. EL gaze did not save the key."}


def _asset_monitor_path():
    return Path.home() / ".local" / "share" / "el-gaze" / "asset-monitor.json"


def _normalize_monitor_target(value):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 253 or any(ord(ch) < 33 for ch in value):
        raise ValueError("Enter one IP address or fully qualified domain name.")
    value = value.strip()
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        try:
            host = value.encode("idna").decode("ascii").lower().rstrip(".")
        except UnicodeError as exc:
            raise ValueError("Enter a valid IP address or domain name.") from exc
        labels = host.split(".")
        if len(labels) < 2 or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels):
            raise ValueError("Use a fully qualified domain name; single-label and local names are not accepted.")
        if host == "localhost" or host.endswith((".localhost", ".local", ".internal", ".lan", ".home.arpa")):
            raise ValueError("For LAN monitoring, enter the device's private IP address instead of a local hostname.")
        return host
    if address.is_loopback or address.is_link_local or address.is_multicast or address.is_reserved or address.is_unspecified:
        raise ValueError("Loopback, link-local, multicast, reserved, and unspecified IPs are not allowed.")
    private_v4 = tuple(ipaddress.ip_network(block) for block in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
    private_v6 = ipaddress.ip_network("fc00::/7")
    allowed_private = (address.version == 4 and any(address in block for block in private_v4)) or (address.version == 6 and address in private_v6)
    if not address.is_global and not allowed_private:
        raise ValueError("Only public IPs or RFC1918/ULA private LAN IPs can be monitored.")
    return str(address)


def _normalize_monitor_ports(ports):
    if not isinstance(ports, list) or not 1 <= len(ports) <= ASSET_MONITOR_MAX_PORTS:
        raise ValueError(f"Choose 1 to {ASSET_MONITOR_MAX_PORTS} individual ports; port ranges are not accepted.")
    normalized = []
    for port in ports:
        if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
            raise ValueError("Each port must be an integer from 1 to 65535.")
        if port not in normalized:
            normalized.append(port)
    if len(normalized) > ASSET_MONITOR_MAX_PORTS:
        raise ValueError(f"Choose at most {ASSET_MONITOR_MAX_PORTS} individual ports.")
    return normalized


def _load_asset_monitor():
    path = _asset_monitor_path()
    if not path.exists():
        return []
    if path.is_symlink() or path.stat().st_size > 512 * 1024:
        raise RuntimeError("The local asset-monitor file is unsafe or exceeds its size limit.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Could not read the local asset-monitor file.") from exc
    assets = data.get("assets") if isinstance(data, dict) else None
    if not isinstance(assets, list) or len(assets) > ASSET_MONITOR_MAX_ASSETS:
        raise RuntimeError("The local asset-monitor file has an invalid asset list.")
    return assets


def _save_asset_monitor(assets):
    path = _asset_monitor_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        path.parent.chmod(0o700)
    except OSError:
        pass
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, prefix=".asset-monitor-", delete=False) as handle:
            temp_path = Path(handle.name)
            os.chmod(temp_path, 0o600)
            json.dump({"version": 1, "assets": assets}, handle, ensure_ascii=True)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
        try:
            path.chmod(0o600)
        except OSError:
            pass
    except OSError as exc:
        if temp_path:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass
        raise RuntimeError("Could not save local asset-monitor data.") from exc


def list_monitored_assets():
    with _asset_monitor_lock:
        return _load_asset_monitor()


def add_monitored_asset(target, ports, authorized):
    if authorized is not True:
        raise ValueError("Confirm that you own or are authorized to monitor this exact asset.")
    target = _normalize_monitor_target(target)
    ports = _normalize_monitor_ports(ports)
    with _asset_monitor_lock:
        assets = _load_asset_monitor()
        if len(assets) >= ASSET_MONITOR_MAX_ASSETS:
            raise ValueError(f"EL gaze stores at most {ASSET_MONITOR_MAX_ASSETS} monitored assets.")
        if any(item.get("target") == target for item in assets if isinstance(item, dict)):
            raise ValueError("That asset is already in your local monitor list.")
        asset = {"id": uuid.uuid4().hex, "target": target, "ports": ports, "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "lastCheck": None}
        assets.append(asset)
        _save_asset_monitor(assets)
        return asset


def remove_monitored_asset(asset_id):
    if not isinstance(asset_id, str) or not re.fullmatch(r"[a-f0-9]{32}", asset_id):
        raise ValueError("Invalid monitored-asset ID.")
    with _asset_monitor_lock:
        assets = _load_asset_monitor()
        remaining = [item for item in assets if isinstance(item, dict) and item.get("id") != asset_id]
        if len(remaining) == len(assets):
            raise ValueError("Monitored asset not found.")
        _save_asset_monitor(remaining)
        return {"removed": asset_id}


def _resolve_monitor_target(target):
    try:
        address = ipaddress.ip_address(target)
        return [str(address)]
    except ValueError:
        pass
    try:
        records = socket.getaddrinfo(target, None, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise RuntimeError("The domain could not be resolved right now.") from exc
    addresses = list(dict.fromkeys(record[4][0] for record in records))[:4]
    if not addresses:
        raise RuntimeError("The domain has no reachable address.")
    for value in addresses:
        address = ipaddress.ip_address(value)
        if not address.is_global:
            raise RuntimeError("The domain resolved to a private or non-public address; use a private IP directly for LAN monitoring.")
    return addresses[:1]


def _probe_monitored_port(host, address, port):
    start = time.monotonic()
    result = {"port": port, "state": "closed_or_unreachable", "latencyMs": None}
    try:
        raw = socket.create_connection((address, port), timeout=ASSET_MONITOR_TIMEOUT)
    except (OSError, TimeoutError):
        return result
    result["state"] = "open"
    result["latencyMs"] = round((time.monotonic() - start) * 1000)
    if port not in (80, 443):
        return result
    stream = raw
    try:
        if port == 443:
            context = ssl.create_default_context()
            stream = context.wrap_socket(raw, server_hostname=host)
            cert = stream.getpeercert()
            not_after = cert.get("notAfter") if isinstance(cert, dict) else None
            if not_after:
                expiry = datetime.fromtimestamp(ssl.cert_time_to_seconds(not_after), timezone.utc)
                result["certificateExpires"] = expiry.isoformat(timespec="seconds")
                result["certificateDaysRemaining"] = (expiry.date() - datetime.now(timezone.utc).date()).days
            result["tls"] = "valid"
        stream.settimeout(ASSET_MONITOR_TIMEOUT)
        host_header = host if not (":" in host and not host.startswith("[")) else f"[{host}]"
        stream.sendall(f"HEAD / HTTP/1.0\r\nHost: {host_header}\r\nConnection: close\r\n\r\n".encode("ascii", errors="strict"))
        line = stream.makefile("rb").readline(256).decode("ascii", errors="replace").strip()
        match = re.match(r"^HTTP/\d(?:\.\d)?\s+(\d{3})\b", line)
        if match:
            result["httpStatus"] = int(match.group(1))
    except ssl.SSLCertVerificationError:
        result["tls"] = "certificate_untrusted"
    except (ssl.SSLError, OSError, TimeoutError, UnicodeError, ValueError):
        if port == 443:
            result["tls"] = "failed"
    finally:
        try:
            stream.close()
        except OSError:
            pass
        if stream is not raw:
            try:
                raw.close()
            except OSError:
                pass
    return result


def check_monitored_asset(asset_id):
    if not isinstance(asset_id, str) or not re.fullmatch(r"[a-f0-9]{32}", asset_id):
        raise ValueError("Invalid monitored-asset ID.")
    with _asset_monitor_lock:
        assets = _load_asset_monitor()
        index = next((i for i, item in enumerate(assets) if isinstance(item, dict) and item.get("id") == asset_id), None)
        if index is None:
            raise ValueError("Monitored asset not found.")
        asset = dict(assets[index])
    target = _normalize_monitor_target(asset.get("target"))
    ports = _normalize_monitor_ports(asset.get("ports"))
    try:
        addresses = _resolve_monitor_target(target)
        results = [_probe_monitored_port(target, addresses[0], port) for port in ports]
        reachable = any(item["state"] == "open" for item in results)
        checked = {"checkedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "status": "reachable" if reachable else "unreachable", "ports": results}
    except RuntimeError as exc:
        checked = {"checkedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "status": "error", "error": str(exc), "ports": []}
    with _asset_monitor_lock:
        assets = _load_asset_monitor()
        for item in assets:
            if isinstance(item, dict) and item.get("id") == asset_id:
                item["lastCheck"] = checked
                break
        _save_asset_monitor(assets)
    return {"id": asset_id, "target": target, "lastCheck": checked}


def run_asset_monitor_cycle():
    results = []
    for asset in list_monitored_assets():
        if isinstance(asset, dict) and isinstance(asset.get("id"), str):
            try:
                results.append(check_monitored_asset(asset["id"]))
            except (ValueError, RuntimeError) as exc:
                results.append({"id": asset["id"], "target": asset.get("target", ""), "error": str(exc)})
    return results


def _asset_monitor_scheduler():
    while True:
        time.sleep(ASSET_MONITOR_INTERVAL)
        try:
            run_asset_monitor_cycle()
        except Exception as exc:
            print("EL gaze asset-monitor cycle failed: " + type(exc).__name__)


def lookup_censys_host(host_id, personal_access_token):
    """Look up one known public IP in Censys; never initiate a scan."""
    global _last_censys
    if not isinstance(host_id, str) or len(host_id) > 64:
        raise ValueError("Enter a public IP address to look up.")
    try:
        address = ipaddress.ip_address(host_id.strip())
    except ValueError as exc:
        raise ValueError("Censys Free host lookup requires a valid IP address.") from exc
    if not address.is_global:
        raise ValueError("Only public IP addresses can be looked up in Censys.")
    host_id = str(address)
    if not isinstance(personal_access_token, str) or not CENSYS_PAT_RE.fullmatch(personal_access_token):
        raise ValueError("Enter a valid Censys personal access token. EL gaze does not save it.")
    with _censys_lock:
        wait = 1.0 - (time.monotonic() - _last_censys)
        if wait > 0:
            time.sleep(wait)
        path = urllib.parse.quote(host_id, safe=".:")
        request = urllib.request.Request(
            f"https://api.platform.censys.io/v3/global/asset/host/{path}",
            headers={
                "Authorization": "Bearer " + personal_access_token,
                "Accept": "application/vnd.censys.api.v3.host.v1+json",
                "User-Agent": "EL-gaze-censys-lookup/1.0",
            },
        )
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), DenyRedirects())
        try:
            with opener.open(request, timeout=20) as response:
                payload = response.read(2 * 1024 * 1024 + 1)
            _last_censys = time.monotonic()
        except (OSError, urllib.error.URLError, TimeoutError, http.client.HTTPException) as exc:
            raise RuntimeError("Censys lookup failed. Check the token, host record, connection, or free-tier allowance.") from exc
    if len(payload) > 2 * 1024 * 1024:
        raise RuntimeError("Censys response exceeded the size limit.")
    try:
        data = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Censys returned invalid JSON.") from exc
    if not isinstance(data, dict):
        raise RuntimeError("Censys returned an invalid host record.")
    record = data.get("result", data)
    if not isinstance(record, dict):
        raise RuntimeError("Censys returned an invalid host record.")
    return {
        "ip": host_id,
        "record": record,
        "provider": "Censys",
        "disclosure": "The public IP and Censys personal access token were sent over HTTPS to api.platform.censys.io. EL gaze did not save the token. Censys Free usage quotas apply.",
    }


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
        # Never log prompts, provider keys, or search terms carried in query strings.
        message = fmt % args
        message = re.sub(r"(\"(?:GET|POST) )[^? ]+\?[^ ]+", r"\1[query omitted]", message)
        print("EL gaze local service: " + message)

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
        if self.path == "/api/assistant/models/pull-status":
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}":
                return self._json(403, {"error": "Request origin rejected"})
            return self._json(200, local_model_pull_status())
        if self.path == "/api/system/proxy/status":
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}":
                return self._json(403, {"error": "Request origin rejected"})
            return self._json(200, proxy_status())
        if self.path == "/api/system/network/status":
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}":
                return self._json(403, {"error": "Request origin rejected"})
            nmcli = shutil.which("nmcli")
            if not nmcli:
                return self._json(200, {"available": False, "error": "NetworkManager command-line tools are not installed."})
            try:
                result = subprocess.run([nmcli, "-t", "-f", "TYPE,DEVICE", "connection", "show", "--active"], capture_output=True, text=True, timeout=3, check=False)
                if result.returncode != 0:
                    return self._json(200, {"available": False, "error": "Could not read active NetworkManager connections."})
                active = []
                for line in result.stdout.splitlines()[:40]:
                    fields = line.split(":", 1)
                    if fields and fields[0].strip():
                        active.append({"type": fields[0][:64], "device": fields[1][:64] if len(fields) > 1 else ""})
                return self._json(200, {"available": True, "activeConnections": active, "manager": "NetworkManager"})
            except (OSError, subprocess.TimeoutExpired):
                return self._json(200, {"available": False, "error": "NetworkManager status check failed."})
        if self.path == "/api/voice/profile/status":
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}":
                return self._json(403, {"error": "Request origin rejected"})
            return self._json(200, voice_profile_status())
        if self.path == "/api/apps/masterpeon/status":
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}":
                return self._json(403, {"error": "Request origin rejected"})
            return self._json(200, masterpeon_status())
        if self.path == "/api/apps/installed":
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}":
                return self._json(403, {"error": "Request origin rejected"})
            return self._json(200, {"apps": list_installed_desktop_apps(), "source": "local desktop entries"})
        if self.path == "/api/apps/open-openultron/status":
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}":
                return self._json(403, {"error": "Request origin rejected"})
            return self._json(200, openultron_status())
        if self.path == "/api/assistant/status":
            models = ollama_get_tags()
            return self._json(200, {"available": models is not None, "models": models or [], "localOnly": True})
        if self.path.startswith("/api/apps/flatpak/search?"):
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}" or self.headers.get("X-EL-Consent") != "user-confirmed":
                return self._json(403, {"error": "Confirm that the app search query will be sent to Flathub."})
            params = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            query = params.get("query", [""])[0]
            try:
                return self._json(200, {"results": search_flathub(query), "provider": "Flathub", "disclosure": "The app search term was sent to Flathub. No EL gaze account is required."})
            except ValueError as exc:
                return self._json(400, {"error": str(exc)})
            except RuntimeError as exc:
                return self._json(502, {"error": str(exc)})
        if self.path.startswith("/api/research/adsb?"):
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}" or self.headers.get("X-EL-Consent") != "user-confirmed":
                return self._json(403, {"error": "Confirm disclosure of the coordinates and radius to ADSB.lol."})
            params = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            try:
                result = query_adsb(params.get("lat", [""])[0], params.get("lon", [""])[0], params.get("radius", [25])[0])
                return self._json(200, result)
            except ValueError as exc:
                return self._json(400, {"error": str(exc)})
            except (RuntimeError, json.JSONDecodeError) as exc:
                return self._json(502, {"error": str(exc)})
        if self.path.startswith("/api/research/overpass?"):
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}" or self.headers.get("X-EL-Consent") != "user-confirmed":
                return self._json(403, {"error": "Confirm disclosure of the feature and location terms to OpenStreetMap providers."})
            params = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            try:
                result = query_overpass(params.get("term", [""])[0], params.get("location", [""])[0], params.get("radius", [2000])[0])
                return self._json(200, result)
            except ValueError as exc:
                return self._json(400, {"error": str(exc)})
            except (RuntimeError, json.JSONDecodeError) as exc:
                return self._json(502, {"error": str(exc)})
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
        if self.path == "/api/monitor/assets":
            if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}":
                return self._json(403, {"error": "Request origin rejected"})
            try:
                return self._json(200, {"assets": list_monitored_assets(), "intervalSeconds": ASSET_MONITOR_INTERVAL, "storage": "local-user-only"})
            except RuntimeError as exc:
                return self._json(500, {"error": str(exc)})
        super().do_GET()

    def do_POST(self):
        if self.path not in ("/api/assistant/chat", "/api/assistant/models/pull", "/api/system/proxy/configure", "/api/system/proxy/clear", "/api/research/censys", "/api/monitor/assets/add", "/api/monitor/assets/remove", "/api/monitor/assets/check", "/api/monitor/assets/check-all", "/api/research/wigle", "/api/research/urlscan/submit", "/api/research/urlscan/result", "/api/research/tineye", "/api/research/grayhat", "/api/research/overpass/ql", "/api/apps/flatpak/install", "/api/apps/open-chrome", "/api/apps/open-openultron", "/api/apps/launch", "/api/apps/masterpeon/start", "/api/apps/masterpeon/stop", "/api/apps/open-jarvis", "/api/apps/open-javis", "/api/voice/profile/enroll", "/api/voice/profile/verify", "/api/voice/profile/delete"):
            return self._json(404, {"error": "Not found"})
        if self.headers.get("Origin") != ORIGIN or self.headers.get("Host") != f"{HOST}:{PORT}":
            return self._json(403, {"error": "Request origin rejected"})
        if self.path == "/api/assistant/models/pull" and self.headers.get("X-EL-Consent") != "user-confirmed":
            return self._json(403, {"error": "Confirm downloading the model to this device from the Ollama model registry."})
        if self.path in ("/api/system/proxy/configure", "/api/system/proxy/clear") and self.headers.get("X-EL-Consent") != "user-confirmed":
            return self._json(403, {"error": "Confirm saving a per-user proxy setting on this device."})
        if self.path in ("/api/apps/masterpeon/start", "/api/apps/masterpeon/stop",  "/api/apps/open-jarvis", "/api/apps/open-javis", "/api/voice/profile/enroll", "/api/voice/profile/verify", "/api/voice/profile/delete") and self.headers.get("X-EL-Consent") != "user-confirmed":
            return self._json(403, {"error": "Confirm this local MasterPeon service action."})
        if self.path == "/api/research/overpass/ql" and self.headers.get("X-EL-Consent") != "user-confirmed":
            return self._json(403, {"error": "Confirm sending this Overpass QL query to the official Overpass API."})
        if self.path == "/api/research/censys" and self.headers.get("X-EL-Consent") != "user-confirmed":
            return self._json(403, {"error": "Confirm sending the IP address and Censys personal access token to Censys."})
        if self.path.startswith("/api/monitor/assets/") and self.headers.get("X-EL-Consent") != "user-confirmed":
            return self._json(403, {"error": "Confirm this local authorized-asset monitor action."})
        if self.path == "/api/research/wigle" and self.headers.get("X-EL-Consent") != "user-confirmed":
            return self._json(403, {"error": "Confirm that the search area and WiGLE credentials will be sent to WiGLE."})
        if self.path in ("/api/research/urlscan/submit", "/api/research/urlscan/result") and self.headers.get("X-EL-Consent") != "user-confirmed":
            return self._json(403, {"error": "Confirm the URLScan.io disclosure before sending the URL or retrieving scan data."})
        if self.path == "/api/research/tineye" and self.headers.get("X-EL-Consent") != "user-confirmed":
            return self._json(403, {"error": "Confirm the image URL and API key disclosure, including possible paid API usage, to TinEye."})
        if self.path == "/api/research/grayhat" and self.headers.get("X-EL-Consent") != "user-confirmed":
            return self._json(403, {"error": "Confirm sending the scoped bucket search and API key to GrayHatWarfare."})
        if self.path == "/api/apps/flatpak/install" and self.headers.get("X-EL-Consent") != "user-confirmed":
            return self._json(403, {"error": "Confirm per-user Flatpak installation from Flathub."})
        if self.path == "/api/apps/open-chrome":
            if not (shutil.which("google-chrome-stable") or shutil.which("google-chrome")):
                return self._json(409, {"error": "Google Chrome is not installed. Run `el-gaze setup install google-chrome` from EL Terminal."})
            code = launch_chrome()
            return self._json(200 if code == 0 else 502, {"opened": code == 0, "error": "Could not start Chrome." if code else ""})
        if self.path == "/api/apps/open-openultron":
            try:
                return self._json(200, start_openultron())
            except RuntimeError as exc:
                return self._json(409, {"error": str(exc)})
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._json(400, {"error": "Invalid content length"})
        voice_endpoint = self.path in ("/api/voice/profile/enroll", "/api/voice/profile/verify", "/api/voice/profile/delete")
        proxy_endpoint = self.path in ("/api/system/proxy/configure", "/api/system/proxy/clear")
        if size < 1 or size > (2_000_000 if voice_endpoint else MAX_BODY):
            return self._json(413, {"error": "Request is empty or exceeds its local size limit"})
        if self.path == "/api/assistant/models/pull":
            try:
                data=json.loads(self.rfile.read(size))
                if not isinstance(data,dict):
                    raise ValueError("Invalid model download request.")
                result=start_local_model_pull(data.get("model"))
                return self._json(202 if result.get("started") else 200,result)
            except ValueError as exc:
                return self._json(400,{"error":str(exc)})
            except RuntimeError as exc:
                return self._json(409,{"error":str(exc)})
            except OSError as exc:
                return self._json(500,{"error":f"Could not start the local model download: {exc}"})
        if proxy_endpoint:
            try:
                data=json.loads(self.rfile.read(size))
                if not isinstance(data,dict):
                    raise ValueError("Invalid proxy settings request.")
                result=clear_proxy() if self.path.endswith("/clear") else configure_proxy(data.get("httpProxy",""),data.get("httpsProxy",""),data.get("allProxy",""),data.get("noProxy",""))
                return self._json(200,result)
            except (ValueError,TypeError,json.JSONDecodeError) as exc:
                return self._json(400,{"error":str(exc) or "Invalid proxy settings."})
            except (OSError,RuntimeError) as exc:
                return self._json(500,{"error":str(exc)})
        if voice_endpoint:
            payload = self.rfile.read(size)
            try:
                if self.path == "/api/voice/profile/delete":
                    return self._json(200, {"deleted": delete_voice_profile()})
                if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "audio/wav":
                    raise ValueError("Send a WAV sample recorded in the browser.")
                result = enroll_voice_profile(payload) if self.path.endswith("/enroll") else verify_voice_profile(payload)
                return self._json(200, result)
            except ValueError as exc:
                return self._json(400, {"error": str(exc)})
            except RuntimeError as exc:
                return self._json(409, {"error": str(exc)})
            except Exception as exc:
                return self._json(502, {"error": f"Local speaker model failed: {exc}"})
        if self.path == "/api/research/overpass/ql":
            try:
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError("Invalid Overpass request.")
                result = query_overpass_ql(data.get("query"))
                return self._json(200, result)
            except ValueError as exc:
                return self._json(400, {"error": str(exc)})
            except (RuntimeError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                return self._json(502, {"error": str(exc)})
        if self.path == "/api/apps/open-javis":
            try:
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict) or data.get("confirmed") is not True:
                    raise ValueError("Confirm opening the local Javis dashboard.")
                return self._json(202, start_javis_dashboard())
            except (ValueError, json.JSONDecodeError) as exc:
                return self._json(400, {"error": str(exc)})
            except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
                return self._json(409, {"error": str(exc)})
        if self.path == "/api/apps/open-jarvis":
            try:
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict) or data.get("confirmed") is not True:
                    raise ValueError("Confirm the requested Jarvis launch in EL gaze.")
                language = data.get("language", "en")
                text_mode = data.get("textMode") is True
                if not text_mode and data.get("voiceConsent") is not True:
                    raise ValueError("Voice mode requires explicit microphone and Google Web Speech consent.")
                return self._json(202, start_jarvis_terminal(language, text_mode, not text_mode and data.get("voiceConsent") is True))
            except (ValueError, json.JSONDecodeError) as exc:
                return self._json(400, {"error": str(exc)})
            except RuntimeError as exc:
                return self._json(409, {"error": str(exc)})
        if self.path == "/api/apps/masterpeon/start":
            try:
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict) or data.get("confirmed") is not True:
                    raise ValueError("Confirm local MasterPeon startup in EL gaze first.")
                return self._json(202, start_masterpeon())
            except (ValueError, json.JSONDecodeError) as exc:
                return self._json(400, {"error": str(exc)})
            except (OSError, RuntimeError) as exc:
                return self._json(409, {"error": str(exc)})
        if self.path == "/api/apps/masterpeon/stop":
            try:
                json.loads(self.rfile.read(size))
                return self._json(200, stop_masterpeon())
            except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
                return self._json(502, {"error": str(exc)})
        if self.path == "/api/apps/launch":
            try:
                data = json.loads(self.rfile.read(size))
                app_id = data.get("appId") if isinstance(data, dict) else None
                launch_desktop_app(app_id)
                return self._json(200, {"launched": app_id})
            except ValueError as exc:
                return self._json(404, {"error": str(exc)})
            except RuntimeError as exc:
                return self._json(409, {"error": str(exc)})
            except json.JSONDecodeError:
                return self._json(400, {"error": "Invalid launch request."})
        if self.path == "/api/apps/flatpak/install":
            try:
                data = json.loads(self.rfile.read(size))
                app_id = data.get("appId") if isinstance(data, dict) else ""
                if not isinstance(app_id, str) or not FLATPAK_ID_RE.fullmatch(app_id):
                    raise ValueError("Invalid Flatpak application ID")
                code = install_flatpak_app(app_id, confirmed=True)
                if code:
                    return self._json(502, {"error": "Flatpak install failed or was cancelled. Check the local App Center/terminal output."})
                return self._json(200, {"installed": app_id, "scope": "per-user", "provider": "Flathub"})
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                return self._json(400, {"error": str(exc) or "Invalid app install request"})
            except (OSError, subprocess.TimeoutExpired) as exc:
                return self._json(502, {"error": f"Flatpak install failed: {exc}"})
        if self.path == "/api/research/grayhat":
            try:
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict) or data.get("authorized") is not True:
                    raise ValueError("Confirm that this bucket belongs to you or is in your authorized assessment scope.")
                result = query_grayhatware(data.get("bucket"), data.get("keywords"), data.get("apiKey"))
                return self._json(200, result)
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                return self._json(400, {"error": str(exc) or "Invalid GrayHatWarfare request"})
            except (RuntimeError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                return self._json(502, {"error": str(exc)})
        if self.path == "/api/research/tineye":
            try:
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError
                result = query_tineye(data.get("imageUrl"), data.get("apiKey"))
                return self._json(200, result)
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                return self._json(400, {"error": str(exc) or "Invalid TinEye request"})
            except (RuntimeError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                return self._json(502, {"error": str(exc)})
        if self.path in ("/api/research/urlscan/submit", "/api/research/urlscan/result"):
            try:
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError
                if self.path.endswith("/submit"):
                    result = submit_urlscan(data.get("url"), data.get("apiKey"), data.get("visibility"))
                else:
                    result = get_urlscan_result(data.get("uuid"), data.get("apiKey"))
                return self._json(200, result)
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                return self._json(400, {"error": str(exc) or "Invalid URLScan request"})
            except (RuntimeError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                return self._json(502, {"error": str(exc)})
        if self.path == "/api/research/wigle":
            try:
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError
                result = query_wigle(data.get("latitude"), data.get("longitude"), data.get("radiusKm"), data.get("username"), data.get("apiKey"))
                return self._json(200, result)
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                return self._json(400, {"error": str(exc) or "Invalid WiGLE request"})
            except (RuntimeError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                return self._json(502, {"error": str(exc)})
        if self.path.startswith("/api/monitor/assets/"):
            try:
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError("Invalid asset-monitor request.")
                if self.path == "/api/monitor/assets/add":
                    asset = add_monitored_asset(data.get("target"), data.get("ports"), data.get("authorized"))
                    return self._json(201, {"asset": asset})
                if self.path == "/api/monitor/assets/remove":
                    return self._json(200, remove_monitored_asset(data.get("assetId")))
                if self.path == "/api/monitor/assets/check":
                    return self._json(200, check_monitored_asset(data.get("assetId")))
                if self.path == "/api/monitor/assets/check-all":
                    return self._json(200, {"results": run_asset_monitor_cycle()})
                return self._json(404, {"error": "Not found"})
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                return self._json(400, {"error": str(exc) or "Invalid asset-monitor request"})
            except (RuntimeError, OSError, TimeoutError) as exc:
                return self._json(502, {"error": str(exc)})
        if self.path == "/api/research/censys":
            try:
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError
                result = lookup_censys_host(data.get("host"), data.get("personalAccessToken"))
                return self._json(200, result)
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                return self._json(400, {"error": str(exc) or "Invalid Censys host lookup"})
            except (RuntimeError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                return self._json(502, {"error": str(exc)})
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
    threading.Thread(target=_asset_monitor_scheduler, name="el-gaze-asset-monitor", daemon=True).start()
    print(f"EL gaze local service listening only on {HOST}:{PORT}")
    server.serve_forever()

if __name__ == "__main__":
    main()
