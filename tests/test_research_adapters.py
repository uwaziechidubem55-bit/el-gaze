import importlib.util
import json
import pathlib
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("el_gaze_research_server", ROOT / "services" / "local_server.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Response:
    def __init__(self, data):
        self.data = json.dumps(data).encode()
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, size=-1): return self.data[:size]


class PublicResearchAdapterTests(unittest.TestCase):
    def test_adsb_validates_coordinates_and_radius(self):
        for args in ((91, 0, 25), (0, -181, 25), (0, 0, 251), ("bad", 0, 10)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                module.query_adsb(*args)

    @patch.object(module.urllib.request, "build_opener")
    def test_adsb_returns_bounded_fields_and_disclosure(self, build_opener):
        build_opener.return_value.open.return_value = Response({"aircraft": [{"hex": "abc123", "flight": "TEST1", "lat": 4.8, "lon": 7.0, "alt_baro": 12000, "gs": 220, "extra": "not copied"}]})
        result = module.query_adsb(4.8, 7.0, 25)
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["aircraft"][0]["callsign"], "TEST1")
        self.assertNotIn("extra", result["aircraft"][0])
        self.assertIn("sent", result["disclosure"])

    def test_grayhat_requires_scoped_bucket_and_valid_credentials(self):
        for args in (("../secret", "backup", "k"*24), ("my-bucket.s3.amazonaws.com", "x", "k"*24), ("my-bucket.s3.amazonaws.com", "backup", "short")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                module.query_grayhatware(*args)

    @patch.object(module.urllib.request, "build_opener")
    def test_grayhat_scopes_request_and_omits_direct_object_urls(self, build_opener):
        build_opener.return_value.open.return_value = Response({"meta":{"results":1},"files":[{"bucket":"my-bucket.s3.amazonaws.com","filename":"report.pdf","fullPath":"docs/report.pdf","size":1024,"type":"aws","lastModified":123,"url":"https://bucket/object"}]})
        result = module.query_grayhatware("my-bucket.s3.amazonaws.com", "report", "z"*24)
        request = build_opener.return_value.open.call_args.args[0]
        self.assertIn("buckets=my-bucket.s3.amazonaws.com", request.full_url)
        self.assertEqual(request.get_header("Authorization"), "Bearer " + "z"*24)
        self.assertNotIn("url", result["files"][0])
        self.assertIn("metadata only", result["disclosure"])

    def test_tineye_rejects_invalid_targets_and_keys(self):
        for args in (("file:///etc/passwd", "a" * 32), ("https://example.org/image.jpg", "short")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                module.query_tineye(*args)

    @patch.object(module.urllib.request, "build_opener")
    def test_tineye_uses_api_key_header_and_returns_bounded_matches(self, build_opener):
        build_opener.return_value.open.return_value = Response({"result":{"total_results":1,"matches":[{"domain":"example.org","image_url":"https://example.org/match.jpg","width":640,"height":480,"tags":["stock"],"backlinks":[{"url":"https://example.org/page","crawl_date":"2026-01-01"}],"unbounded":"discard"}]}})
        result = module.query_tineye("https://example.org/source.jpg", "k" * 24)
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["matches"][0]["domain"], "example.org")
        self.assertNotIn("unbounded", result["matches"][0])
        request = build_opener.return_value.open.call_args.args[0]
        self.assertEqual(request.get_header("X-api-key"), "k" * 24)
        self.assertNotIn("apiKey", request.full_url)

    def test_urlscan_validates_url_key_and_visibility(self):
        valid_key = "a" * 32
        for url, key, visibility in (("file:///etc/passwd", valid_key, "private"), ("https://example.org", "short", "private"), ("https://example.org", valid_key, "guess")):
            with self.subTest(url=url, visibility=visibility), self.assertRaises(ValueError):
                module.submit_urlscan(url, key, visibility)

    @patch.object(module.urllib.request, "build_opener")
    def test_urlscan_submission_defaults_visibility_only_when_user_selects_it(self, build_opener):
        build_opener.return_value.open.return_value = Response({"uuid": "12345678-1234-1234-1234-123456789abc", "visibility": "private"})
        result = module.submit_urlscan("https://example.org/path", "a" * 32, "private")
        request = build_opener.return_value.open.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(payload["visibility"], "private")
        self.assertNotIn("apiKey", payload)
        self.assertEqual(request.get_header("Api-key"), "a" * 32)
        self.assertEqual(result["visibility"], "private")

    @patch.object(module.urllib.request, "build_opener")
    def test_urlscan_result_returns_only_bounded_summary(self, build_opener):
        build_opener.return_value.open.return_value = Response({"page":{"url":"https://example.org","domain":"example.org","ip":"192.0.2.2","title":"Example"},"task":{"visibility":"private","time":"now"},"verdicts":{"overall":{"malicious":False,"score":0,"categories":[]}},"huge":"not returned"})
        result = module.get_urlscan_result("12345678-1234-1234-1234-123456789abc", "b" * 32)
        self.assertEqual(result["page"]["domain"], "example.org")
        self.assertNotIn("huge", result)
        request = build_opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://urlscan.io/api/v1/result/12345678-1234-1234-1234-123456789abc/")

    def test_wigle_validates_credentials_and_area(self):
        for args in ((91, 0, 1, "user", "0123456789abcdef"), (4, 7, 5.1, "user", "0123456789abcdef"), (4, 7, 1, "x", "0123456789abcdef"), (4, 7, 1, "user", "bad")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                module.query_wigle(*args)

    @patch.object(module.urllib.request, "build_opener")
    def test_wigle_uses_basic_auth_and_returns_bounded_metadata(self, build_opener):
        build_opener.return_value.open.return_value = Response({"results": [{"ssid": "Public Cafe", "netid": "AA:BB:CC:DD:EE:FF", "trilat": 4.8, "trilong": 7.0, "encryption": "WPA2", "channel": 6, "lastupdt": "2026-01-01", "extra": "discard"}]})
        result = module.query_wigle(4.8, 7.0, 1, "demo_user", "0123456789abcdef")
        self.assertEqual(result["count"], 1)
        self.assertNotIn("extra", result["results"][0])
        request = build_opener.return_value.open.call_args.args[0]
        self.assertTrue(request.get_header("Authorization").startswith("Basic "))
        self.assertNotIn("apiKey", request.full_url)
        self.assertIn("not save", result["disclosure"])

    def test_overpass_validates_fields_and_radius(self):
        for args in (("x", "Port Harcourt", 1000), ("hospital", "x", 1000), ("hospital", "Port Harcourt", 50), ("hospital", "Port Harcourt", 10001)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                module.query_overpass(*args)

    @patch.object(module.urllib.request, "build_opener")
    @patch.object(module, "query_nominatim")
    def test_overpass_builds_bounded_query_and_returns_only_safe_fields(self, geocode, build_opener):
        geocode.return_value = [{"latitude": 4.8, "longitude": 7.0}]
        build_opener.return_value.open.return_value = Response({"elements": [{"type": "node", "id": 12, "lat": 4.81, "lon": 7.01, "tags": {"name": "Central Hospital", "amenity": "hospital"}, "secret": "discard"}]})
        result = module.query_overpass("hospital", "Port Harcourt", 2000)
        self.assertEqual(result["results"][0]["name"], "Central Hospital")
        self.assertNotIn("secret", result["results"][0])
        request = build_opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://overpass-api.de/api/interpreter")
        self.assertIn(b"out center tags 100", request.data)
        self.assertIn("attribution", result)


if __name__ == "__main__":
    unittest.main()
