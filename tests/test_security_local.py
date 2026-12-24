"""Local-server hardening: Host/Origin/CSRF, content-type, headers."""
import tempfile
from pathlib import Path

import http.client, json, threading, unittest

def call(port, method, path, body=None, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.request(method, path, body=body, headers=headers or {})
    r = conn.getresponse(); data = r.read(); hdrs = dict(r.getheaders()); conn.close()
    return r.status, hdrs, data

JSON = {"Content-Type": "application/json"}

from miranda_wifi_guard.storage import LocalStore
from miranda_wifi_guard.webapp import GuardApp, make_server

class LocalSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        app = GuardApp(store=LocalStore(Path(cls.tmp.name) / "dados"),
                       scan_fn=lambda: ([], "scan falso"))
        cls.srv = make_server(port=0, app=app)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.tmp.cleanup()

    def test_rebinding_host_rejected_on_read(self):
        s, _, _ = call(self.port, "GET", "/api/history", headers={"Host": "rebind.evil.example"})
        self.assertEqual(s, 403)
    def test_cross_site_origin_rejected_on_post(self):
        s, _, _ = call(self.port, "POST", "/api/scan", json.dumps({"mode": "real"}),
                       {**JSON, "Origin": "https://evil.example", "Sec-Fetch-Site": "cross-site"})
        self.assertEqual(s, 403)
    def test_form_content_type_rejected(self):
        s, _, _ = call(self.port, "POST", "/api/scan", "mode=real",
                       {"Content-Type": "application/x-www-form-urlencoded"})
        self.assertEqual(s, 415)
    def test_same_origin_ok_and_headers_present(self):
        s, h, _ = call(self.port, "GET", "/api/status")
        self.assertEqual(s, 200)
        self.assertIn("frame-ancestors 'none'", h.get("Content-Security-Policy", ""))
if __name__ == "__main__": unittest.main()
