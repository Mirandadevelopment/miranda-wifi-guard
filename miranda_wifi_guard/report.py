"""Relatório HTML moderno, responsivo e sem dependências externas."""

from __future__ import annotations

import html
from typing import Any


SEVERITY_LABEL = {
    "critical": "Crítico",
    "high": "Alto",
    "medium": "Médio",
    "low": "Baixo",
    "info": "Info",
}


def render_html(audit: dict[str, Any], history: list[dict[str, Any]] | None = None) -> str:
    summary = audit["summary"]
    cards = "\n".join(_network_card(item) for item in audit["results"])
    is_real = bool(audit.get("is_real_scan"))
    is_demo = bool(audit.get("is_demo")) or "demo" in str(audit.get("source", "")).lower()
    if is_real:
        source_banner = (
            "<section class='panel notice' style='margin-bottom:18px'>"
            "<h2>Redes reais encontradas neste computador</h2>"
            f"<p><strong>{summary['networks']} ponto(s) de acesso</strong> e "
            f"<strong>{summary.get('unique_ssids', summary['networks'])} SSID(s)</strong> lidos do sistema, "
            "somente leitura, sem conectar e sem testar senha. "
            f"Abertas: <strong>{summary.get('open_networks', 0)}</strong> · "
            f"fracas no total: <strong>{summary.get('weak_networks', 0)}</strong> · "
            f"só WPA2: <strong>{summary.get('wpa2_without_wpa3', 0)}</strong> · "
            f"WPS não verificado: <strong>{summary.get('wps_unverified', 0)}</strong>.</p>"
            "<p>Corrija apenas rede própria ou autorizada. Rede de vizinho aparece como metadado visível; não tente entrar nela.</p></section>"
        )
    elif is_demo:
        source_banner = (
            "<section class='panel notice' style='margin-bottom:18px'>"
            "<h2>DEMO FICTÍCIA</h2><p>Estas redes não existem. Para ver as redes reais ao alcance, "
            "rode <strong>audit --scan</strong> no Windows ou Linux, ou dê dois cliques em INICIAR.bat no Windows.</p></section>"
        )
    else:
        source_banner = ""
    real_rows = "\n".join(
        "<tr>"
        f"<td><strong>{html.escape(item['network']['ssid'])}</strong>"
        + (" <span class='pill info'>Conectada</span>" if item['network'].get('connected') else "")
        + f"<br><span>{html.escape(item['network'].get('bssid') or '')}</span></td>"
        f"<td>{(str(item['network']['signal']) + '%') if item['network'].get('signal') is not None else '?'}</td>"
        f"<td>{item['network'].get('channel') if item['network'].get('channel') is not None else '?'}</td>"
        f"<td>{html.escape(item['network'].get('authentication') or item['network']['security'])} / "
        f"{html.escape(item['network'].get('encryption') or 'não informada')}</td>"
        f"<td>{html.escape(item['network'].get('radio_type') or 'não informado')}</td>"
        f"<td><strong>{item['score']}/100</strong><br>{html.escape(item['risk'])}</td>"
        "</tr>"
        for item in audit["results"]
    )
    real_table = (
        "<section class='panel' style='margin-bottom:18px'><h2>Redes disponíveis e vulnerabilidades</h2>"
        "<table><thead><tr><th>SSID / BSSID</th><th>Sinal</th><th>Canal</th>"
        "<th>Autenticação / criptografia</th><th>Rádio</th><th>Score</th></tr></thead>"
        f"<tbody>{real_rows}</tbody></table></section>"
    )
    actions = "\n".join(
        f"<li><span class='pill {html.escape(item['severity'])}'>"
        f"{SEVERITY_LABEL.get(item['severity'], item['severity'])}</span>"
        f"<div><strong>{html.escape(item['ssid'])}</strong> · "
        f"{html.escape(item['title'])}<br><span>{html.escape(item['action'])}</span></div></li>"
        for item in audit.get("priority_actions", [])
    ) or "<li>Nenhuma ação prioritária. Continue monitorando.</li>"
    trend = audit.get("trend") or []
    trend_svg = _trend_svg(trend)
    comparison = audit.get("comparison") or {}
    delta = comparison.get("score_delta")
    delta_text = "sem auditoria anterior" if delta is None else f"{delta:+d} ponto(s) desde a última auditoria"
    improved = ", ".join(
        f"{html.escape(item['ssid'])} {item['delta']:+d}"
        for item in comparison.get("improved_networks", [])
    ) or "nenhuma"
    worsened = ", ".join(
        f"{html.escape(item['ssid'])} {item['delta']:+d}"
        for item in comparison.get("worsened_networks", [])
    ) or "nenhuma"
    plan_items = "\n".join(
        f"<li><span class='pill {html.escape(item['severity'])}'>Passo {item['step']}</span>"
        f"<div><strong>{html.escape(item['problem'])}</strong> · {html.escape(item['ssid'])}<br>"
        f"<span>{html.escape(item['action'])}</span><br><span>Verificação: {html.escape(item['verify'])}</span></div></li>"
        for item in audit.get("correction_plan", [])
    ) or "<li>Nenhum passo pendente.</li>"
    history_rows = "\n".join(
        "<tr>"
        f"<td>{html.escape(str(item.get('generated_at', '')))}</td>"
        f"<td>{html.escape(str(item.get('source', '')))}</td>"
        f"<td>{item.get('summary', {}).get('networks', 0)}</td>"
        f"<td>{item.get('summary', {}).get('average_score', 0)}/100</td>"
        "</tr>"
        for item in (history or [])[-10:][::-1]
    ) or "<tr><td colspan='4'>Histórico ainda vazio.</td></tr>"

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Miranda Wi-Fi Guard · Auditoria defensiva</title>
<style>
:root{{--bg:#070b14;--panel:#0e1626;--panel2:#121e33;--text:#eef4ff;--muted:#9fb0c9;--line:#223453;--cyan:#22d3ee;--violet:#8b5cf6;--green:#34d399;--amber:#fbbf24;--red:#fb7185}}
*{{box-sizing:border-box}}body{{margin:0;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:radial-gradient(900px 500px at 15% -10%,#164e63 0,transparent 55%),radial-gradient(800px 450px at 95% 0,#3b0764 0,transparent 50%),var(--bg);color:var(--text)}}
.wrap{{max-width:1180px;margin:auto;padding:28px 18px 56px}}header{{display:flex;justify-content:space-between;gap:20px;align-items:flex-end;flex-wrap:wrap;margin-bottom:22px}}
.eyebrow{{color:var(--cyan);font-weight:800;letter-spacing:.14em;text-transform:uppercase;font-size:.78rem}}h1{{font-size:clamp(2rem,6vw,4rem);line-height:.95;margin:.25rem 0}}h2{{margin:0 0 14px}}p{{color:var(--muted);line-height:1.55}}
.hero{{display:grid;grid-template-columns:1.4fr .8fr;gap:18px;margin-bottom:18px}}.panel{{background:linear-gradient(160deg,rgba(255,255,255,.045),transparent),var(--panel);border:1px solid var(--line);border-radius:22px;padding:22px;box-shadow:0 24px 60px rgba(0,0,0,.35)}}
.score{{font-size:4.4rem;font-weight:900;line-height:1;background:linear-gradient(90deg,var(--cyan),var(--violet));-webkit-background-clip:text;color:transparent}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}}.card{{background:var(--panel2);border:1px solid var(--line);border-radius:20px;padding:18px}}
.cardhead{{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}}.grade{{width:52px;height:52px;border-radius:16px;display:grid;place-items:center;font-size:1.5rem;font-weight:900;background:#0b1220;border:1px solid var(--line)}}
.meta{{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:14px 0}}.meta div{{background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.06);border-radius:12px;padding:9px}}.meta span{{display:block;color:var(--muted);font-size:.76rem}}.meta strong{{font-size:.95rem}}
.meter{{height:10px;background:#0b1220;border-radius:999px;overflow:hidden;border:1px solid var(--line)}}.fill{{height:100%;background:linear-gradient(90deg,var(--red),var(--amber),var(--green))}}
.finding{{border-top:1px solid var(--line);padding:12px 0}}.finding p{{margin:.35rem 0}}.action{{color:#c7f9e5}}
.pill{{display:inline-block;padding:3px 8px;border-radius:999px;font-size:.72rem;font-weight:800;text-transform:uppercase;letter-spacing:.04em;background:#1e293b;color:#dbeafe;white-space:nowrap}}
.pill.critical,.pill.high{{background:#4c0519;color:#fecdd3}}.pill.medium{{background:#451a03;color:#fde68a}}.pill.low{{background:#172554;color:#bfdbfe}}.pill.info{{background:#052e2b;color:#a7f3d0}}
ol.actions{{list-style:none;padding:0;margin:0;display:grid;gap:12px}}ol.actions li{{display:flex;gap:12px;align-items:flex-start;background:rgba(255,255,255,.03);border:1px solid var(--line);border-radius:16px;padding:14px}}ol.actions span:last-child{{color:var(--muted)}}
table{{width:100%;border-collapse:collapse}}th,td{{text-align:left;padding:11px;border-bottom:1px solid var(--line)}}th{{color:var(--muted);font-size:.8rem;text-transform:uppercase;letter-spacing:.06em}}
.notice{{border:1px solid #155e75;background:rgba(8,145,178,.12);border-radius:16px;padding:16px}}
@keyframes rise{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}@keyframes pulseGlow{{0%,100%{{box-shadow:0 0 0 rgba(34,211,238,0)}}50%{{box-shadow:0 0 34px rgba(34,211,238,.22)}}}}
.panel,.card{{animation:rise .65s ease both}}.card:nth-child(2){{animation-delay:.06s}}.card:nth-child(3){{animation-delay:.12s}}.card:nth-child(4){{animation-delay:.18s}}
.score{{animation:pulseGlow 3s ease-in-out infinite;border-radius:18px;display:inline-block;padding:4px 10px}}.fill{{transition:width 1s ease}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important;transition:none!important}}}}footer{{color:var(--muted);margin-top:24px;font-size:.92rem}}
@media(max-width:760px){{.hero{{grid-template-columns:1fr}}.wrap{{padding:20px 12px 42px}}table{{font-size:.86rem}}}}
</style>
</head>
<body><main class="wrap">
<header><div><div class="eyebrow">Mirandadeveloper · Segurança defensiva</div><h1>Miranda Wi-Fi Guard</h1><p>Gerenciamento e auditoria da sua rede própria ou autorizada. Sem invasão, sem captura de senha.</p></div><div class="pill info">Uso autorizado</div></header>
{source_banner}
<section class="hero">
<div class="panel"><h2>Resumo da auditoria</h2><div class="score">{summary['average_score']}/100</div><p>Nota geral <strong>{html.escape(summary['grade'])}</strong> · risco <strong>{html.escape(summary['risk'])}</strong> · {summary['networks']} rede(s) analisada(s) · {summary['critical_or_high']} alerta(s) crítico/alto.</p><p>Fonte: {html.escape(str(audit.get('source', '')))}<br>Gerado em: {html.escape(str(audit.get('generated_at', '')))}</p></div>
<div class="panel notice"><h2>Como usar este relatório</h2><p>Corrija primeiro os alertas críticos e altos. Depois rode novamente e compare o histórico. A ferramenta avalia metadados e configuração informada; ela não prova que uma rede está invulnerável.</p></div>
</section>
<section class="hero">
<div class="panel"><h2>Tendência do score</h2>{trend_svg}<p>{html.escape(delta_text)}.</p></div>
<div class="panel"><h2>Comparação com a auditoria anterior</h2><p><strong>Melhoraram:</strong> {improved}</p><p><strong>Pioraram:</strong> {worsened}</p><p><strong>Novas:</strong> {html.escape(', '.join(comparison.get('new_networks', [])) or 'nenhuma')}</p><p><strong>Removidas:</strong> {html.escape(', '.join(comparison.get('removed_networks', [])) or 'nenhuma')}</p></div>
</section>
<section class="panel" style="margin-bottom:18px"><h2>Plano de correção passo a passo</h2><ol class="actions">{plan_items}</ol></section>
<section class="panel" style="margin-bottom:18px"><h2>Alertas priorizados</h2><ol class="actions">{actions}</ol></section>
{real_table}
<section class="grid">{cards}</section>
<section class="panel" style="margin-top:18px"><h2>Histórico local</h2><table><thead><tr><th>Data UTC</th><th>Fonte</th><th>Redes</th><th>Score</th></tr></thead><tbody>{history_rows}</tbody></table></section>
<footer>Feito por Allan Miranda, como Mirandadeveloper. Audite apenas redes próprias ou com autorização expressa.</footer>
</main></body></html>
"""


def _network_card(result: dict[str, Any]) -> str:
    network = result["network"]
    findings = "\n".join(
        f"<div class='finding'><span class='pill {html.escape(item['severity'])}'>"
        f"{SEVERITY_LABEL.get(item['severity'], item['severity'])}</span>"
        f"<p><strong>{html.escape(item['title'])}</strong></p>"
        f"<p>{html.escape(item['detail'])}</p>"
        f"<p class='action'><strong>Ação:</strong> {html.escape(item['action'])}</p></div>"
        for item in result["findings"]
    )
    wps = {True: "Ativado", False: "Desativado", None: "Não verificado"}[network.get("wps")]
    signal = f"{network['signal']}%" if network.get("signal") is not None else "Não informado"
    channel = network.get("channel") if network.get("channel") is not None else "Não informado"
    frequency = (
        f"{network['frequency_mhz']} MHz"
        if network.get("frequency_mhz") is not None
        else "Não informada"
    )
    return f"""<article class="card">
<div class="cardhead"><div><h2>{html.escape(network['ssid'])}</h2><p>{html.escape(network.get('bssid') or 'BSSID não informado')}</p></div><div class="grade">{html.escape(result['grade'])}</div></div>
<div class="meter" aria-label="Score {result['score']} de 100"><div class="fill" style="width:{result['score']}%"></div></div>
<p><strong>{result['score']}/100</strong> · risco {html.escape(result['risk'])}</p>
<div class="meta">
<div><span>Segurança</span><strong>{html.escape(network['security'])}</strong></div>
<div><span>WPS</span><strong>{wps}</strong></div>
<div><span>Sinal</span><strong>{signal}</strong></div>
<div><span>Canal</span><strong>{channel}</strong></div>
<div><span>Frequência</span><strong>{frequency}</strong></div>
<div><span>Equipamento</span><strong>{html.escape(network.get('vendor') or 'Não informado')}</strong></div>
<div><span>Autenticação</span><strong>{html.escape(network.get('authentication') or 'Não informada')}</strong></div>
<div><span>Criptografia</span><strong>{html.escape(network.get('encryption') or 'Não informada')}</strong></div>
<div><span>Tipo de rádio</span><strong>{html.escape(network.get('radio_type') or 'Não informado')}</strong></div>
<div><span>Estado</span><strong>{'Conectada agora' if network.get('connected') else 'Visível, não conectada'}</strong></div>
</div>{findings}</article>"""


def _trend_svg(trend: list[dict[str, Any]]) -> str:
    if not trend:
        return "<p>Sem histórico ainda. Rode a auditoria novamente para ver a tendência.</p>"
    width, height, pad = 560, 180, 28
    points = []
    for index, item in enumerate(trend):
        x = pad if len(trend) == 1 else pad + index * (width - pad * 2) / (len(trend) - 1)
        y = height - pad - (max(0, min(100, item.get("score", 0))) / 100) * (height - pad * 2)
        points.append((x, y, item.get("score", 0)))
    polyline = " ".join(f"{x:.1f},{y:.1f}" for x, y, _ in points)
    circles = "".join(
        f"<circle cx='{x:.1f}' cy='{y:.1f}' r='5' fill='#22d3ee'/>"
        f"<text x='{x:.1f}' y='{max(14, y - 10):.1f}' fill='#eef4ff' font-size='12' text-anchor='middle'>{score}</text>"
        for x, y, score in points
    )
    return (
        f"<svg viewBox='0 0 {width} {height}' width='100%' role='img' "
        "aria-label='Gráfico de tendência do score'>"
        f"<line x1='{pad}' y1='{height-pad}' x2='{width-pad}' y2='{height-pad}' stroke='#223453'/>"
        f"<polyline points='{polyline}' fill='none' stroke='#8b5cf6' stroke-width='4' "
        "stroke-linecap='round' stroke-linejoin='round'/>"
        f"{circles}</svg>"
    )
