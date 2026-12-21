import json
import tempfile
import threading
import unittest
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from miranda_wifi_guard.core import Network
from miranda_wifi_guard.defensive_tests import parse_ping_output, run_defensive_tests
from miranda_wifi_guard.scanner import ScanError, scanner_status, zero_network_diagnostics
from miranda_wifi_guard.storage import LocalStore
from miranda_wifi_guard.webapp import GuardApp, make_server, network_key
from miranda_wifi_guard.webui import render_app


def fake_scan():
    return [
        Network.from_dict({
            "ssid": "Loja-Autorizada-5G", "bssid": "AA:BB:CC:DD:EE:01",
            "signal": 80, "channel": 44, "authentication": "WPA2-Personal",
            "encryption": "CCMP", "radio_type": "802.11ac", "connected": True,
        }),
        Network.from_dict({
            "ssid": "Visitas-Aberta", "bssid": "AA:BB:CC:DD:EE:02",
            "signal": 55, "channel": 6, "authentication": "Open",
            "encryption": "None",
        }),
    ], "scan falso de teste"


class WebAppTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = LocalStore(Path(self.tmp.name) / "dados")
        self.app = GuardApp(
            store=self.store, scan_fn=fake_scan,
            ping_fn=lambda: {"ok": True, "gateway": "192.168.0.1",
                             "avg_ms": 3.0, "loss_percent": 0, "sent": 4},
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_scan_history_and_persistent_selection_key(self):
        first = self.app.scan("real")
        self.assertTrue(first["ok"])
        self.assertEqual(first["audit"]["summary"]["networks"], 2)
        second = self.app.scan("real")
        self.assertTrue(second["audit"]["comparison"]["available"])
        history = self.app.history(full=True)
        self.assertEqual(len(history["scans"]), 2)
        self.assertEqual(len(history["trend"]), 2)
        key = network_key(first["audit"]["results"][0])
        self.assertIn("|", key)

    def test_zero_networks_diagnostics(self):
        def empty_scan():
            raise ScanError("nenhuma rede visível")
        app = GuardApp(store=self.store, scan_fn=empty_scan)
        result = app.scan("real")
        self.assertFalse(result["ok"])
        ids = {item["id"] for item in result["diagnostics"]}
        self.assertIn("wifi-ligado", ids)
        windows_ids = {i["id"] for i in zero_network_diagnostics("Windows")}
        self.assertTrue({"servico-wlan", "localizacao-windows", "driver-adaptador"} <= windows_ids)
        self.assertIn("tool", scanner_status())

    def test_defensive_tests_pass_warn_fail_unverified_and_gateway_ping(self):
        audit = self.app.scan("real")["audit"]
        connected = next(r for r in audit["results"] if r["network"]["connected"])
        outcome = self.app.run_tests(network_key(connected))
        self.assertTrue(outcome["ok"])
        statuses = {t["id"]: t["status"] for t in outcome["tests"]}
        self.assertEqual(statuses["criptografia"], "warn")  # só WPA2
        self.assertEqual(statuses["wps"], "unverified")
        self.assertEqual(statuses["latencia-gateway"], "pass")
        opened = next(r for r in audit["results"] if not r["network"]["connected"])
        outcome2 = run_defensive_tests(opened, audit["results"])
        statuses2 = {t["id"]: t["status"] for t in outcome2["tests"]}
        self.assertEqual(statuses2["criptografia"], "fail")  # rede aberta
        self.assertEqual(statuses2["latencia-gateway"], "unverified")  # não conectada

    def test_parse_ping_pt_and_en(self):
        pt = parse_ping_output(
            "Resposta de 192.168.0.1: tempo=3ms\nPacotes: Enviados = 4, Recebidos = 4, Perdidos = 0 (0% de perda),\nMédia = 3ms"
        )
        self.assertTrue(pt["ok"]); self.assertEqual(pt["avg_ms"], 3.0); self.assertEqual(pt["loss_percent"], 0.0)
        en = parse_ping_output("4 packets transmitted, 4 received, 0% packet loss\nrtt min/avg/max/mdev = 1.0/2.5/4.0/0.5 ms")
        self.assertTrue(en["ok"]); self.assertEqual(en["avg_ms"], 2.5)

    def test_client_report_blocked_without_authorization_then_ok_and_retest(self):
        audit = self.app.scan("real")["audit"]
        key = network_key(audit["results"][0])
        saved = self.app.save_client({"company": "Loja Teste LTDA"})
        self.assertTrue(saved["ok"])
        blocked = self.app.generate_report(
            {"client_id": saved["client"]["id"], "network_keys": [key]})
        self.assertFalse(blocked["ok"])
        self.assertTrue(any("autorização" in e for e in blocked["errors"]))

        valid_until = (date.today() + timedelta(days=90)).isoformat()
        saved = self.app.save_client({
            "id": saved["client"]["id"], "company": "Loja Teste LTDA",
            "responsible_name": "Responsável Teste", "city": "Magé",
            "authorization": {
                "written": True, "document_reference": "TERMO-TESTE-1",
                "signed_by": "Responsável Teste",
                "valid_from": date.today().isoformat(), "valid_until": valid_until,
            },
            "checklist": {"wps": "nao_conforme"},
        })
        report = self.app.generate_report(
            {"client_id": saved["client"]["id"], "network_keys": [key]})
        self.assertTrue(report["ok"], report)
        self.assertFalse(report["fictitious_demo"])
        self.assertEqual(len(report["files"]), 6)
        for item in report["files"]:
            relative = item["url"].removeprefix("/api/reports/")
            self.assertIsNotNone(self.app.report_file(relative), relative)
        self.assertIsNone(self.app.report_file("../state.json"))

        retest = self.app.generate_report(
            {"client_id": saved["client"]["id"], "network_keys": [key], "mode": "retest"})
        self.assertTrue(retest["ok"], retest)
        self.assertTrue(retest["retest"]["available"])

    def test_demo_scan_and_report_are_labeled_fictitious(self):
        audit = self.app.scan("demo")["audit"]
        self.assertTrue(audit["is_demo"])
        key = network_key(audit["results"][0])
        saved = self.app.save_client({"company": "Cliente Demo"})
        report = self.app.generate_report(
            {"client_id": saved["client"]["id"], "network_keys": [key]})
        # Demo fictícia não exige autorização real, mas sai rotulada.
        self.assertTrue(report["ok"], report)
        self.assertTrue(report["fictitious_demo"])

    def test_checklist_persistence(self):
        result = self.app.set_checklist(
            {"network_key": "aa|rede", "item_id": "rede|WPS ativado", "done": True})
        self.assertEqual(result["items"], ["rede|WPS ativado"])
        reloaded = LocalStore(self.store.root)
        self.assertEqual(reloaded.checklist_state()["aa|rede"], ["rede|WPS ativado"])

    def test_http_server_endpoints_and_html(self):
        server = make_server(port=0, app=self.app)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            with urllib.request.urlopen(base + "/", timeout=5) as response:
                html = response.read().decode("utf-8")
            self.assertIn("Escanear redes reais agora", html)
            self.assertIn("Atualização automática ao vivo", html)
            self.assertIn("Executar testes defensivos", html)
            self.assertNotIn("https://cdn", html)

            def post(path, payload):
                request = urllib.request.Request(
                    base + path, data=json.dumps(payload).encode(),
                    headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(request, timeout=5) as response:
                    return json.loads(response.read())

            status = json.loads(urllib.request.urlopen(base + "/api/status", timeout=5).read())
            self.assertTrue(status["ok"]); self.assertEqual(status["version"], "0.4.0")
            scan = post("/api/scan", {"mode": "real"})
            self.assertTrue(scan["ok"])
            key = network_key(scan["audit"]["results"][0])
            tests = post("/api/tests", {"network_key": key})
            self.assertTrue(tests["ok"]); self.assertTrue(tests["tests"])
            history = json.loads(urllib.request.urlopen(base + "/api/history", timeout=5).read())
            self.assertEqual(len(history["scans_summary"]), 1)
            clients = json.loads(urllib.request.urlopen(base + "/api/clients", timeout=5).read())
            self.assertTrue(clients["ok"])
        finally:
            server.shutdown(); server.server_close(); thread.join(timeout=5)

    def test_ui_has_live_charts_and_no_external_resources(self):
        html = render_app()
        for marker in ("5 segundos", "10 segundos", "30 segundos", "Pausar",
                       "Sinal ao vivo da rede selecionada", "Canais congestionados",
                       "Distribuição de segurança", "Evolução do score",
                       "Copiar resumo", "Exportar JSON", "Cliente autorizado"):
            self.assertIn(marker, html)
        # Nenhum recurso externo é carregado (sem CDN). Links externos só
        # existem para o clique da pessoa: changelog/releases no GitHub.
        self.assertNotIn('src="http', html)
        self.assertNotIn('<link', html)
        for href in __import__("re").findall(r'href="(https?://[^"]+)"', html):
            self.assertTrue(
                href.startswith("https://github.com/Mirandadevelopment/miranda-wifi-guard"),
                href)


if __name__ == "__main__":
    unittest.main()
