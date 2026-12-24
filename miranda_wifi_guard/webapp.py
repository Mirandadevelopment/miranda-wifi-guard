"""Servidor web local do Miranda Wi-Fi Guard (somente biblioteca padrão).

Escuta apenas em 127.0.0.1, sem CDN e sem enviar dados para fora.
API JSON interna: status, scan, history, clients, report, tests, checklist
e update (consulta pública de release no GitHub, só quando pedida).
Somente leitura de metadados Wi-Fi e auditoria autorizada: não descobre
nem testa senha, não conecta nem invade rede alguma.
Autor: Allan Miranda (Mirandadeveloper).
"""

from __future__ import annotations

import json
import mimetypes
import re
import threading
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, unquote, urlparse

from . import __version__
from .core import build_audit
from .defensive_tests import run_defensive_tests
from .demo import demo_networks
from .engagement import (
    EngagementError, build_engagement_report, default_checklist,
    engagement_template, merge_template, render_engagement_html,
    render_executive_markdown, render_technical_markdown,
)
from .history import compare_audits, score_trend
from .scanner import ScanError, scan_visible_networks, scanner_status
from .storage import DEFAULT_DATA_DIR, LocalStore
from .updates import CHANGELOG_URL, RELEASES_URL, REPO_URL, check_for_update
from .webui import render_app

MAX_BODY = 1_000_000


def network_key(result: dict[str, Any]) -> str:
    network = result.get("network", {})
    return f"{network.get('bssid', '')}|{network.get('ssid', '')}".lower()


class GuardApp:
    """Lógica da API, separada do HTTP para testar sem rede externa."""

    def __init__(
        self,
        store: LocalStore | None = None,
        scan_fn: Callable[[], tuple[list, str]] | None = None,
        ping_fn: Callable[[], dict[str, Any]] | None = None,
        update_fn: Callable[[], dict[str, Any]] | None = None,
    ):
        self.store = store or LocalStore()
        self.scan_fn = scan_fn or scan_visible_networks
        self.ping_fn = ping_fn
        self.update_fn = update_fn or check_for_update

    # -------------------------------------------------------------- API
    def status(self) -> dict[str, Any]:
        return {
            "ok": True,
            "tool": "Miranda Wi-Fi Guard",
            "author": "Allan Miranda (Mirandadeveloper)",
            "version": __version__,
            "repo_url": REPO_URL,
            "releases_url": RELEASES_URL,
            "changelog_url": CHANGELOG_URL,
            "scanner": scanner_status(),
            "default_checklist": default_checklist(),
            "counts": {
                "scans": len(self.store.scans()),
                "clients": len(self.store.clients()),
                "reports": len(self.store.reports()),
            },
            "local_only": True,
        }

    def check_update(self) -> dict[str, Any]:
        # Consulta pública ao GitHub somente quando a pessoa pede.
        # Nunca baixa nem substitui código automaticamente.
        return self.update_fn()

    def scan(self, mode: str = "real") -> dict[str, Any]:
        if mode == "demo":
            networks = demo_networks()
            source, source_kind = "DEMO FICTÍCIA (não são redes reais)", "demo"
        else:
            try:
                networks, source = self.scan_fn()
            except ScanError as exc:
                return {
                    "ok": False, "error": str(exc),
                    "diagnostics": exc.diagnostics,
                    "scanner": scanner_status(),
                }
            source_kind = "real_scan"
            if not networks:
                from .scanner import zero_network_diagnostics
                return {
                    "ok": False,
                    "error": "O scanner retornou zero redes neste computador.",
                    "diagnostics": zero_network_diagnostics(),
                    "scanner": scanner_status(),
                }
        audit = build_audit(networks, source, source_kind=source_kind)
        previous = self.store.last_scan(source_kind)
        audit["comparison"] = compare_audits(audit, previous)
        self.store.add_scan(audit)
        audit["trend"] = score_trend(self.store.scans())
        return {
            "ok": True, "audit": audit, "trend": audit["trend"],
            "checklist": self.store.checklist_state(),
        }

    def history(self, full: bool = False) -> dict[str, Any]:
        scans = self.store.scans()
        payload: dict[str, Any] = {
            "ok": True,
            "trend": score_trend(scans),
            "last_audit": scans[-1] if scans else None,
            "checklist": self.store.checklist_state(),
            "scans_summary": [
                {
                    "generated_at": item.get("generated_at", ""),
                    "source_kind": item.get("source_kind", ""),
                    "is_demo": bool(item.get("is_demo")),
                    "networks": item.get("summary", {}).get("networks", 0),
                    "score": item.get("summary", {}).get("average_score", 0),
                }
                for item in scans
            ],
        }
        if full:
            payload["scans"] = scans
        return payload

    def run_tests(self, key: str) -> dict[str, Any]:
        audit = self.store.last_scan()
        if not audit:
            return {"ok": False, "error": "Faça um scan antes de rodar os testes defensivos."}
        result = next((r for r in audit["results"] if network_key(r) == key), None)
        if result is None:
            return {"ok": False, "error": "Rede selecionada não está no último scan. Escaneie de novo."}
        outcome = run_defensive_tests(result, audit["results"], ping_fn=self.ping_fn)
        return {"ok": True, **outcome}

    def set_checklist(self, payload: dict[str, Any]) -> dict[str, Any]:
        key = str(payload.get("network_key") or "")
        item = str(payload.get("item_id") or "")
        if not key or not item:
            return {"ok": False, "error": "network_key e item_id são obrigatórios."}
        items = self.store.set_checklist_item(key, item, bool(payload.get("done")))
        return {"ok": True, "items": items}

    # ---------------------------------------------------------- clientes
    def list_clients(self) -> dict[str, Any]:
        return {"ok": True, "clients": self.store.clients()}

    def save_client(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not str(payload.get("company") or "").strip():
            return {"ok": False, "error": "Informe a empresa/cliente para salvar."}
        client = self.store.upsert_client(payload)
        return {"ok": True, "client": client}

    def generate_report(self, payload: dict[str, Any]) -> dict[str, Any]:
        client = self.store.get_client(str(payload.get("client_id") or ""))
        if client is None:
            return {"ok": False, "errors": ["Cliente não encontrado. Salve o cliente primeiro."]}
        audit = self.store.last_scan()
        if not audit:
            return {"ok": False, "errors": ["Faça um scan antes de gerar o relatório."]}
        keys = [str(k) for k in payload.get("network_keys") or []]
        selected = [r for r in audit["results"] if network_key(r) in keys]
        if not selected:
            return {"ok": False, "errors": ["Selecione ao menos uma rede do escopo no último scan."]}
        mode = str(payload.get("mode") or "initial")
        networks = [dict(r["network"]) for r in selected]

        if mode == "retest" and client.get("selected_networks"):
            initial_networks = client["selected_networks"]
            retest_networks = networks
        else:
            initial_networks = networks
            retest_networks = client.get("retest_networks") or []
            client["selected_networks"] = networks
        if mode == "retest":
            client["retest_networks"] = networks
        self.store.upsert_client(client)

        if audit.get("is_demo"):
            # Demo fictícia completa campos vazios com dados fictícios rotulados,
            # para Allan conhecer o fluxo sem fingir cliente real.
            client = dict(client)
            client.setdefault("company", "Cliente Fictício de Demonstração")
            if not client.get("company"):
                client["company"] = "Cliente Fictício de Demonstração"
            if not client.get("responsible_name"):
                client["responsible_name"] = "Responsável Fictício"
        engagement = self._engagement_from_client(
            client, initial_networks, retest_networks,
            fictitious=bool(audit.get("is_demo")),
        )
        try:
            report = build_engagement_report(engagement)
        except EngagementError as exc:
            message = str(exc)
            errors = [part.strip() for part in message.split(":", 1)[-1].split(";") if part.strip()]
            return {"ok": False, "errors": errors or [message]}

        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        folder = self.store.reports_dir / client["id"] / stamp
        folder.mkdir(parents=True, exist_ok=True)
        files = {
            "relatorio-executivo.html": ("Relatório executivo (HTML)",
                                         render_engagement_html(report, executive=True)),
            "relatorio-tecnico.html": ("Relatório técnico (HTML)",
                                       render_engagement_html(report)),
            "relatorio-executivo.md": ("Relatório executivo (Markdown)",
                                       render_executive_markdown(report)),
            "relatorio-tecnico.md": ("Relatório técnico (Markdown)",
                                     render_technical_markdown(report)),
            "relatorio.json": ("Relatório completo (JSON)",
                               json.dumps(report, ensure_ascii=False, indent=2) + "\n"),
            "plano-de-correcao.md": ("Plano de correção (Markdown)",
                                     self._correction_plan_markdown(report)),
        }
        file_links = []
        for name, (label, content) in files.items():
            (folder / name).write_text(content, encoding="utf-8")
            relative = f"{client['id']}/{stamp}/{name}"
            file_links.append({"name": name, "label": label, "url": f"/api/reports/{relative}"})
        meta = {
            "client_id": client["id"], "company": client.get("company", ""),
            "generated_at": report["generated_at"], "mode": mode,
            "fictitious_demo": report["fictitious_demo"],
            "score": report["audit"]["summary"]["average_score"],
            "files": [item["url"] for item in file_links],
        }
        self.store.add_report(meta)
        return {
            "ok": True,
            "fictitious_demo": report["fictitious_demo"],
            "summary": report["audit"]["summary"],
            "findings_count": len(report["findings"]),
            "correction_plan": report["correction_plan"],
            "retest": {
                key: report["retest"].get(key)
                for key in ("available", "status", "score_before", "score_after",
                            "score_delta", "resolved", "persistent", "new")
                if key in report["retest"]
            },
            "files": file_links,
        }

    def _engagement_from_client(
        self, client: dict[str, Any], networks: list[dict[str, Any]],
        retest_networks: list[dict[str, Any]], *, fictitious: bool,
    ) -> dict[str, Any]:
        authorization = client.get("authorization") or {}
        checklist_statuses = client.get("checklist") or {}
        checklist = []
        for item in default_checklist():
            item = dict(item)
            status = checklist_statuses.get(item["id"])
            if status in {"conforme", "nao_conforme", "nao_verificado", "nao_aplicavel"}:
                item["status"] = status
            checklist.append(item)
        data = merge_template({
            "fictitious_demo": fictitious,
            "engagement": {
                "id": f"MWG-{client['id']}",
                "title": "Auditoria autorizada de Wi-Fi",
                "status": "em_reteste" if retest_networks else "em_execucao",
                "created_at": client.get("created_at", ""),
                "auditor": "Allan Miranda (Mirandadeveloper)",
            },
            "client": {
                "company": client.get("company", ""),
                "city": client.get("city", ""),
                "contact_email": client.get("contact_email", ""),
                "contact_phone": client.get("contact_phone", ""),
            },
            "responsible": {
                "name": client.get("responsible_name", ""),
                "role": client.get("responsible_role", ""),
            },
            "authorization": {
                "written": bool(authorization.get("written")),
                "document_reference": authorization.get("document_reference", ""),
                "signed_by": authorization.get("signed_by") or client.get("responsible_name", ""),
                "valid_from": authorization.get("valid_from", ""),
                "valid_until": authorization.get("valid_until", ""),
                "scope_notes": "Somente as redes selecionadas do scan neste sistema local.",
            },
            "scope": {
                "ssids": sorted({n.get("ssid", "") for n in networks if n.get("ssid")}),
                "bssids": sorted({n.get("bssid", "") for n in networks if n.get("bssid")}),
                "exclusions": ["Qualquer rede fora das selecionadas, vizinhos e terceiros"],
            },
            "assets": [
                {
                    "id": f"ATIVO-{index:02d}", "type": "roteador/ponto de acesso",
                    "vendor_model": n.get("vendor") or "não informado",
                    "location": client.get("city", ""),
                    "ssid": n.get("ssid", ""), "bssid": n.get("bssid", ""),
                    "status": "em_escopo",
                }
                for index, n in enumerate(networks, start=1)
            ],
            "networks": networks,
            "checklist": checklist,
            "retest": {"networks": retest_networks, "checklist": [], "notes": ""},
            "notes": "Gerado pelo sistema local Miranda Wi-Fi Guard.",
        })
        # merge_template parte do modelo; garante campos calculados acima
        data["networks"] = networks
        data["retest"] = {"networks": retest_networks, "checklist": [], "notes": ""}
        return data

    @staticmethod
    def _correction_plan_markdown(report: dict[str, Any]) -> str:
        lines = ["# Plano de correção · Miranda Wi-Fi Guard", "",
                 "Use apenas em rede própria ou autorizada.", ""]
        if report.get("fictitious_demo"):
            lines += ["> **DEMONSTRAÇÃO FICTÍCIA.** Cliente e redes não são reais.", ""]
        for item in report.get("correction_plan", []):
            lines += [
                f"## {item['step']}. {item['asset']} · {item['finding_id']}",
                f"- Severidade: {item['severity']}",
                f"- Ação: {item['action']}",
                f"- Verificação: {item['verify']}", "",
            ]
        lines.append("Autor: Allan Miranda, como Mirandadeveloper.")
        return "\n".join(lines) + "\n"

    def report_file(self, relative: str) -> Path | None:
        base = self.store.reports_dir.resolve()
        candidate = (base / unquote(relative)).resolve()
        if base not in candidate.parents and candidate != base:
            return None
        return candidate if candidate.is_file() else None


# ------------------------------------------------------------------ HTTP

def make_handler(app: GuardApp) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = f"MirandaWiFiGuard/{__version__}"

        def log_message(self, *args: Any) -> None:  # silêncio no terminal
            pass

        def _host_ok(self) -> bool:
            host = (self.headers.get("Host") or "").split(":")[0].strip().lower()
            return host in {"127.0.0.1", "localhost", "::1", ""}

        def _mutation_ok(self) -> bool:
            # Anti CSRF/DNS-rebinding: browser POST always sends Origin;
            # form posts are cross-site. Local tools without Origin stay ok.
            if not self._host_ok():
                return False
            if self.headers.get("Sec-Fetch-Site") not in (None, "same-origin", "none"):
                return False
            origin = self.headers.get("Origin")
            if not origin:
                return True
            parsed = urlparse(origin)
            return parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost"}

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, payload: dict[str, Any], status: int = 200) -> None:
            self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                       "application/json; charset=utf-8")

        def _body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length") or 0)
            if length < 0 or length > MAX_BODY:
                raise ValueError("corpo da requisição grande demais")
            raw = self.rfile.read(length) if length else b"{}"
            data = json.loads(raw.decode("utf-8") or "{}")
            if not isinstance(data, dict):
                raise ValueError("JSON precisa ser um objeto")
            return data

        def do_GET(self) -> None:
            if not self._host_ok():
                return self._json({"ok": False, "error": "host não local"}, 403)
            parsed = urlparse(self.path)
            path, query = parsed.path, parse_qs(parsed.query)
            try:
                if path in {"/", "/index.html"}:
                    return self._send(200, render_app().encode("utf-8"),
                                      "text/html; charset=utf-8")
                if path == "/api/status":
                    return self._json(app.status())
                if path == "/api/update":
                    return self._json(app.check_update())
                if path == "/api/history":
                    return self._json(app.history(full=query.get("full") == ["1"]))
                if path == "/api/clients":
                    return self._json(app.list_clients())
                if path.startswith("/api/reports/"):
                    file_path = app.report_file(path.removeprefix("/api/reports/"))
                    if file_path is None:
                        return self._json({"ok": False, "error": "relatório não encontrado"}, 404)
                    content_type = mimetypes.guess_type(file_path.name)[0] or "text/plain"
                    return self._send(200, file_path.read_bytes(),
                                      f"{content_type}; charset=utf-8")
                return self._json({"ok": False, "error": "rota não encontrada"}, 404)
            except Exception as exc:  # nunca derruba o servidor local
                return self._json({"ok": False, "error": str(exc)}, 500)

        def do_POST(self) -> None:
            if not self._mutation_ok():
                return self._json({"ok": False, "error": "host não local"}, 403)
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                return self._json({"ok": False, "error": "content-type deve ser application/json"}, 415)
            path = urlparse(self.path).path
            try:
                payload = self._body()
                if path == "/api/scan":
                    return self._json(app.scan(str(payload.get("mode") or "real")))
                if path == "/api/tests":
                    return self._json(app.run_tests(str(payload.get("network_key") or "")))
                if path == "/api/checklist":
                    return self._json(app.set_checklist(payload))
                if path == "/api/clients":
                    return self._json(app.save_client(payload))
                if path == "/api/report":
                    return self._json(app.generate_report(payload))
                return self._json({"ok": False, "error": "rota não encontrada"}, 404)
            except (ValueError, json.JSONDecodeError) as exc:
                return self._json({"ok": False, "error": str(exc)}, 400)
            except Exception as exc:
                return self._json({"ok": False, "error": str(exc)}, 500)

    return Handler


def make_server(
    port: int = 8765,
    data_dir: str | Path = DEFAULT_DATA_DIR,
    app: GuardApp | None = None,
) -> ThreadingHTTPServer:
    """Cria servidor só em 127.0.0.1; se a porta estiver ocupada, tenta as próximas."""
    guard_app = app or GuardApp(store=LocalStore(data_dir))
    handler = make_handler(guard_app)
    if port == 0:
        return ThreadingHTTPServer(("127.0.0.1", 0), handler)
    last_error: OSError | None = None
    for candidate in range(port, port + 21):
        try:
            return ThreadingHTTPServer(("127.0.0.1", candidate), handler)
        except OSError as exc:
            last_error = exc
    raise OSError(f"nenhuma porta livre entre {port} e {port + 20}") from last_error


def serve(port: int = 8765, data_dir: str | Path = DEFAULT_DATA_DIR,
          open_browser: bool = True) -> int:
    server = make_server(port=port, data_dir=data_dir)
    actual_port = server.server_address[1]
    url = f"http://127.0.0.1:{actual_port}/"
    print("Miranda Wi-Fi Guard · sistema local no ar")
    print(f"Abra no navegador: {url}")
    print("Somente neste computador. Para encerrar, pressione Ctrl+C nesta janela.")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSistema encerrado. Dados locais preservados.")
    finally:
        server.server_close()
    return 0
