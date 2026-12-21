"""Gerenciamento de engajamento autorizado de auditoria Wi-Fi.

Hacker ético, neste projeto, significa autorização escrita, escopo definido,
evidência defensiva, correção e reteste. Este módulo não descobre senha,
não captura tráfego/handshake, não explora WPS e não invade redes.
"""

from __future__ import annotations

import copy
import html
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from .core import Network, build_audit
from .demo import demo_networks

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
SEVERITY_LABEL = {
    "critical": "Crítica", "high": "Alta", "medium": "Média",
    "low": "Baixa", "info": "Informativa",
}
CHECKLIST_STATUSES = {"conforme", "nao_conforme", "nao_verificado", "nao_aplicavel"}
ENGAGEMENT_STATUSES = {
    "rascunho", "aguardando_autorizacao", "autorizado", "em_execucao",
    "aguardando_correcao", "em_reteste", "concluido", "cancelado",
}

DEFAULT_CHECKLIST = [
    ("firmware", "Firmware do roteador atualizado", "high", "Atualizar para a versão estável do fabricante e registrar a versão."),
    ("admin-credenciais", "Credenciais administrativas padrão alteradas", "critical", "Trocar usuário/senha do painel e guardar em cofre de senhas."),
    ("wps", "WPS desativado", "high", "Desativar WPS, principalmente PIN, e confirmar após reiniciar."),
    ("criptografia", "WPA3 ou transição WPA2/WPA3", "high", "Ativar WPA3 ou transição, desativando WEP/WPA/TKIP."),
    ("senha-wifi", "Senha Wi-Fi longa, única e não compartilhada indevidamente", "high", "Usar frase longa e única, diferente da senha do painel."),
    ("rede-visitas", "Rede de visitas/clientes separada", "medium", "Separar visitas e IoT da rede administrativa/interna."),
    ("gestao-remota", "Gerenciamento remoto desnecessário desativado", "high", "Desativar gestão pela internet, Telnet e serviços sem uso."),
    ("inventario", "Inventário de roteadores e aparelhos revisado", "medium", "Registrar ativos autorizados e remover aparelhos desconhecidos."),
    ("backup-config", "Backup seguro da configuração", "low", "Exportar backup protegido antes e depois das mudanças."),
    ("monitoramento", "Rotina de revisão e reteste definida", "low", "Agendar revisão periódica e reteste após correções."),
]


class EngagementError(ValueError):
    """Erro de validação do engajamento autorizado."""


def default_checklist() -> list[dict[str, Any]]:
    return [
        {
            "id": item_id, "title": title, "severity": severity,
            "status": "nao_verificado", "evidence": "", "owner": "",
            "due_date": "", "recommendation": recommendation,
            "retest_status": "pendente",
        }
        for item_id, title, severity, recommendation in DEFAULT_CHECKLIST
    ]


def engagement_template() -> dict[str, Any]:
    """Modelo editável, sem cliente real e sem preço inventado."""
    return {
        "schema_version": 1,
        "fictitious_demo": False,
        "engagement": {
            "id": "ENG-AAAA-001", "title": "Auditoria autorizada de Wi-Fi",
            "status": "aguardando_autorizacao", "created_at": "",
            "scheduled_for": "", "auditor": "Allan Miranda (Mirandadeveloper)",
        },
        "client": {
            "company": "", "trade_name": "", "document": "",
            "address": "", "city": "", "state": "", "contact_email": "",
            "contact_phone": "",
        },
        "responsible": {"name": "", "role": "", "email": "", "phone": ""},
        "authorization": {
            "written": False, "document_reference": "", "signed_by": "",
            "signed_at": "", "valid_from": "", "valid_until": "",
            "scope_notes": "Somente os ativos e redes listados neste arquivo.",
            "allowed_methods": [
                "inventário de metadados", "revisão de configuração com o responsável",
                "checklist defensivo", "relatório", "reteste autorizado",
            ],
            "prohibited_methods": [
                "descobrir ou quebrar senha", "capturar handshake ou tráfego",
                "explorar WPS", "força bruta", "acessar rede fora do escopo",
            ],
        },
        "scope": {
            "locations": [], "ssids": [], "bssids": [], "exclusions": [],
            "maintenance_window": "",
        },
        "assets": [],
        "networks": [],
        "checklist": default_checklist(),
        "pricing": {
            "currency": "BRL",
            "items": [
                {"description": "Auditoria autorizada e relatório", "quantity": 1, "unit_price": None},
                {"description": "Reteste após correção", "quantity": 1, "unit_price": None},
                {"description": "Deslocamento", "quantity": 1, "unit_price": None},
            ],
            "discount": None, "taxes_or_fees": None,
            "payment_terms": "A definir na proposta aprovada.",
            "validity_days": None,
            "notes": "Preços editáveis. Nenhum valor fechado é sugerido pela ferramenta.",
        },
        "retest": {"networks": [], "checklist": [], "notes": ""},
        "notes": "",
    }


def demo_engagement() -> dict[str, Any]:
    """Engajamento totalmente fictício, rotulado em todos os relatórios."""
    data = engagement_template()
    today = date.today().isoformat()
    data["fictitious_demo"] = True
    data["engagement"].update({
        "id": "DEMO-FICTICIO-001",
        "title": "Demonstração fictícia para provedor local",
        "status": "em_reteste", "created_at": today, "scheduled_for": today,
    })
    data["client"].update({
        "company": "Provedor Exemplo Fictício LTDA",
        "trade_name": "Exemplo Net (fictício)", "city": "Cidade Exemplo",
        "state": "RJ", "contact_email": "contato@example.invalid",
    })
    data["responsible"].update({
        "name": "Responsável Fictício", "role": "Gerente de operações",
        "email": "responsavel@example.invalid",
    })
    data["authorization"].update({
        "written": True, "document_reference": "TERMO-DEMO-FICTICIO",
        "signed_by": "Responsável Fictício", "signed_at": today,
        "valid_from": today, "valid_until": "2099-12-31",
    })
    networks = [network.__dict__.copy() for network in demo_networks()]
    data["networks"] = networks
    data["scope"].update({
        "locations": ["Loja fictícia de demonstração"],
        "ssids": [item["ssid"] for item in networks],
        "bssids": [item["bssid"] for item in networks],
        "exclusions": ["Qualquer rede de cliente final, vizinho ou terceiro"],
        "maintenance_window": "Janela fictícia combinada",
    })
    data["assets"] = [
        {
            "id": f"ATIVO-DEMO-{index:02d}", "type": "roteador/ponto de acesso",
            "vendor_model": item.get("vendor") or "Modelo fictício",
            "serial_or_tag": f"DEMO-{index:02d}", "location": "Local fictício",
            "ssid": item["ssid"], "bssid": item["bssid"],
            "firmware": "não informado na demo", "owner": "Cliente fictício",
            "status": "em_escopo",
        }
        for index, item in enumerate(networks, start=1)
    ]
    statuses = ["nao_verificado", "nao_conforme", "nao_conforme", "conforme", "nao_verificado",
                "nao_conforme", "nao_verificado", "conforme", "nao_verificado", "conforme"]
    for item, status in zip(data["checklist"], statuses):
        item["status"] = status
        item["evidence"] = "Evidência fictícia de demonstração." if status != "nao_verificado" else ""
        item["owner"] = "Equipe fictícia"
    retest_networks = copy.deepcopy(networks)
    for item in retest_networks:
        if item["ssid"] == "Casa-Demo-2.4G":
            item.update({"security": "WPA2/WPA3 transition", "wps": False})
        if item["ssid"] == "Visitas-Demo":
            item.update({"security": "WPA2", "wps": False})
    data["retest"] = {
        "networks": retest_networks,
        "checklist": [
            {"id": "wps", "status": "conforme", "evidence": "Reteste fictício: WPS desativado."},
            {"id": "criptografia", "status": "conforme", "evidence": "Reteste fictício: transição WPA2/WPA3."},
        ],
        "notes": "Reteste fictício para demonstrar evolução; não representa cliente real.",
    }
    data["notes"] = "DEMONSTRAÇÃO FICTÍCIA. Nenhum cliente, rede ou autorização real."
    return data


def load_engagement(path: str | Path) -> dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise EngagementError(f"arquivo não encontrado: {path}") from exc
    except json.JSONDecodeError as exc:
        raise EngagementError(f"JSON inválido em {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise EngagementError("engajamento precisa ser um objeto JSON")
    return merge_template(data)


def merge_template(data: dict[str, Any]) -> dict[str, Any]:
    merged = engagement_template()
    _deep_merge(merged, data)
    return merged


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> None:
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value


def validate_engagement(data: dict[str, Any], *, require_authorized: bool = True,
                        on_date: date | None = None) -> list[str]:
    """Retorna erros. Autorização vencida/ausente bloqueia relatório real."""
    errors: list[str] = []
    engagement = data.get("engagement", {})
    client = data.get("client", {})
    responsible = data.get("responsible", {})
    authorization = data.get("authorization", {})
    scope = data.get("scope", {})
    status = str(engagement.get("status", ""))
    if status not in ENGAGEMENT_STATUSES:
        errors.append(f"status de engajamento inválido: {status or '(vazio)'}")
    if not str(client.get("company", "")).strip():
        errors.append("cliente/empresa não informado")
    if not str(responsible.get("name", "")).strip():
        errors.append("responsável do cliente não informado")
    if not scope.get("ssids") and not scope.get("bssids") and not data.get("assets"):
        errors.append("escopo vazio: informe SSIDs, BSSIDs ou ativos autorizados")
    if not data.get("networks"):
        errors.append("nenhuma rede no inventário do engajamento")
    for item in data.get("checklist", []):
        if item.get("status") not in CHECKLIST_STATUSES:
            errors.append(f"status inválido no checklist {item.get('id', '?')}: {item.get('status')}")
        if item.get("severity") not in SEVERITY_ORDER:
            errors.append(f"severidade inválida no checklist {item.get('id', '?')}")
    if require_authorized and not data.get("fictitious_demo"):
        if authorization.get("written") is not True:
            errors.append("autorização escrita não confirmada")
        if not str(authorization.get("document_reference", "")).strip():
            errors.append("referência do termo de autorização não informada")
        if not str(authorization.get("signed_by", "")).strip():
            errors.append("quem assinou a autorização não informado")
        valid_until = _parse_date(authorization.get("valid_until"))
        if valid_until is None:
            errors.append("validade da autorização ausente ou inválida (use AAAA-MM-DD)")
        elif valid_until < (on_date or date.today()):
            errors.append(f"autorização vencida em {valid_until.isoformat()}")
        valid_from = _parse_date(authorization.get("valid_from"))
        if valid_from and valid_from > (on_date or date.today()):
            errors.append(f"autorização ainda não vigente; início em {valid_from.isoformat()}")
    return errors


def _parse_date(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value)) if value else None
    except ValueError:
        return None


def build_engagement_report(data: dict[str, Any]) -> dict[str, Any]:
    errors = validate_engagement(data)
    if errors:
        raise EngagementError("engajamento incompleto: " + "; ".join(errors))
    networks = [Network.from_dict(item) for item in data["networks"]]
    _enforce_scope(data, networks)
    audit = build_audit(networks, "engajamento autorizado" if not data.get("fictitious_demo") else "demo fictícia de engajamento")
    findings = _findings(data, audit)
    retest = _retest_summary(data, audit, findings)
    checklist_summary = _checklist_summary(data.get("checklist", []))
    return {
        "tool": "Miranda Wi-Fi Guard",
        "author": "Allan Miranda (Mirandadeveloper)",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "fictitious_demo": bool(data.get("fictitious_demo")),
        "engagement": data["engagement"],
        "client": data["client"],
        "responsible": data["responsible"],
        "authorization": data["authorization"],
        "scope": data["scope"],
        "assets": data.get("assets", []),
        "audit": audit,
        "checklist": data.get("checklist", []),
        "checklist_summary": checklist_summary,
        "findings": findings,
        "correction_plan": _correction_plan(findings),
        "retest": retest,
        "pricing": _pricing_summary(data.get("pricing", {})),
        "limitations": [
            "Análise baseada em metadados, inventário e checklist fornecidos/coletados com autorização.",
            "Não descobre senha, não captura handshake/tráfego, não explora WPS e não acessa rede fora do escopo.",
            "Score e achados não são certificação nem garantia de invulnerabilidade.",
            "Itens não verificados precisam de conferência com o responsável antes de qualquer conclusão.",
        ],
    }


def _enforce_scope(data: dict[str, Any], networks: list[Network]) -> None:
    scope = data.get("scope", {})
    allowed_ssids = {str(item).strip().lower() for item in scope.get("ssids", []) if str(item).strip()}
    allowed_bssids = {str(item).strip().lower() for item in scope.get("bssids", []) if str(item).strip()}
    asset_ssids = {str(item.get("ssid", "")).strip().lower() for item in data.get("assets", []) if item.get("ssid")}
    asset_bssids = {str(item.get("bssid", "")).strip().lower() for item in data.get("assets", []) if item.get("bssid")}
    allowed_ssids |= asset_ssids
    allowed_bssids |= asset_bssids
    if not allowed_ssids and not allowed_bssids:
        return
    outside = [
        network.ssid for network in networks
        if network.ssid.lower() not in allowed_ssids
        and (not network.bssid or network.bssid.lower() not in allowed_bssids)
    ]
    if outside:
        raise EngagementError("redes fora do escopo autorizado: " + ", ".join(outside))


def _findings(data: dict[str, Any], audit: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    counter = 1
    for result in audit["results"]:
        for finding in result["findings"]:
            if finding["severity"] == "info":
                continue
            findings.append({
                "id": f"MWG-{counter:03d}", "source": "metadados da rede",
                "asset": result["network"]["ssid"], "severity": finding["severity"],
                "title": finding["title"], "detail": finding["detail"],
                "recommendation": finding["action"], "status": "aberto",
                "owner": "", "due_date": "", "evidence": "Metadados do inventário autorizado.",
                "retest_status": "pendente",
            })
            counter += 1
    for item in data.get("checklist", []):
        if item.get("status") == "nao_conforme":
            findings.append({
                "id": f"MWG-{counter:03d}", "source": "checklist defensivo",
                "asset": "escopo do engajamento", "severity": item.get("severity", "medium"),
                "title": item.get("title", item.get("id", "Item não conforme")),
                "detail": item.get("evidence") or "Item marcado como não conforme no checklist.",
                "recommendation": item.get("recommendation", ""),
                "status": "aberto", "owner": item.get("owner", ""),
                "due_date": item.get("due_date", ""), "evidence": item.get("evidence", ""),
                "retest_status": item.get("retest_status", "pendente"),
                "checklist_id": item.get("id", ""),
            })
            counter += 1
        elif item.get("status") == "nao_verificado":
            findings.append({
                "id": f"MWG-{counter:03d}", "source": "checklist defensivo",
                "asset": "escopo do engajamento", "severity": "info",
                "title": f"Verificar: {item.get('title', item.get('id'))}",
                "detail": "Item ainda não verificado; não deve ser tratado como conforme.",
                "recommendation": item.get("recommendation", ""),
                "status": "aguardando_verificacao", "owner": item.get("owner", ""),
                "due_date": item.get("due_date", ""), "evidence": item.get("evidence", ""),
                "retest_status": "pendente", "checklist_id": item.get("id", ""),
            })
            counter += 1
    findings.sort(key=lambda item: (SEVERITY_ORDER.get(item["severity"], 9), item["id"]))
    return findings


def _correction_plan(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    plan = []
    for index, finding in enumerate([f for f in findings if f["severity"] != "info"], start=1):
        plan.append({
            "step": index, "finding_id": finding["id"], "asset": finding["asset"],
            "severity": finding["severity"], "action": finding["recommendation"],
            "owner": finding.get("owner", ""), "due_date": finding.get("due_date", ""),
            "verify": "Registrar evidência da correção e repetir inventário/checklist no reteste autorizado.",
            "status": finding["status"],
        })
    return plan


def _checklist_summary(checklist: list[dict[str, Any]]) -> dict[str, int]:
    summary = {status: 0 for status in sorted(CHECKLIST_STATUSES)}
    for item in checklist:
        if item.get("status") in summary:
            summary[item["status"]] += 1
    summary["total"] = len(checklist)
    return summary


def _retest_summary(data: dict[str, Any], audit: dict[str, Any], findings: list[dict[str, Any]]) -> dict[str, Any]:
    retest = data.get("retest") or {}
    if not retest.get("networks") and not retest.get("checklist"):
        return {"available": False, "status": "pendente", "notes": retest.get("notes", "")}
    result: dict[str, Any] = {"available": True, "status": "realizado", "notes": retest.get("notes", "")}
    if retest.get("networks"):
        networks = [Network.from_dict(item) for item in retest["networks"]]
        _enforce_scope(data, networks)
        retest_audit = build_audit(networks, "reteste autorizado")
        result["audit"] = retest_audit
        result["score_before"] = audit["summary"]["average_score"]
        result["score_after"] = retest_audit["summary"]["average_score"]
        result["score_delta"] = result["score_after"] - result["score_before"]
        before = {(f["asset"], f["title"]) for f in findings if f["source"] == "metadados da rede"}
        after_findings = _findings({**data, "checklist": []}, retest_audit)
        after = {(f["asset"], f["title"]) for f in after_findings}
        result["resolved"] = sorted(f"{asset}: {title}" for asset, title in before - after)
        result["persistent"] = sorted(f"{asset}: {title}" for asset, title in before & after)
        result["new"] = sorted(f"{asset}: {title}" for asset, title in after - before)
    if retest.get("checklist"):
        result["checklist"] = retest["checklist"]
    return result


def _pricing_summary(pricing: dict[str, Any]) -> dict[str, Any]:
    items = []
    subtotal = 0.0
    complete = True
    for item in pricing.get("items", []):
        quantity = item.get("quantity")
        unit_price = item.get("unit_price")
        line_total = None
        if isinstance(quantity, (int, float)) and isinstance(unit_price, (int, float)):
            line_total = round(float(quantity) * float(unit_price), 2)
            subtotal += line_total
        else:
            complete = False
        items.append({**item, "line_total": line_total})
    discount = pricing.get("discount")
    fees = pricing.get("taxes_or_fees")
    total = None
    if complete and isinstance(discount, (int, float)) and isinstance(fees, (int, float)):
        total = round(subtotal - float(discount) + float(fees), 2)
    return {
        **pricing, "items": items,
        "subtotal": round(subtotal, 2) if complete else None,
        "total": total,
        "price_status": "preenchido pelo prestador" if total is not None else "a definir pelo prestador",
    }


def money(value: Any, currency: str = "BRL") -> str:
    if not isinstance(value, (int, float)):
        return "A definir"
    symbol = "R$" if currency == "BRL" else currency
    return f"{symbol} {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def render_executive_markdown(report: dict[str, Any]) -> str:
    audit = report["audit"]
    summary = audit["summary"]
    demo = "\n> **DEMONSTRAÇÃO FICTÍCIA.** Cliente, redes e autorização não são reais.\n" if report["fictitious_demo"] else ""
    top = [f for f in report["findings"] if f["severity"] in {"critical", "high"}][:8]
    lines = [
        "# Relatório executivo · Auditoria autorizada de Wi-Fi", demo,
        f"**Cliente:** {report['client'].get('company') or 'Não informado'}  ",
        f"**Responsável:** {report['responsible'].get('name') or 'Não informado'}  ",
        f"**Engajamento:** {report['engagement'].get('id')} · {report['engagement'].get('status')}  ",
        f"**Autorização:** {report['authorization'].get('document_reference') or 'Não informada'} · válida até {report['authorization'].get('valid_until') or 'não informada'}  ",
        f"**Auditor:** Allan Miranda, como Mirandadeveloper  ",
        f"**Gerado em:** {report['generated_at']}", "",
        "## Resultado em uma frase", "",
        f"Foram analisadas {summary['networks']} rede(s) do escopo autorizado, com score médio "
        f"{summary['average_score']}/100, nota {summary['grade']} e risco {summary['risk']}. "
        f"Há {summary['critical_or_high']} alerta(s) crítico/alto nos metadados e "
        f"{report['checklist_summary'].get('nao_conforme', 0)} item(ns) não conforme(s) no checklist.", "",
        "## Prioridades", "",
    ]
    if top:
        lines.extend(
            f"- **{f['id']} · {SEVERITY_LABEL[f['severity']]} · {f['asset']}:** {f['title']}. {f['recommendation']}"
            for f in top
        )
    else:
        lines.append("- Nenhum achado crítico ou alto nos dados analisados. Manter revisão periódica.")
    retest = report["retest"]
    lines.extend(["", "## Reteste", ""])
    if retest.get("available") and "score_delta" in retest:
        lines.append(
            f"Score de {retest['score_before']}/100 para {retest['score_after']}/100 "
            f"({retest['score_delta']:+d}). Resolvidos: {len(retest.get('resolved', []))}; "
            f"persistentes: {len(retest.get('persistent', []))}; novos: {len(retest.get('new', []))}."
        )
    else:
        lines.append("Reteste pendente. Corrigir, registrar evidência e repetir somente dentro da autorização vigente.")
    lines.extend([
        "", "## Escopo e limites", "",
        "- Somente redes e ativos listados no engajamento autorizado.",
        "- Sem descoberta de senha, captura de handshake/tráfego, exploração de WPS, força bruta ou invasão.",
        "- Score não é certificação nem garantia de invulnerabilidade.",
        "", "## Próximo passo comercial", "",
        "Aprovar plano de correção, responsáveis, prazos e reteste. Valores ficam na proposta editável, sem preço fechado presumido.",
    ])
    return "\n".join(lines) + "\n"


def render_technical_markdown(report: dict[str, Any]) -> str:
    lines = [render_executive_markdown(report).replace("Relatório executivo", "Relatório técnico", 1)]
    lines.extend(["## Inventário de ativos", "", "| ID | Tipo | Modelo | Local | SSID | BSSID | Firmware | Status |", "|---|---|---|---|---|---|---|---|"])
    for asset in report["assets"]:
        lines.append("| " + " | ".join(_md(asset.get(key, "")) for key in (
            "id", "type", "vendor_model", "location", "ssid", "bssid", "firmware", "status")) + " |")
    if not report["assets"]:
        lines.append("| - | Sem ativos cadastrados | - | - | - | - | - | - |")
    lines.extend(["", "## Redes analisadas", "", "| SSID | BSSID | Score | Risco | Segurança | WPS | Canal | Sinal |", "|---|---|---:|---|---|---|---:|---:|"])
    for result in report["audit"]["results"]:
        network = result["network"]
        lines.append(
            f"| {_md(network['ssid'])} | {_md(network['bssid'])} | {result['score']}/100 | "
            f"{_md(result['risk'])} | {_md(network['security'])} | {_md(network['wps'])} | "
            f"{_md(network['channel'])} | {_md(network['signal'])} |"
        )
    lines.extend(["", "## Checklist defensivo", "", "| Item | Severidade | Status | Evidência | Responsável | Prazo | Reteste |", "|---|---|---|---|---|---|---|"])
    for item in report["checklist"]:
        lines.append("| " + " | ".join(_md(item.get(key, "")) for key in (
            "title", "severity", "status", "evidence", "owner", "due_date", "retest_status")) + " |")
    lines.extend(["", "## Achados", ""])
    for finding in report["findings"]:
        lines.extend([
            f"### {finding['id']} · {finding['title']}", "",
            f"- Severidade: {SEVERITY_LABEL.get(finding['severity'], finding['severity'])}",
            f"- Ativo/rede: {finding['asset']}", f"- Fonte: {finding['source']}",
            f"- Evidência: {finding.get('evidence') or finding['detail']}",
            f"- Recomendação: {finding['recommendation']}",
            f"- Status: {finding['status']} · Reteste: {finding['retest_status']}",
            f"- Responsável: {finding.get('owner') or 'a definir'} · Prazo: {finding.get('due_date') or 'a definir'}", "",
        ])
    lines.extend(["## Plano de correção", ""])
    for step in report["correction_plan"]:
        lines.append(f"{step['step']}. **{step['finding_id']} · {step['asset']}**: {step['action']} Verificação: {step['verify']}")
    lines.extend(["", "## Limitações", ""])
    lines.extend(f"- {item}" for item in report["limitations"])
    return "\n".join(lines) + "\n"


def _md(value: Any) -> str:
    return str(value if value is not None else "").replace("|", "\\|").replace("\n", " ")


def render_engagement_html(report: dict[str, Any], *, executive: bool = False) -> str:
    title = "Relatório executivo" if executive else "Relatório técnico"
    summary = report["audit"]["summary"]
    demo = "<div class='demo'>DEMONSTRAÇÃO FICTÍCIA · cliente, redes e autorização não são reais</div>" if report["fictitious_demo"] else ""
    findings = "\n".join(
        f"<article class='card'><span class='pill {html.escape(f['severity'])}'>"
        f"{SEVERITY_LABEL.get(f['severity'], f['severity'])}</span>"
        f"<h3>{html.escape(f['id'])} · {html.escape(f['title'])}</h3>"
        f"<p><strong>Ativo/rede:</strong> {html.escape(str(f['asset']))}</p>"
        f"<p>{html.escape(str(f.get('evidence') or f['detail']))}</p>"
        f"<p class='action'><strong>Correção:</strong> {html.escape(str(f['recommendation']))}</p>"
        f"<p>Status: {html.escape(str(f['status']))} · Reteste: {html.escape(str(f['retest_status']))}</p></article>"
        for f in report["findings"] if not executive or f["severity"] in {"critical", "high", "medium"}
    ) or "<p>Nenhum achado prioritário.</p>"
    assets = "\n".join(
        "<tr>" + "".join(f"<td>{html.escape(str(asset.get(key, '')))}</td>" for key in (
            "id", "vendor_model", "location", "ssid", "firmware", "status")) + "</tr>"
        for asset in report["assets"]
    ) or "<tr><td colspan='6'>Sem ativos cadastrados.</td></tr>"
    checklist = "\n".join(
        f"<tr><td>{html.escape(str(item.get('title', '')))}</td><td>{html.escape(str(item.get('severity', '')))}</td>"
        f"<td>{html.escape(str(item.get('status', '')))}</td><td>{html.escape(str(item.get('evidence', '')))}</td>"
        f"<td>{html.escape(str(item.get('retest_status', '')))}</td></tr>"
        for item in report["checklist"]
    )
    technical = "" if executive else f"""
<section class="panel"><h2>Inventário de ativos</h2><div class="tablewrap"><table><thead><tr><th>ID</th><th>Modelo</th><th>Local</th><th>SSID</th><th>Firmware</th><th>Status</th></tr></thead><tbody>{assets}</tbody></table></div></section>
<section class="panel"><h2>Checklist defensivo</h2><div class="tablewrap"><table><thead><tr><th>Item</th><th>Severidade</th><th>Status</th><th>Evidência</th><th>Reteste</th></tr></thead><tbody>{checklist}</tbody></table></div></section>"""
    retest = report["retest"]
    retest_text = (
        f"Score {retest.get('score_before')}/100 → {retest.get('score_after')}/100 ({retest.get('score_delta', 0):+d})."
        if retest.get("available") and "score_delta" in retest
        else "Reteste pendente após correção e dentro da autorização vigente."
    )
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · Miranda Wi-Fi Guard</title>
<style>
:root{{--bg:#070b14;--panel:#0e1626;--panel2:#121e33;--text:#eef4ff;--muted:#9fb0c9;--line:#223453;--cyan:#22d3ee;--violet:#8b5cf6;--green:#34d399;--amber:#fbbf24;--red:#fb7185}}
*{{box-sizing:border-box}}body{{margin:0;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:radial-gradient(900px 500px at 15% -10%,#164e63 0,transparent 55%),radial-gradient(800px 450px at 95% 0,#3b0764 0,transparent 50%),var(--bg);color:var(--text)}}
.wrap{{max-width:1180px;margin:auto;padding:28px 18px 56px}}.eyebrow{{color:var(--cyan);font-weight:800;letter-spacing:.14em;text-transform:uppercase;font-size:.78rem}}
h1{{font-size:clamp(2rem,6vw,4rem);line-height:.95;margin:.25rem 0}}h2{{margin-top:0}}p{{color:var(--muted);line-height:1.55}}
.hero{{display:grid;grid-template-columns:1.35fr .85fr;gap:18px;margin:20px 0}}.panel{{background:linear-gradient(160deg,rgba(255,255,255,.045),transparent),var(--panel);border:1px solid var(--line);border-radius:22px;padding:22px;margin-bottom:18px;box-shadow:0 24px 60px rgba(0,0,0,.35)}}
.score{{font-size:4rem;font-weight:900;background:linear-gradient(90deg,var(--cyan),var(--violet));-webkit-background-clip:text;color:transparent}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:16px}}.card{{background:var(--panel2);border:1px solid var(--line);border-radius:20px;padding:18px}}
.pill{{display:inline-block;padding:3px 9px;border-radius:999px;font-size:.72rem;font-weight:800;text-transform:uppercase;background:#1e293b;color:#dbeafe}}
.pill.critical,.pill.high{{background:#4c0519;color:#fecdd3}}.pill.medium{{background:#451a03;color:#fde68a}}.pill.low{{background:#172554;color:#bfdbfe}}.pill.info{{background:#052e2b;color:#a7f3d0}}
.demo{{border:1px solid var(--amber);color:#fde68a;background:rgba(251,191,36,.1);border-radius:14px;padding:12px 14px;font-weight:800;margin:16px 0}}
.action{{color:#c7f9e5}}.tablewrap{{overflow:auto}}table{{width:100%;border-collapse:collapse;min-width:720px}}th,td{{text-align:left;padding:10px;border-bottom:1px solid var(--line);vertical-align:top}}th{{color:var(--muted);font-size:.78rem;text-transform:uppercase}}
@keyframes rise{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:none}}}}.panel,.card{{animation:rise .6s ease both}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important;transition:none!important}}}}@media(max-width:760px){{.hero{{grid-template-columns:1fr}}.wrap{{padding:20px 12px 42px}}}}
</style></head><body><main class="wrap">
<div class="eyebrow">Mirandadeveloper · auditoria autorizada</div><h1>{title}</h1>
<p>{html.escape(str(report['client'].get('company') or 'Cliente não informado'))} · {html.escape(str(report['engagement'].get('id') or ''))}</p>{demo}
<section class="hero"><div class="panel"><h2>Resultado</h2><div class="score">{summary['average_score']}/100</div>
<p>Nota {html.escape(summary['grade'])} · risco {html.escape(summary['risk'])} · {summary['networks']} rede(s) no escopo · {summary['critical_or_high']} alerta(s) crítico/alto.</p></div>
<div class="panel"><h2>Autorização e escopo</h2><p>Responsável: {html.escape(str(report['responsible'].get('name') or 'não informado'))}<br>
Termo: {html.escape(str(report['authorization'].get('document_reference') or 'não informado'))}<br>
Válida até: {html.escape(str(report['authorization'].get('valid_until') or 'não informada'))}</p>
<p>Somente ativos listados. Sem descoberta de senha, handshake, exploração de WPS, força bruta ou invasão.</p></div></section>
<section class="panel"><h2>Reteste</h2><p>{html.escape(retest_text)}</p></section>
{technical}
<section class="panel"><h2>Achados e plano de correção</h2><div class="grid">{findings}</div></section>
<section class="panel"><h2>Limitações</h2>{''.join(f'<p>• {html.escape(item)}</p>' for item in report['limitations'])}</section>
<footer><p>Allan Miranda, como Mirandadeveloper. Gerado em {html.escape(report['generated_at'])}.</p></footer>
</main></body></html>
"""


def render_proposal_markdown(data: dict[str, Any], report: dict[str, Any] | None = None) -> str:
    pricing = _pricing_summary(data.get("pricing", {}))
    currency = pricing.get("currency", "BRL")
    rows = "\n".join(
        f"| {item.get('description', '')} | {item.get('quantity', '')} | "
        f"{money(item.get('unit_price'), currency)} | {money(item.get('line_total'), currency)} |"
        for item in pricing["items"]
    )
    demo = "\n> **DEMONSTRAÇÃO FICTÍCIA.** Preencha cliente, escopo e valores reais antes de enviar.\n" if data.get("fictitious_demo") else ""
    return f"""# Proposta comercial · Auditoria autorizada de Wi-Fi
{demo}
**Prestador:** Allan Miranda, como Mirandadeveloper  
**Cliente:** {data.get('client', {}).get('company') or '[preencher empresa]'}  
**Responsável:** {data.get('responsible', {}).get('name') or '[preencher responsável]'}  
**Engajamento:** {data.get('engagement', {}).get('id') or '[preencher código]'}

## Objetivo

Avaliar defensivamente a configuração dos roteadores e redes Wi-Fi listados no escopo, priorizar correções e realizar reteste autorizado, entregando relatório executivo e técnico.

## Escopo incluído

- inventário de ativos e redes autorizados;
- revisão de metadados e checklist de configuração;
- achados com severidade, evidência e recomendação;
- plano de correção com responsáveis e prazos a combinar;
- relatório executivo e técnico em HTML e Markdown;
- reteste dentro da autorização vigente, se contratado.

## Fora do escopo

- descobrir, testar ou quebrar senhas;
- capturar handshake ou tráfego;
- explorar WPS ou vulnerabilidades;
- acessar rede de cliente final, vizinho ou terceiro sem autorização própria;
- garantir invulnerabilidade ou resultado de segurança absoluto.

## Investimento editável

| Item | Quantidade | Valor unitário | Total |
|---|---:|---:|---:|
{rows}

- Subtotal: {money(pricing.get('subtotal'), currency)}
- Desconto: {money(pricing.get('discount'), currency)}
- Taxas/impostos: {money(pricing.get('taxes_or_fees'), currency)}
- **Total: {money(pricing.get('total'), currency)}**
- Condições de pagamento: {pricing.get('payment_terms') or 'A definir'}
- Validade da proposta: {pricing.get('validity_days') or 'A definir'} dia(s)
- Observações: {pricing.get('notes') or ''}

> A ferramenta não sugere preço fechado. Allan deve preencher valores conforme escopo, deslocamento, tempo, risco operacional e acordo com o cliente.

## Condição para começar

Assinatura do termo de autorização, escopo fechado, responsável nomeado, janela de trabalho combinada e forma de acesso legítima às configurações. Sem isso, a auditoria não começa.
"""


def render_authorization_markdown(data: dict[str, Any]) -> str:
    demo = "\n> **DEMONSTRAÇÃO FICTÍCIA.** Este texto não autoriza trabalho real.\n" if data.get("fictitious_demo") else ""
    scope = data.get("scope", {})
    return f"""# Termo de autorização · Auditoria defensiva de Wi-Fi
{demo}
**Cliente/empresa:** {data.get('client', {}).get('company') or '[preencher]'}  
**Responsável que autoriza:** {data.get('responsible', {}).get('name') or '[preencher]'}  
**Cargo:** {data.get('responsible', {}).get('role') or '[preencher]'}  
**Auditor:** Allan Miranda, como Mirandadeveloper  
**Engajamento:** {data.get('engagement', {}).get('id') or '[preencher]'}  
**Vigência:** {data.get('authorization', {}).get('valid_from') or '[início]'} até {data.get('authorization', {}).get('valid_until') or '[fim]'}  
**Referência do documento:** {data.get('authorization', {}).get('document_reference') or '[preencher]'}

## Autorização

O responsável declara ter autoridade sobre os ativos abaixo e autoriza, somente durante a vigência e na janela combinada, inventário de metadados, revisão defensiva de configuração, checklist, relatório e reteste.

- Locais: {', '.join(scope.get('locations', [])) or '[preencher]'}
- SSIDs: {', '.join(scope.get('ssids', [])) or '[preencher]'}
- BSSIDs/ativos: {', '.join(scope.get('bssids', [])) or '[preencher]'}
- Exclusões: {', '.join(scope.get('exclusions', [])) or '[preencher]'}
- Janela de trabalho: {scope.get('maintenance_window') or '[preencher]'}

## Limites obrigatórios

Não estão autorizados: descobrir/testar/quebrar senha, capturar handshake ou tráfego, explorar WPS, força bruta, instalar acesso persistente, alterar configuração sem aprovação do responsável ou tocar em rede fora do escopo.

## Dados e evidências

Relatórios devem conter apenas dados necessários, ser entregues ao responsável e guardados com acesso restrito. SSID, BSSID, endereço e inventário podem identificar o local e não devem ser publicados.

## Assinaturas

Cliente/responsável: __________________________________  Data: ____/____/________

Allan Miranda (Mirandadeveloper): ______________________  Data: ____/____/________

> Modelo operacional, não substitui orientação jurídica para contrato, LGPD, responsabilidade e tributos.
"""
