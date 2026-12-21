import copy
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from miranda_wifi_guard.cli import main
from miranda_wifi_guard.engagement import (
    EngagementError,
    build_engagement_report,
    demo_engagement,
    engagement_template,
    render_authorization_markdown,
    render_engagement_html,
    render_executive_markdown,
    render_proposal_markdown,
    render_technical_markdown,
    validate_engagement,
)


class EngagementTests(unittest.TestCase):
    def test_demo_is_fictitious_and_builds_professional_report(self):
        data = demo_engagement()
        self.assertTrue(data["fictitious_demo"])
        self.assertEqual(validate_engagement(data), [])
        report = build_engagement_report(data)
        self.assertTrue(report["fictitious_demo"])
        self.assertEqual(len(report["assets"]), 4)
        self.assertTrue(report["findings"])
        self.assertTrue(report["correction_plan"])
        self.assertTrue(report["retest"]["available"])
        self.assertGreater(report["retest"]["score_delta"], 0)
        self.assertEqual(report["pricing"]["price_status"], "a definir pelo prestador")
        self.assertIsNone(report["pricing"]["total"])

    def test_real_engagement_requires_written_unexpired_authorization(self):
        data = demo_engagement()
        data["fictitious_demo"] = False
        data["authorization"]["written"] = False
        errors = validate_engagement(data)
        self.assertTrue(any("autorização escrita" in error for error in errors))

        data["authorization"]["written"] = True
        data["authorization"]["valid_until"] = (date.today() - timedelta(days=1)).isoformat()
        errors = validate_engagement(data)
        self.assertTrue(any("vencida" in error for error in errors))
        with self.assertRaises(EngagementError):
            build_engagement_report(data)

    def test_network_outside_scope_is_rejected(self):
        data = demo_engagement()
        data["networks"].append({
            "ssid": "Rede-Fora-Do-Escopo", "bssid": "02:00:00:00:99:99",
            "security": "WPA3", "wps": False,
        })
        with self.assertRaisesRegex(EngagementError, "fora do escopo"):
            build_engagement_report(data)

    def test_template_has_editable_pricing_without_invented_price(self):
        template = engagement_template()
        self.assertFalse(template["fictitious_demo"])
        self.assertTrue(all(item["unit_price"] is None for item in template["pricing"]["items"]))
        proposal = render_proposal_markdown(template)
        self.assertIn("A definir", proposal)
        self.assertIn("não sugere preço fechado", proposal)
        authorization = render_authorization_markdown(template)
        self.assertIn("Não estão autorizados", authorization)
        self.assertIn("descobrir/testar/quebrar senha", authorization)

    def test_reports_label_demo_and_escape_html(self):
        data = demo_engagement()
        data["client"]["company"] = "<script>alert(1)</script> Fictícia"
        report = build_engagement_report(data)
        executive = render_executive_markdown(report)
        technical = render_technical_markdown(report)
        page = render_engagement_html(report)
        self.assertIn("DEMONSTRAÇÃO FICTÍCIA", executive)
        self.assertIn("Inventário de ativos", technical)
        self.assertIn("Checklist defensivo", technical)
        self.assertIn("DEMONSTRAÇÃO FICTÍCIA", page)
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;", page)

    def test_cli_engagement_demo_and_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "profissional"
            self.assertEqual(main(["engagement", "--demo", "--output-dir", str(output)]), 0)
            for name in (
                "engajamento.json", "relatorio-engajamento.json",
                "relatorio-executivo.html", "relatorio-executivo.md",
                "relatorio-tecnico.html", "relatorio-tecnico.md",
                "proposta-comercial.md", "termo-autorizacao.md",
            ):
                self.assertTrue((output / name).exists(), name)
            report = json.loads((output / "relatorio-engajamento.json").read_text(encoding="utf-8"))
            self.assertTrue(report["fictitious_demo"])

            template = Path(tmp) / "modelo.json"
            self.assertEqual(main(["engagement", "--template", "--output", str(template)]), 0)
            payload = json.loads(template.read_text(encoding="utf-8"))
            self.assertEqual(payload["engagement"]["status"], "aguardando_autorizacao")

    def test_pricing_total_only_when_provider_fills_values(self):
        data = copy.deepcopy(demo_engagement())
        data["pricing"]["items"] = [
            {"description": "Auditoria", "quantity": 2, "unit_price": 100},
        ]
        data["pricing"]["discount"] = 10
        data["pricing"]["taxes_or_fees"] = 5
        report = build_engagement_report(data)
        self.assertEqual(report["pricing"]["subtotal"], 200)
        self.assertEqual(report["pricing"]["total"], 195)


if __name__ == "__main__":
    unittest.main()
