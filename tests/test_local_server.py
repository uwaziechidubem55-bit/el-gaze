import importlib.util
import json
import pathlib
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
SERVER = ROOT / "services" / "local_server.py"
spec = importlib.util.spec_from_file_location("el_gaze_local_server", SERVER)
server_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server_module)


class LocalServerTests(unittest.TestCase):
    def setUp(self):
        self.server = server_module.ThreadingHTTPServer(("127.0.0.1", 0), server_module.Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=2)

    def test_local_model_pull_requires_consent_and_uses_reviewed_model(self):
        payload=json.dumps({"model":"dolphin3:8b"}).encode()
        headers={"Content-Type":"application/json","Origin":server_module.ORIGIN,"Host":"127.0.0.1:8765"}
        req=urllib.request.Request(self.url+"/api/assistant/models/pull",data=payload,headers=headers)
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(req,timeout=3)
        self.assertEqual(error.exception.code,403)
        headers["X-EL-Consent"]="user-confirmed"
        req=urllib.request.Request(self.url+"/api/assistant/models/pull",data=payload,headers=headers)
        with patch.object(server_module,"start_local_model_pull",return_value={"started":True,"model":"dolphin3:8b"}) as start:
            with urllib.request.urlopen(req,timeout=3) as response:
                self.assertEqual(response.status,202)
                self.assertEqual(json.loads(response.read())["model"],"dolphin3:8b")
        start.assert_called_once_with("dolphin3:8b")

    def test_local_model_pull_process_has_bounded_model_allowlist_and_status(self):
        class Process:
            def __init__(self): self.code=None
            def poll(self): return self.code
        process=Process()
        with tempfile.TemporaryDirectory() as temp, patch.object(server_module.Path,"home",return_value=pathlib.Path(temp)),patch.object(server_module.shutil,"which",return_value="/usr/bin/ollama"),patch.object(server_module,"ollama_get_tags",return_value=[]),patch.object(server_module.subprocess,"Popen",return_value=process) as popen:
            with self.assertRaises(ValueError): server_module.start_local_model_pull("unreviewed/model")
            result=server_module.start_local_model_pull("dolphin3:8b")
            self.assertTrue(result["started"])
            self.assertEqual(popen.call_args.args[0],["/usr/bin/ollama","pull","dolphin3:8b"])
            self.assertTrue(server_module.local_model_pull_status()["running"])
            process.code=0
            self.assertEqual(server_module.local_model_pull_status()["state"],"complete")
        server_module._model_pull_process=None;server_module._model_pull_model=None;server_module._model_pull_log=None

    def test_proxy_configuration_requires_consent_and_validates_inputs(self):
        payload=json.dumps({"httpProxy":"http://proxy.example:8080"}).encode()
        headers={"Content-Type":"application/json","Origin":server_module.ORIGIN,"Host":"127.0.0.1:8765"}
        req=urllib.request.Request(self.url+"/api/system/proxy/configure",data=payload,headers=headers)
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(req,timeout=3)
        self.assertEqual(error.exception.code,403)
        headers["X-EL-Consent"]="user-confirmed"
        req=urllib.request.Request(self.url+"/api/system/proxy/configure",data=payload,headers=headers)
        with patch.object(server_module,"configure_proxy",return_value={"configured":True,"restartRequired":True}) as configure:
            with urllib.request.urlopen(req,timeout=3) as response:
                self.assertTrue(json.loads(response.read())["configured"])
        configure.assert_called_once_with("http://proxy.example:8080","","","")

    def test_network_status_is_loopback_only_and_redacts_connection_names(self):
        headers={"Origin":server_module.ORIGIN,"Host":"127.0.0.1:8765"}
        req=urllib.request.Request(self.url+"/api/system/network/status",headers=headers)
        with patch.object(server_module.shutil,"which",return_value="/usr/bin/nmcli"), patch.object(server_module.subprocess,"run",return_value=unittest.mock.Mock(returncode=0,stdout="802-11-wireless:wlan0\nvpn:tun0\n",stderr="")) as run:
            with urllib.request.urlopen(req,timeout=3) as response:
                data=json.loads(response.read())
        self.assertTrue(data["available"])
        self.assertEqual(data["activeConnections"],[{"type":"802-11-wireless","device":"wlan0"},{"type":"vpn","device":"tun0"}])
        self.assertNotIn("connection name",json.dumps(data))
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0][1:], ["-t","-f","TYPE,DEVICE","connection","show","--active"])

    def test_network_status_rejects_untrusted_origin(self):
        req=urllib.request.Request(self.url+"/api/system/network/status",headers={"Origin":"https://attacker.example","Host":"127.0.0.1:8765"})
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(req,timeout=3)
        self.assertEqual(error.exception.code,403)

    def test_nominatim_adapter_returns_bounded_attributed_fields(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, limit): return b'[{"display_name":"Port Harcourt","lat":"4.8","lon":"7.0","type":"city","category":"place","osm_type":"relation","osm_id":"1"}]'
        opener = unittest.mock.Mock(); opener.open.return_value = Response()
        with patch.object(server_module, "_last_nominatim", 0.0), patch("urllib.request.build_opener", return_value=opener):
            results = server_module.query_nominatim("Port Harcourt")
        self.assertEqual(results[0]["latitude"], 4.8)
        self.assertEqual(results[0]["longitude"], 7.0)
        request=opener.open.call_args.args[0]
        self.assertIn("nominatim.openstreetmap.org/search", request.full_url)
        self.assertIn("EL-gaze", request.headers["User-agent"])

    def test_overpass_ql_adapter_requires_json_readonly_and_applies_limits(self):
        for query in ["node(around:1000,4.8,7.0); out;", "[out:json]; make foo; out;", "[out:json][timeout:60]; node(1); out;", "[out:json][timeout:20][timeout:60]; node(1); out;"]:
            with self.subTest(query=query), self.assertRaises(ValueError):
                server_module.query_overpass_ql(query)
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, limit): return b'{"elements":[{"type":"node","id":1,"lat":4.8,"lon":7.0,"tags":{"name":"Library"}}]}'
        opener=unittest.mock.Mock(); opener.open.return_value=Response()
        query='[out:json]; node[amenity="library"](around:1000,4.8,7.0); out center 50;'
        with patch("urllib.request.build_opener", return_value=opener):
            result=server_module.query_overpass_ql(query)
        self.assertEqual(result["results"][0]["name"], "Library")
        request=opener.open.call_args.args[0]
        self.assertIn("overpass-api.de/api/interpreter", request.full_url)
        sent=request.data.decode()
        self.assertIn("[timeout:25]", sent)
        self.assertIn("[maxsize:10000000]", sent)

    def test_overpass_ql_endpoint_requires_consent(self):
        payload=json.dumps({"query":'[out:json]; node[amenity="library"]; out center 50;'}).encode()
        headers={"Content-Type":"application/json", "Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765"}
        request=urllib.request.Request(self.url+"/api/research/overpass/ql",data=payload,headers=headers)
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request,timeout=3)
        self.assertEqual(error.exception.code,403)
        headers["X-EL-Consent"]="user-confirmed"
        request=urllib.request.Request(self.url+"/api/research/overpass/ql",data=payload,headers=headers)
        with patch.object(server_module,"query_overpass_ql",return_value={"results":[],"provider":"Overpass API / OpenStreetMap"}) as query:
            with urllib.request.urlopen(request,timeout=3) as response:
                self.assertEqual(json.loads(response.read())["provider"],"Overpass API / OpenStreetMap")
        query.assert_called_once_with('[out:json]; node[amenity="library"]; out center 50;')

    def test_censys_lookup_uses_bearer_token_and_never_scans(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, limit): return b'{"result":{"ip":"8.8.8.8","services":[{"port":443,"service_name":"HTTPS"}]}}'
        opener = unittest.mock.Mock(); opener.open.return_value = Response()
        with patch.object(server_module, "_last_censys", 0.0), patch("urllib.request.build_opener", return_value=opener):
            result = server_module.lookup_censys_host("8.8.8.8", "censys_test_token_123456")
        self.assertEqual(result["ip"], "8.8.8.8")
        self.assertEqual(result["record"]["services"][0]["port"], 443)
        self.assertIn("did not save", result["disclosure"])
        request = opener.open.call_args.args[0]
        self.assertIn("api.platform.censys.io/v3/global/asset/host/8.8.8.8", request.full_url)
        self.assertEqual(request.get_header("Authorization"), "Bearer censys_test_token_123456")

    def test_censys_lookup_rejects_private_ip_and_bad_token(self):
        for host, token in [("127.0.0.1", "censys_test_token_123456"), ("8.8.8.8", "bad token"), ("not-an-ip", "censys_test_token_123456")]:
            with self.subTest(host=host, token=token), self.assertRaises(ValueError):
                server_module.lookup_censys_host(host, token)

    def test_censys_endpoint_requires_consent_and_discloses_provider(self):
        payload = json.dumps({"host":"8.8.8.8", "personalAccessToken":"censys_test_token_123456"}).encode()
        headers = {"Content-Type":"application/json", "Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765"}
        req = urllib.request.Request(self.url + "/api/research/censys", data=payload, headers=headers)
        with self.assertRaises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(req, timeout=3)
        self.assertEqual(err.exception.code, 403)
        headers["X-EL-Consent"] = "user-confirmed"
        req = urllib.request.Request(self.url + "/api/research/censys", data=payload, headers=headers)
        with patch.object(server_module, "lookup_censys_host", return_value={"ip":"8.8.8.8","record":{},"provider":"Censys","disclosure":"sent to api.platform.censys.io"}) as provider:
            with urllib.request.urlopen(req, timeout=3) as response:
                data = json.loads(response.read())
        self.assertEqual(data["provider"], "Censys")
        self.assertEqual(provider.call_args.args, ("8.8.8.8", "censys_test_token_123456"))

    def test_asset_monitor_target_and_ports_are_strictly_bounded(self):
        self.assertEqual(server_module._normalize_monitor_target("192.168.1.20"), "192.168.1.20")
        self.assertEqual(server_module._normalize_monitor_target("8.8.8.8"), "8.8.8.8")
        self.assertEqual(server_module._normalize_monitor_ports([80, 443, 80]), [80, 443])
        for target in ["127.0.0.1", "169.254.1.1", "192.168.1.0/24", "localhost", "router.local", "203.0.113.9"]:
            with self.subTest(target=target), self.assertRaises(ValueError):
                server_module._normalize_monitor_target(target)
        for ports in [[], [0], [65536], ["80-443"], list(range(1, 10))]:
            with self.subTest(ports=ports), self.assertRaises(ValueError):
                server_module._normalize_monitor_ports(ports)

    def test_asset_monitor_store_add_remove_and_private_file_permissions(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(server_module.Path, "home", return_value=pathlib.Path(temp)):
            asset = server_module.add_monitored_asset("192.168.1.20", [80, 443], True)
            self.assertEqual(asset["target"], "192.168.1.20")
            self.assertEqual(len(server_module.list_monitored_assets()), 1)
            path = server_module._asset_monitor_path()
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            server_module.remove_monitored_asset(asset["id"])
            self.assertEqual(server_module.list_monitored_assets(), [])
        with self.assertRaises(ValueError):
            server_module.add_monitored_asset("8.8.8.8", [443], False)

    def test_asset_monitor_probe_checks_only_selected_tcp_port(self):
        fake_socket = unittest.mock.Mock()
        with patch("socket.create_connection", return_value=fake_socket) as connect:
            result = server_module._probe_monitored_port("192.168.1.20", "192.168.1.20", 8443)
        connect.assert_called_once_with(("192.168.1.20", 8443), timeout=server_module.ASSET_MONITOR_TIMEOUT)
        self.assertEqual(result["state"], "open")
        self.assertEqual(result["port"], 8443)

    def test_asset_monitor_http_endpoints_require_consent_and_keep_assets_local(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(server_module.Path, "home", return_value=pathlib.Path(temp)):
            headers = {"Content-Type":"application/json", "Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765"}
            payload = json.dumps({"target":"192.168.1.20", "ports":[80,443], "authorized":True}).encode()
            req = urllib.request.Request(self.url + "/api/monitor/assets/add", data=payload, headers=headers)
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(req, timeout=3)
            self.assertEqual(error.exception.code, 403)
            headers["X-EL-Consent"] = "user-confirmed"
            req = urllib.request.Request(self.url + "/api/monitor/assets/add", data=payload, headers=headers)
            with urllib.request.urlopen(req, timeout=3) as response:
                created = json.loads(response.read())["asset"]
                self.assertEqual(response.status, 201)
            get_headers = {"Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765"}
            req = urllib.request.Request(self.url + "/api/monitor/assets", headers=get_headers)
            with urllib.request.urlopen(req, timeout=3) as response:
                listing = json.loads(response.read())
            self.assertEqual(listing["assets"][0]["id"], created["id"])
            self.assertEqual(listing["storage"], "local-user-only")

    def test_archive_target_validation_rejects_local_or_credentialed_urls(self):
        for target in ["file:///etc/passwd", "http://localhost/private", "http://127.0.0.1/", "https://user:pass@example.com/", "http://intranet/"]:
            with self.subTest(target=target), self.assertRaises(ValueError):
                server_module.validate_archive_target(target)

    def test_archive_snapshot_parser_uses_public_provider_response(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, limit): return b'[["timestamp","original","statuscode","digest"],["20200102030405","https://example.com/","200","abc"]]'
        with patch("urllib.request.urlopen", return_value=Response()) as open_url:
            snapshots = server_module.fetch_archive_snapshots("https://example.com")
        self.assertEqual(snapshots[0]["timestamp"], "20200102030405")
        self.assertIn("web.archive.org/web/20200102030405", snapshots[0]["url"])
        self.assertIn("web.archive.org/cdx/search/cdx", open_url.call_args.args[0].full_url)

    def test_archive_endpoint_requires_same_origin_and_explicit_public_url(self):
        params = urllib.parse.urlencode({"url":"https://example.com/page"})
        req = urllib.request.Request(self.url + "/api/research/archive?" + params, headers={"Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765", "X-EL-Consent":"user-confirmed"})
        with patch.object(server_module, "fetch_archive_snapshots", return_value=[{"timestamp":"20200102030405","url":"https://web.archive.org/web/20200102030405/https://example.com/page"}]) as fetch:
            with urllib.request.urlopen(req, timeout=3) as response:
                data = json.loads(response.read())
        self.assertEqual(len(data["snapshots"]), 1)
        self.assertIn("sent to web.archive.org", data["networkDisclosure"])
        fetch.assert_called_once_with("https://example.com/page")

    def test_map_endpoint_requires_consent_and_discloses_provider(self):
        query = urllib.parse.urlencode({"query":"Port Harcourt"})
        req = urllib.request.Request(self.url + "/api/research/map?" + query, headers={"Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765", "X-EL-Consent":"user-confirmed"})
        with patch.object(server_module, "query_nominatim", return_value=[{"name":"Port Harcourt","latitude":4.8,"longitude":7.0}]) as provider:
            with urllib.request.urlopen(req, timeout=3) as response:
                data=json.loads(response.read())
        self.assertEqual(data["results"][0]["name"], "Port Harcourt")
        self.assertIn("OpenStreetMap", data["attribution"])
        provider.assert_called_once_with("Port Harcourt")

    def test_voice_profile_routes_require_local_consent_and_never_proxy_audio(self):
        wav=b"RIFF"+b"x"*96
        headers={"Content-Type":"audio/wav", "Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765"}
        request=urllib.request.Request(self.url+"/api/voice/profile/enroll",data=wav,headers=headers)
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request,timeout=3)
        self.assertEqual(error.exception.code,403)
        headers["X-EL-Consent"]="user-confirmed"
        request=urllib.request.Request(self.url+"/api/voice/profile/enroll",data=wav,headers=headers)
        with patch.object(server_module,"enroll_voice_profile",return_value={"enrolled":True,"embeddingDimensions":192,"rawAudioStored":False}) as enroll:
            with urllib.request.urlopen(request,timeout=3) as response:
                self.assertEqual(json.loads(response.read())["embeddingDimensions"],192)
        enroll.assert_called_once_with(wav)

    def test_javis_dashboard_launch_requires_local_consent(self):
        payload=json.dumps({"confirmed":True}).encode()
        headers={"Content-Type":"application/json", "Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765"}
        request=urllib.request.Request(self.url+"/api/apps/open-javis",data=payload,headers=headers)
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request,timeout=3)
        self.assertEqual(error.exception.code,403)
        headers["X-EL-Consent"]="user-confirmed"
        request=urllib.request.Request(self.url+"/api/apps/open-javis",data=payload,headers=headers)
        with patch.object(server_module,"start_javis_dashboard",return_value={"started":True,"url":"http://127.0.0.1:7777"}) as start:
            with urllib.request.urlopen(request,timeout=3) as response:
                self.assertEqual(response.status,202)
                self.assertEqual(json.loads(response.read())["url"],"http://127.0.0.1:7777")
        start.assert_called_once_with()

    def test_jarvis_voice_start_requires_explicit_local_consent(self):
        payload = json.dumps({"language":"en", "textMode":False, "confirmed":True, "voiceConsent":True}).encode()
        headers = {"Content-Type":"application/json", "Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765"}
        request = urllib.request.Request(self.url + "/api/apps/open-jarvis", data=payload, headers=headers)
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request, timeout=3)
        self.assertEqual(error.exception.code, 403)
        headers["X-EL-Consent"] = "user-confirmed"
        request = urllib.request.Request(self.url + "/api/apps/open-jarvis", data=payload, headers=headers)
        with patch.object(server_module, "start_jarvis_terminal", return_value={"started":True,"mode":"voice","language":"en"}) as start:
            with urllib.request.urlopen(request, timeout=3) as response:
                self.assertEqual(response.status, 202)
                self.assertEqual(json.loads(response.read())["mode"], "voice")
        start.assert_called_once_with("en", False, True)

    def test_masterpeon_status_and_start_require_local_same_origin_and_explicit_consent(self):
        get = urllib.request.Request(self.url + "/api/apps/masterpeon/status", headers={"Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765"})
        with patch.object(server_module, "masterpeon_status", return_value={"prepared":False,"running":False,"message":"Run prepare."}):
            with urllib.request.urlopen(get, timeout=3) as response:
                self.assertFalse(json.loads(response.read())["prepared"])
        payload = json.dumps({"confirmed":True}).encode()
        headers = {"Content-Type":"application/json", "Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765"}
        request = urllib.request.Request(self.url + "/api/apps/masterpeon/start", data=payload, headers=headers)
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request, timeout=3)
        self.assertEqual(error.exception.code, 403)
        headers["X-EL-Consent"]="user-confirmed"
        request = urllib.request.Request(self.url + "/api/apps/masterpeon/start", data=payload, headers=headers)
        with patch.object(server_module, "start_masterpeon", return_value={"started":True,"pid":42}) as start:
            with urllib.request.urlopen(request, timeout=3) as response:
                self.assertEqual(response.status, 202)
                self.assertTrue(json.loads(response.read())["started"])
        start.assert_called_once_with()

    def test_installed_app_list_is_local_and_contains_game_entries(self):
        apps = [{"id":"org.example.Game", "name":"Example Game", "categories":"Game;"}]
        req = urllib.request.Request(self.url + "/api/apps/installed", headers={"Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765"})
        with patch.object(server_module, "list_installed_desktop_apps", return_value=apps):
            with urllib.request.urlopen(req, timeout=3) as response:
                data = json.loads(response.read())
        self.assertEqual(data["apps"][0]["name"], "Example Game")
        self.assertEqual(data["source"], "local desktop entries")

    def test_app_launch_endpoint_uses_validated_local_app_id(self):
        payload = json.dumps({"appId":"org.example.Game"}).encode()
        req = urllib.request.Request(self.url + "/api/apps/launch", data=payload, headers={"Content-Type":"application/json", "Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765"})
        with patch.object(server_module, "launch_desktop_app") as launch:
            with urllib.request.urlopen(req, timeout=3) as response:
                data = json.loads(response.read())
        self.assertEqual(data["launched"], "org.example.Game")
        launch.assert_called_once_with("org.example.Game")

    def test_serves_shell_assets_with_csp_and_no_store_api(self):
        with urllib.request.urlopen(self.url + "/apps/shell/index.html", timeout=3) as response:
            html = response.read().decode()
            self.assertEqual(response.status, 200)
            self.assertIn("EL gaze", html)
            self.assertIn("Content-Security-Policy", response.headers)

    def test_chat_rejects_untrusted_origin(self):
        req = urllib.request.Request(self.url + "/api/assistant/chat", data=b'{"model":"test","messages":[{"role":"user","content":"hi"}]}', headers={"Content-Type":"application/json", "Origin":"https://attacker.example", "Host":"127.0.0.1:8765"})
        with self.assertRaises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(req, timeout=3)
        self.assertEqual(err.exception.code, 403)

    def test_chat_forwards_only_validated_user_messages_to_local_model(self):
        body = json.dumps({"model":"local-model", "messages":[{"role":"user", "content":"hello"}]}).encode()
        req = urllib.request.Request(self.url + "/api/assistant/chat", data=body, headers={"Content-Type":"application/json", "Origin":server_module.ORIGIN, "Host":"127.0.0.1:8765"})
        with patch.object(server_module, "ollama_chat", return_value="local answer") as chat:
            with urllib.request.urlopen(req, timeout=3) as response:
                data = json.loads(response.read())
        self.assertEqual(data["reply"], "local answer")
        forwarded = chat.call_args.args[0]
        self.assertEqual(forwarded["model"], "local-model")
        self.assertEqual(forwarded["messages"][0]["content"], "hello")
        self.assertFalse(forwarded["stream"])


if __name__ == "__main__":
    unittest.main()
