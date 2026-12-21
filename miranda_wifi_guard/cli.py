"""Interface de linha de comando do Miranda Wi-Fi Guard."""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .core import build_audit
from .demo import demo_networks
from .engagement import (
    EngagementError, build_engagement_report, demo_engagement, engagement_template,
    load_engagement, render_authorization_markdown, render_engagement_html,
    render_executive_markdown, render_proposal_markdown, render_technical_markdown,
    validate_engagement,
)
from .history import DEFAULT_HISTORY, append_history, compare_audits, load_history, score_trend
from .report import render_html
from .scanner import ScanError, load_networks_json, scan_visible_networks
from .storage import DEFAULT_DATA_DIR
from .updates import check_for_update
from .webapp import serve


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="miranda-wifi-guard",
        description=(
            "Auditoria defensiva de Wi-Fi para redes próprias ou autorizadas. "
            "Não quebra senhas e não invade redes."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    audit = subparsers.add_parser("audit", help="auditar redes e gerar dashboard")
    source = audit.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="usar redes fictícias de demonstração")
    source.add_argument("--input", metavar="ARQUIVO.json", help="importar inventário JSON")
    source.add_argument(
        "--scan",
        action="store_true",
        help="listar redes reais visíveis (netsh no Windows, nmcli no Linux), sem conectar",
    )
    audit.add_argument("--output-dir", default="reports", help="pasta dos relatórios")
    audit.add_argument("--history", default=str(DEFAULT_HISTORY), help="arquivo de histórico local")
    audit.add_argument("--no-history", action="store_true", help="não gravar histórico")
    audit.add_argument(
        "--fail-under",
        type=int,
        metavar="SCORE",
        help="retornar código 2 se o score médio ficar abaixo deste valor",
    )

    history = subparsers.add_parser("history", help="mostrar tendência das auditorias")
    history.add_argument("--history", default=str(DEFAULT_HISTORY), help="arquivo de histórico local")
    history.add_argument("--json", action="store_true", help="imprimir JSON")

    sample = subparsers.add_parser("sample", help="imprimir um JSON de exemplo editável")
    sample.add_argument("--output", help="salvar em arquivo em vez de imprimir")

    engagement = subparsers.add_parser(
        "engagement", help="gerenciar engajamento autorizado e relatórios profissionais"
    )
    source = engagement.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="gerar demonstração fictícia rotulada")
    source.add_argument("--input", metavar="ENGAJAMENTO.json", help="arquivo JSON do cliente autorizado")
    source.add_argument("--template", action="store_true", help="gerar modelo editável sem cliente real")
    engagement.add_argument("--output-dir", default="reports-profissional", help="pasta dos relatórios")
    engagement.add_argument("--output", help="arquivo de saída para --template")
    engagement.add_argument("--validate-only", action="store_true", help="somente validar autorização e escopo")

    serve_cmd = subparsers.add_parser(
        "serve", help="abrir o sistema local no navegador (127.0.0.1)"
    )
    serve_cmd.add_argument("--port", type=int, default=8765, help="porta local (padrão 8765)")
    serve_cmd.add_argument("--data-dir", default=str(DEFAULT_DATA_DIR), help="pasta de dados locais")
    serve_cmd.add_argument("--no-browser", action="store_true", help="não abrir o navegador automaticamente")

    update_cmd = subparsers.add_parser(
        "check-update",
        help="verificar se há versão nova nas Releases do GitHub (não baixa nada)",
    )
    update_cmd.add_argument("--json", action="store_true", help="imprimir JSON")
    update_cmd.add_argument(
        "--quiet", action="store_true",
        help="só avisar se houver versão nova (usado pelo INICIAR.bat)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "audit":
            return _run_audit(args)
        if args.command == "history":
            return _run_history(args)
        if args.command == "sample":
            return _run_sample(args)
        if args.command == "engagement":
            return _run_engagement(args)
        if args.command == "check-update":
            return _run_check_update(args)
        if args.command == "serve":
            return serve(port=args.port, data_dir=args.data_dir,
                         open_browser=not args.no_browser)
    except (ScanError, EngagementError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    return 1


def _run_audit(args: argparse.Namespace) -> int:
    if args.demo:
        networks = demo_networks()
        source = "DEMO FICTÍCIA (não são redes reais)"
        source_kind = "demo"
    elif args.input:
        networks = load_networks_json(args.input)
        source = f"JSON importado: {args.input}"
        source_kind = "input"
    else:
        networks, source = scan_visible_networks()
        source_kind = "real_scan"

    audit = build_audit(networks, source, source_kind=source_kind)
    previous_history = load_history(args.history)
    previous = previous_history[-1] if previous_history else None
    audit["comparison"] = compare_audits(audit, previous)
    audit["correction_plan"] = _correction_plan(audit)

    if args.no_history:
        history = previous_history + [audit]
    else:
        history = append_history(audit, args.history)
    audit["trend"] = score_trend(history)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "audit.json"
    html_path = output_dir / "dashboard.html"
    csv_path = output_dir / "networks.csv"
    plan_path = output_dir / "plano-de-correcao.md"

    json_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    html_path.write_text(render_html(audit, history), encoding="utf-8")
    csv_path.write_text(_networks_csv(audit), encoding="utf-8")
    plan_path.write_text(_correction_plan_markdown(audit), encoding="utf-8")

    summary = audit["summary"]
    print("Miranda Wi-Fi Guard · auditoria defensiva concluída")
    if audit.get("is_real_scan"):
        print("FONTE: REDES REAIS visíveis neste computador (somente leitura, sem conectar).")
    elif audit.get("is_demo"):
        print("FONTE: DEMO FICTÍCIA. Estas redes não existem; rode audit --scan para ver redes reais.")
    print(f"Fonte: {audit.get('source')}")
    print(f"Redes analisadas: {summary['networks']} ponto(s) de acesso · {summary.get('unique_ssids', summary['networks'])} SSID(s)")
    connected = summary.get("connected_networks") or []
    if connected:
        print(f"Conectado agora em: {', '.join(connected)}")
    print(
        "Vulnerabilidades de configuração: "
        f"{summary.get('open_networks', 0)} aberta(s), "
        f"{summary.get('weak_networks', 0)} fraca(s) no total, "
        f"{summary.get('wpa2_without_wpa3', 0)} só WPA2, "
        f"{summary.get('unknown_security', 0)} desconhecida(s), "
        f"WPS não verificado em {summary.get('wps_unverified', 0)}."
    )
    print("Redes encontradas (conectada primeiro, depois sinal):")
    for item in audit["results"][:15]:
        net = item["network"]
        mark = " [CONECTADA]" if net.get("connected") else ""
        signal = f"{net['signal']}%" if net.get("signal") is not None else "sinal ?"
        channel = net.get("channel") if net.get("channel") is not None else "?"
        print(
            f"  - {net['ssid']}{mark} · {signal} · canal {channel} · "
            f"{net.get('authentication') or net['security']} / {net.get('encryption') or 'criptografia ?'} · "
            f"score {item['score']}/100"
        )
    if len(audit["results"]) > 15:
        print(f"  ... e mais {len(audit['results']) - 15} no dashboard.")
    print(f"Score médio: {summary['average_score']}/100 · nota {summary['grade']} · risco {summary['risk']}")
    delta = audit["comparison"].get("score_delta")
    if delta is not None:
        print(f"Variação desde a última auditoria: {delta:+d} ponto(s)")
    print(f"Dashboard: {html_path}")
    print(f"JSON: {json_path}")
    print(f"CSV: {csv_path}")
    print(f"Plano de correção: {plan_path}")
    if args.fail_under is not None and summary["average_score"] < args.fail_under:
        print(f"Score abaixo do limite definido: {args.fail_under}", file=sys.stderr)
        return 2
    return 0


def _correction_plan(audit: dict[str, Any]) -> list[dict[str, Any]]:
    plan = []
    for index, item in enumerate(audit.get("priority_actions", []), start=1):
        plan.append({
            "step": index,
            "ssid": item["ssid"],
            "severity": item["severity"],
            "problem": item["title"],
            "action": item["action"],
            "verify": "Rode a auditoria novamente e confira se o alerta sumiu e o score subiu.",
        })
    if not plan:
        plan.append({
            "step": 1,
            "ssid": "Todas",
            "severity": "info",
            "problem": "Manutenção preventiva",
            "action": "Atualize o firmware, revise aparelhos conectados e mantenha senha longa e única.",
            "verify": "Repita a auditoria mensalmente e acompanhe a tendência.",
        })
    return plan


def _correction_plan_markdown(audit: dict[str, Any]) -> str:
    lines = [
        "# Plano de correção · Miranda Wi-Fi Guard",
        "",
        "Use apenas em rede própria ou autorizada.",
        "",
    ]
    for item in audit["correction_plan"]:
        lines.extend([
            f"## {item['step']}. {item['problem']} · {item['ssid']}",
            "",
            f"- Severidade: {item['severity']}",
            f"- Ação: {item['action']}",
            f"- Verificação: {item['verify']}",
            "",
        ])
    lines.append("Autor: Allan Miranda, como Mirandadeveloper.")
    return "\n".join(lines) + "\n"


def _networks_csv(audit: dict[str, Any]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["ssid", "bssid", "connected", "score", "grade", "risk", "security", "authentication", "encryption", "radio_type", "wps", "signal", "channel", "frequency_mhz", "receive_rate_mbps", "transmit_rate_mbps"])
    for result in audit["results"]:
        network = result["network"]
        writer.writerow([
            network["ssid"], network["bssid"], network.get("connected", False),
            result["score"], result["grade"], result["risk"], network["security"],
            network.get("authentication", ""), network.get("encryption", ""),
            network.get("radio_type", ""), network["wps"], network["signal"],
            network["channel"], network["frequency_mhz"],
            network.get("receive_rate_mbps"), network.get("transmit_rate_mbps"),
        ])
    return buffer.getvalue()


def _run_history(args: argparse.Namespace) -> int:
    trend = score_trend(load_history(args.history))
    if args.json:
        print(json.dumps(trend, ensure_ascii=False, indent=2))
        return 0
    if not trend:
        print("Nenhuma auditoria no histórico ainda.")
        return 0
    for item in trend:
        print(f"{item['generated_at']} · {item['score']}/100 · {item['networks']} rede(s) · {item['source']}")
    return 0


def _run_sample(args: argparse.Namespace) -> int:
    payload = {
        "networks": [
            {
                "ssid": "MinhaRede-5G",
                "bssid": "AA:BB:CC:DD:EE:FF",
                "signal": 78,
                "channel": 44,
                "frequency_mhz": 5220,
                "security": "WPA3",
                "wps": False,
                "vendor": "Modelo do roteador",
                "notes": "Rede própria",
            }
        ]
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Exemplo salvo em {args.output}")
    else:
        print(text, end="")
    return 0


def _run_engagement(args: argparse.Namespace) -> int:
    if args.template:
        text = json.dumps(engagement_template(), ensure_ascii=False, indent=2) + "\n"
        if args.output:
            Path(args.output).write_text(text, encoding="utf-8")
            print(f"Modelo de engajamento salvo em {args.output}")
        else:
            print(text, end="")
        return 0

    data = demo_engagement() if args.demo else load_engagement(args.input)
    errors = validate_engagement(data)
    if errors:
        raise EngagementError("engajamento incompleto: " + "; ".join(errors))
    if args.validate_only:
        label = "demonstração fictícia" if data.get("fictitious_demo") else "engajamento real"
        print(f"Validação aprovada: {label}, autorização e escopo consistentes.")
        return 0

    report = build_engagement_report(data)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "engajamento.json": json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        "relatorio-engajamento.json": json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        "relatorio-executivo.html": render_engagement_html(report, executive=True),
        "relatorio-executivo.md": render_executive_markdown(report),
        "relatorio-tecnico.html": render_engagement_html(report),
        "relatorio-tecnico.md": render_technical_markdown(report),
        "proposta-comercial.md": render_proposal_markdown(data, report),
        "termo-autorizacao.md": render_authorization_markdown(data),
    }
    for name, content in files.items():
        (output_dir / name).write_text(content, encoding="utf-8")

    summary = report["audit"]["summary"]
    print("Miranda Wi-Fi Guard · engajamento autorizado processado")
    if report["fictitious_demo"]:
        print("DEMONSTRAÇÃO FICTÍCIA: cliente, redes e autorização não são reais.")
    print(f"Cliente: {report['client'].get('company')}")
    print(f"Score médio: {summary['average_score']}/100 · risco {summary['risk']}")
    print(f"Achados: {len(report['findings'])} · checklist não conforme: {report['checklist_summary'].get('nao_conforme', 0)}")
    if report["retest"].get("available") and "score_delta" in report["retest"]:
        print(f"Reteste: {report['retest']['score_before']}/100 -> {report['retest']['score_after']}/100 ({report['retest']['score_delta']:+d})")
    else:
        print("Reteste: pendente")
    print(f"Relatórios profissionais: {output_dir}")
    return 0


def _run_check_update(args: argparse.Namespace) -> int:
    result = check_for_update()
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("ok") else 1
    if not result.get("ok"):
        if not args.quiet:
            print(f"Miranda Wi-Fi Guard v{result['current_version']}")
            print(result.get("error", "Não consegui verificar atualização agora."))
            print(f"Confira manualmente: {result['releases_url']}")
        return 1
    if result.get("update_available"):
        print("=" * 60)
        print(f"  VERSAO NOVA DISPONIVEL: v{result['latest_version']} "
              f"(voce esta na v{result['current_version']})")
        print("  Nada foi baixado automaticamente.")
        print(f"  Novidades e download: {result['release_url']}")
        print("=" * 60)
        return 0
    if not args.quiet:
        print(f"Miranda Wi-Fi Guard v{result['current_version']} · "
              "voce ja esta na versao mais recente publicada.")
    return 0
