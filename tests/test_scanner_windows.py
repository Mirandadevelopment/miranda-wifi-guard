import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from miranda_wifi_guard.cli import main
from miranda_wifi_guard.core import Network, analyze_network, build_audit
from miranda_wifi_guard.scanner import (
    merge_connected,
    parse_netsh_interfaces,
    parse_netsh_networks,
)

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


class NetshParserTests(unittest.TestCase):
    def test_parse_portuguese_networks_multiple_bssid(self):
        networks = parse_netsh_networks(fixture("netsh-networks-pt.txt"))
        self.assertEqual(len(networks), 5)
        casa = [n for n in networks if n.ssid == "CasaFicticia-5G"]
        self.assertEqual(len(casa), 2)
        self.assertEqual(casa[0].authentication, "WPA2-Pessoal")
        self.assertEqual(casa[0].encryption, "CCMP")
        self.assertEqual(casa[0].signal, 88)
        self.assertEqual(casa[0].channel, 44)
        self.assertEqual(casa[0].frequency_mhz, 5220)
        self.assertEqual(casa[0].radio_type, "802.11ac")
        self.assertEqual(casa[0].security, "WPA2")
        self.assertIsNone(casa[0].wps)

    def test_parse_open_tkip_hidden_and_default_ssid(self):
        networks = parse_netsh_networks(fixture("netsh-networks-pt.txt"))
        by_ssid = {n.ssid: n for n in networks}
        self.assertEqual(by_ssid["VisitasAbertaFicticia"].security, "open")
        self.assertEqual(by_ssid["TPLINK-FICTICIO"].encryption, "TKIP")
        self.assertIn("(rede oculta)", by_ssid)
        audit = build_audit(networks, "fixture fictícia", source_kind="real_scan")
        titles = {
            finding["title"]
            for result in audit["results"]
            for finding in result["findings"]
        }
        self.assertIn("Rede aberta", titles)
        self.assertIn("Criptografia TKIP legada", titles)
        self.assertIn("WPA de primeira geração", titles)
        self.assertIn("SSID parece padrão de fábrica", titles)
        self.assertIn("Mesmo SSID em vários pontos de acesso", titles)
        self.assertIn("WPS não verificado", titles)
        self.assertIn("Sinal muito forte neste ponto", titles)
        self.assertEqual(audit["summary"]["open_networks"], 1)
        self.assertTrue(audit["is_real_scan"])

    def test_parse_english_and_interfaces_merge(self):
        networks = parse_netsh_networks(fixture("netsh-networks-en.txt"))
        connected = parse_netsh_interfaces(fixture("netsh-interfaces-en.txt"))
        merged = merge_connected(networks, connected)
        self.assertEqual(len(merged), 2)
        self.assertTrue(merged[0].connected)
        self.assertEqual(merged[0].ssid, "OfficeFictitious")
        self.assertEqual(merged[0].receive_rate_mbps, 1201)
        self.assertEqual(merged[0].transmit_rate_mbps, 1201)
        self.assertEqual(merged[0].security, "WPA3")

    def test_parse_portuguese_interfaces(self):
        connected = parse_netsh_interfaces(fixture("netsh-interfaces-pt.txt"))
        self.assertEqual(len(connected), 1)
        self.assertTrue(connected[0].connected)
        self.assertEqual(connected[0].receive_rate_mbps, 866.7)
        self.assertEqual(connected[0].interface_name, "Wi-Fi")

    def test_accented_labels(self):
        output = (
            "SSID 1 : RedeFicticia\n"
            "    Autenticação : WPA2-Pessoal\n"
            "    Criptografia : CCMP\n"
            "    BSSID 1 : 02:00:00:00:40:01\n"
            "         Sinal : 70%\n"
            "         Tipo de rádio : 802.11ax\n"
            "         Canal : 36\n"
        )
        networks = parse_netsh_networks(output)
        self.assertEqual(networks[0].authentication, "WPA2-Pessoal")
        self.assertEqual(networks[0].radio_type, "802.11ax")

    def test_unknown_encryption_and_wpa2_attention(self):
        unknown = analyze_network(Network.from_dict({
            "ssid": "Ficticia", "authentication": "WPA2-Pessoal",
            "encryption": "Desconhecida", "wps": None,
        }))
        titles = [item.title for item in unknown.findings]
        self.assertIn("Criptografia desconhecida", titles)
        self.assertIn("WPA2 ainda aceitável, mas não é o ideal", titles)

    def test_cli_scan_uses_real_source_label(self):
        networks = parse_netsh_networks(fixture("netsh-networks-pt.txt"))
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "reports"
            with patch(
                "miranda_wifi_guard.cli.scan_visible_networks",
                return_value=(networks, "netsh do Windows (somente listagem, sem conectar)"),
            ):
                code = main([
                    "audit", "--scan",
                    "--output-dir", str(output),
                    "--history", str(Path(tmp) / "history.json"),
                ])
            self.assertEqual(code, 0)
            audit = json.loads((output / "audit.json").read_text(encoding="utf-8"))
            self.assertTrue(audit["is_real_scan"])
            self.assertFalse(audit["is_demo"])
            page = (output / "dashboard.html").read_text(encoding="utf-8")
            self.assertIn("Redes reais encontradas neste computador", page)
            self.assertIn("CasaFicticia-5G", page)
            self.assertIn("WPS não verificado", page)


if __name__ == "__main__":
    unittest.main()
