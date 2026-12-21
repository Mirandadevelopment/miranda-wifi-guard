import json
import tempfile
import unittest
from pathlib import Path

from miranda_wifi_guard.cli import main


class CliTests(unittest.TestCase):
    def test_demo_exports_all_formats_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "reports"
            history = Path(tmp) / "history.json"
            code = main([
                "audit", "--demo",
                "--output-dir", str(output),
                "--history", str(history),
            ])
            self.assertEqual(code, 0)
            for name in ("dashboard.html", "audit.json", "networks.csv", "plano-de-correcao.md"):
                self.assertTrue((output / name).exists(), name)
            audit = json.loads((output / "audit.json").read_text(encoding="utf-8"))
            self.assertEqual(audit["summary"]["networks"], 4)
            self.assertTrue(audit["correction_plan"])
            self.assertEqual(len(json.loads(history.read_text(encoding="utf-8"))), 1)

            code = main([
                "audit", "--demo",
                "--output-dir", str(output),
                "--history", str(history),
            ])
            self.assertEqual(code, 0)
            audit = json.loads((output / "audit.json").read_text(encoding="utf-8"))
            self.assertTrue(audit["comparison"]["available"])
            self.assertEqual(len(audit["trend"]), 2)

    def test_sample_and_history_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "sample.json"
            self.assertEqual(main(["sample", "--output", str(sample)]), 0)
            self.assertIn("networks", json.loads(sample.read_text(encoding="utf-8")))
            self.assertEqual(main(["history", "--history", str(Path(tmp) / "missing.json")]), 0)


if __name__ == "__main__":
    unittest.main()
