import unittest

from miranda_wifi_guard.core import Network, analyze_network, build_audit, normalize_security
from miranda_wifi_guard.demo import demo_networks
from miranda_wifi_guard.history import compare_audits
from miranda_wifi_guard.report import render_html
from miranda_wifi_guard.scanner import parse_nmcli_output


class CoreTests(unittest.TestCase):
    def test_normalize_security(self):
        self.assertEqual(normalize_security("WPA2 WPA3"), "WPA2/WPA3 transition")
        self.assertEqual(normalize_security("--"), "open")
        self.assertEqual(normalize_security("WPA2 802.1X"), "WPA2-Enterprise")

    def test_open_network_is_critical(self):
        result = analyze_network(Network.from_dict({"ssid": "Aberta", "security": "open", "wps": False}))
        self.assertLess(result.score, 50)
        self.assertEqual(result.risk, "crítico")
        self.assertTrue(any(item.severity == "critical" for item in result.findings))

    def test_wps_reduces_score(self):
        safe = analyze_network(Network.from_dict({"ssid": "Casa", "security": "WPA3", "wps": False}))
        risky = analyze_network(Network.from_dict({"ssid": "Casa", "security": "WPA3", "wps": True}))
        self.assertLess(risky.score, safe.score)
        self.assertTrue(any("WPS" in item.title for item in risky.findings))

    def test_demo_audit_and_html(self):
        audit = build_audit(demo_networks(), "demo fictícia")
        audit["comparison"] = compare_audits(audit, None)
        audit["correction_plan"] = []
        audit["trend"] = [{"score": audit["summary"]["average_score"]}]
        self.assertEqual(audit["summary"]["networks"], 4)
        self.assertTrue(audit["priority_actions"])
        page = render_html(audit, [audit])
        self.assertIn("Miranda Wi-Fi Guard", page)
        self.assertIn("Tendência do score", page)
        self.assertIn("Plano de correção", page)
        self.assertNotIn("<script", page.lower())

    def test_comparison_detects_improvement(self):
        before = build_audit([Network.from_dict({"ssid": "Casa", "bssid": "AA", "security": "WPA2", "wps": True})], "antes")
        after = build_audit([Network.from_dict({"ssid": "Casa", "bssid": "AA", "security": "WPA3", "wps": False})], "depois")
        comparison = compare_audits(after, before)
        self.assertGreater(comparison["score_delta"], 0)
        self.assertEqual(comparison["improved_networks"][0]["ssid"], "Casa")

    def test_parse_nmcli_escaped_colons(self):
        output = r"Minha\:Rede:AA\:BB\:CC\:DD\:EE\:FF:81:44:5220 MHz:WPA2 WPA3" + "\n"
        networks = parse_nmcli_output(output)
        self.assertEqual(len(networks), 1)
        self.assertEqual(networks[0].ssid, "Minha:Rede")
        self.assertEqual(networks[0].security, "WPA2/WPA3 transition")
        self.assertEqual(networks[0].signal, 81)


if __name__ == "__main__":
    unittest.main()
