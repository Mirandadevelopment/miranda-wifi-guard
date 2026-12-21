"""Testes de controle de versões, changelog e verificação de atualização."""

from __future__ import annotations

import re
import unittest
import urllib.error
from pathlib import Path

from miranda_wifi_guard import __version__
from miranda_wifi_guard.updates import (
    check_for_update, compare_versions, is_newer, parse_version,
)
from miranda_wifi_guard.webapp import GuardApp
from miranda_wifi_guard.webui import render_app

ROOT = Path(__file__).resolve().parents[1]


class VersionCompareTest(unittest.TestCase):
    def test_parse_valid_and_invalid(self):
        self.assertIsNotNone(parse_version("0.4.0"))
        self.assertIsNotNone(parse_version("v1.2.3"))
        self.assertIsNotNone(parse_version("1.0.0-beta.1"))
        for invalid in ("", "abc", "1.2", "v1", "1.2.3.4", None):
            self.assertIsNone(parse_version(invalid), invalid)

    def test_compare_semver(self):
        self.assertEqual(compare_versions("0.4.0", "0.4.0"), 0)
        self.assertEqual(compare_versions("v0.4.0", "0.4.0"), 0)
        self.assertEqual(compare_versions("0.4.1", "0.4.0"), 1)
        self.assertEqual(compare_versions("0.5.0", "0.4.9"), 1)
        self.assertEqual(compare_versions("1.0.0", "0.99.99"), 1)
        self.assertEqual(compare_versions("0.4.0", "0.4.1"), -1)
        self.assertEqual(compare_versions("0.10.0", "0.9.0"), 1)
        self.assertIsNone(compare_versions("lixo", "0.4.0"))

    def test_prerelease_is_smaller_than_release(self):
        self.assertEqual(compare_versions("1.0.0-beta.1", "1.0.0"), -1)
        self.assertEqual(compare_versions("1.0.0-beta.2", "1.0.0-beta.10"), -1)
        self.assertTrue(is_newer("0.5.0", "0.4.0"))
        self.assertFalse(is_newer("0.4.0", "0.4.0"))
        self.assertFalse(is_newer("0.3.9", "0.4.0"))


class CheckUpdateTest(unittest.TestCase):
    def _release(self, tag="v0.5.0"):
        return {
            "tag_name": tag,
            "name": f"Miranda Wi-Fi Guard {tag}",
            "body": "Novidades da versão.",
            "html_url": f"https://github.com/Mirandadevelopment/"
                        f"miranda-wifi-guard/releases/tag/{tag}",
            "published_at": "2026-12-28T12:00:00Z",
        }

    def test_new_version_available_without_auto_download(self):
        result = check_for_update("0.4.0", fetch_fn=lambda: self._release())
        self.assertTrue(result["ok"])
        self.assertTrue(result["update_available"])
        self.assertEqual(result["latest_version"], "0.5.0")
        self.assertFalse(result["auto_download"])
        self.assertIn("releases/tag/v0.5.0", result["release_url"])
        self.assertIn("Novidades", result["notes"])

    def test_already_latest(self):
        result = check_for_update("0.4.0", fetch_fn=lambda: self._release("v0.4.0"))
        self.assertTrue(result["ok"])
        self.assertFalse(result["update_available"])

    def test_no_release_yet_is_friendly(self):
        def fetch():
            raise urllib.error.HTTPError("url", 404, "not found", None, None)
        result = check_for_update("0.4.0", fetch_fn=fetch)
        self.assertFalse(result["ok"])
        self.assertFalse(result["update_available"])
        self.assertIn("Ainda não há release", result["error"])

    def test_offline_is_friendly_and_downloads_nothing(self):
        def fetch():
            raise urllib.error.URLError("sem rede")
        result = check_for_update("0.4.0", fetch_fn=fetch)
        self.assertFalse(result["ok"])
        self.assertIn("Nada foi baixado", result["error"])

    def test_unexpected_tag_and_foreign_url_are_contained(self):
        release = self._release("versao-final")
        release["html_url"] = "https://example.com/malware.zip"
        result = check_for_update("0.4.0", fetch_fn=lambda: release)
        self.assertFalse(result["ok"])
        release = self._release("v9.9.9")
        release["html_url"] = "https://example.com/malware.zip"
        result = check_for_update("0.4.0", fetch_fn=lambda: release)
        self.assertTrue(result["release_url"].startswith(
            "https://github.com/Mirandadevelopment/miranda-wifi-guard/releases"))


class ChangelogAndSingleSourceTest(unittest.TestCase):
    def test_changelog_covers_all_versions_with_real_dates(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for version, date in (("0.1.0", "2026-12-20"), ("0.2.0", "2026-12-20"),
                              ("0.3.0", "2026-12-21"), ("0.4.0", "2026-12-21")):
            self.assertIn(f"## [{version}] - {date}", text)
        self.assertIn("## [Não lançado]", text)
        self.assertIn("Allan Miranda", text)

    def test_version_single_source(self):
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('dynamic = ["version"]', pyproject)
        self.assertIn('attr = "miranda_wifi_guard.__version__"', pyproject)
        self.assertNotRegex(pyproject, r'(?m)^version\s*=\s*"')
        self.assertRegex(__version__, r"^\d+\.\d+\.\d+$")

    def test_interface_shows_version_and_update_button(self):
        html = render_app()
        self.assertIn(f"v{__version__}", html)
        self.assertIn("Verificar atualização", html)
        self.assertIn("/api/update", html)
        self.assertIn("CHANGELOG.md", html)
        self.assertNotIn("__VERSION__", html)

    def test_app_endpoint_logic_uses_injected_checker(self):
        app = GuardApp(update_fn=lambda: {"ok": True, "update_available": False,
                                          "current_version": __version__})
        self.assertTrue(app.check_update()["ok"])
        status = app.status()
        self.assertEqual(status["version"], __version__)
        self.assertIn("releases", status["releases_url"])

    def test_iniciar_only_warns_never_replaces_files(self):
        bat = (ROOT / "INICIAR.bat").read_text(encoding="ascii")
        self.assertIn("check-update --quiet", bat)
        self.assertIn("Nada e baixado nem substituido sozinho", bat)

    def test_release_guide_exists(self):
        guide = (ROOT / "docs" / "lancamento-e-versoes.md").read_text(encoding="utf-8")
        for term in ("patch", "minor", "major", "CHANGELOG.md", "git tag",
                     "Draft a new release", "Checklist de lançamento"):
            self.assertIn(term, guide)


if __name__ == "__main__":
    unittest.main()
