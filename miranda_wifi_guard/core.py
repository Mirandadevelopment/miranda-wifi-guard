"""Núcleo de análise defensiva do Miranda Wi-Fi Guard.

Este módulo apenas interpreta metadados de redes informados pelo usuário
ou lidos de ferramentas locais de inventário. Ele não tenta autenticar,
não captura tráfego e não recupera senhas.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable


@dataclass
class Network:
    ssid: str
    bssid: str = ""
    signal: int | None = None
    channel: int | None = None
    frequency_mhz: int | None = None
    security: str = "unknown"
    wps: bool | None = None
    vendor: str = ""
    notes: str = ""
    authentication: str = ""
    encryption: str = ""
    radio_type: str = ""
    connected: bool = False
    receive_rate_mbps: float | None = None
    transmit_rate_mbps: float | None = None
    interface_name: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Network":
        if not isinstance(data, dict):
            raise ValueError("cada rede precisa ser um objeto JSON")
        ssid = str(data.get("ssid") or data.get("SSID") or "").strip()
        if not ssid:
            raise ValueError("rede sem SSID")
        authentication = str(data.get("authentication") or data.get("auth") or "").strip()
        encryption = str(data.get("encryption") or data.get("cipher") or "").strip()
        raw_security = str(data.get("security") or data.get("SECURITY") or "").strip()
        if not raw_security and (authentication or encryption):
            raw_security = f"{authentication} {encryption}".strip()
        return cls(
            ssid=ssid,
            bssid=str(data.get("bssid") or data.get("BSSID") or "").strip(),
            signal=_optional_int(data.get("signal", data.get("SIGNAL"))),
            channel=_optional_int(data.get("channel", data.get("CHAN"))),
            frequency_mhz=_optional_int(
                data.get("frequency_mhz", data.get("frequency", data.get("FREQ")))
            ),
            security=normalize_security(raw_security or "unknown"),
            wps=_optional_bool(data.get("wps", data.get("WPS"))),
            vendor=str(data.get("vendor") or "").strip(),
            notes=str(data.get("notes") or "").strip(),
            authentication=authentication,
            encryption=encryption,
            radio_type=str(data.get("radio_type") or data.get("radio") or "").strip(),
            connected=bool(data.get("connected", False)),
            receive_rate_mbps=_optional_float(data.get("receive_rate_mbps")),
            transmit_rate_mbps=_optional_float(data.get("transmit_rate_mbps")),
            interface_name=str(data.get("interface_name") or "").strip(),
        )


@dataclass
class Finding:
    severity: str
    title: str
    detail: str
    action: str
    impact: str = ""
    steps: list[str] = field(default_factory=list)


@dataclass
class AuditResult:
    network: Network
    score: int
    grade: str
    risk: str
    findings: list[Finding] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "network": asdict(self.network),
            "score": self.score,
            "grade": self.grade,
            "risk": self.risk,
            "findings": [asdict(item) for item in self.findings],
        }


def _optional_int(value: Any) -> int | None:
    if value in (None, "", "--"):
        return None
    try:
        return int(float(str(value).replace("MHz", "").strip()))
    except ValueError:
        return None


def _optional_float(value: Any) -> float | None:
    if value in (None, "", "--"):
        return None
    try:
        return float(str(value).replace(",", ".").split()[0])
    except (ValueError, IndexError):
        return None


def _optional_bool(value: Any) -> bool | None:
    if value in (None, "", "unknown", "desconhecido"):
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"true", "sim", "yes", "1", "ativo", "enabled", "on"}:
        return True
    if text in {"false", "não", "nao", "no", "0", "inativo", "disabled", "off"}:
        return False
    return None


def normalize_security(value: str) -> str:
    raw = value.strip().upper()
    if raw in {"--", "NONE", "OPEN", "ABERTA", "SEM SENHA", "OPEN NONE", "ABERTA NENHUMA"}:
        return "open"
    text = raw.replace("_", " ").replace("-", " ")
    if not text or text in {"UNKNOWN", "DESCONHECIDA"}:
        return "unknown"
    if text in {"--", "NONE", "OPEN", "ABERTA", "SEM SENHA", "OPEN NONE", "ABERTA NENHUMA", "OPEN NENHUMA"}:
        return "open"
    if ("OPEN" in text or "ABERTA" in text) and ("NONE" in text or "NENHUMA" in text):
        return "open"
    has_wpa3 = "WPA3" in text or "SAE" in text
    has_wpa2 = "WPA2" in text
    has_wpa = "WPA" in text
    has_wep = "WEP" in text
    enterprise = "802.1X" in text or "EAP" in text or "ENTERPRISE" in text
    if has_wpa3 and has_wpa2:
        return "WPA2/WPA3 transition"
    if has_wpa3:
        return "WPA3-Enterprise" if enterprise else "WPA3"
    if has_wpa2:
        return "WPA2-Enterprise" if enterprise else "WPA2"
    if has_wpa:
        return "WPA"
    if has_wep:
        return "WEP"
    return value.strip()


def analyze_network(network: Network, peers: Iterable[Network] = ()) -> AuditResult:
    score = 100
    findings: list[Finding] = []
    security = network.security

    if security == "open":
        score -= 60
        findings.append(Finding(
            "critical",
            "Rede aberta",
            "Qualquer pessoa próxima pode se conectar sem senha.",
            "Ative WPA3 ou WPA2/WPA3 com senha longa e única.",
        ))
    elif security == "WEP":
        score -= 50
        findings.append(Finding(
            "critical",
            "Criptografia WEP obsoleta",
            "WEP não oferece proteção adequada para uma rede atual.",
            "Troque para WPA3. Se o equipamento não suportar, substitua o roteador.",
        ))
    elif security == "WPA":
        score -= 35
        findings.append(Finding(
            "high",
            "WPA de primeira geração",
            "O modo antigo reduz a segurança e a compatibilidade moderna.",
            "Use WPA3 ou modo de transição WPA2/WPA3.",
        ))
    elif security == "WPA2":
        score -= 8
        findings.append(Finding(
            "medium",
            "WPA2 ainda aceitável, mas não é o ideal",
            "WPA2 bem configurado funciona, porém WPA3 é a evolução recomendada.",
            "Ative WPA3 ou transição WPA2/WPA3 e desative TKIP.",
        ))
    elif security == "WPA2/WPA3 transition":
        score -= 3
        findings.append(Finding(
            "low",
            "Modo de transição ativo",
            "Bom equilíbrio de compatibilidade, com clientes antigos ainda aceitos.",
            "Quando todos os aparelhos suportarem, migre para WPA3 puro.",
        ))
    elif security.startswith("WPA3"):
        findings.append(Finding(
            "info",
            "Criptografia moderna",
            "WPA3 está ativo nesta rede.",
            "Mantenha o firmware atualizado e a senha forte.",
        ))
    elif security == "unknown":
        score -= 15
        findings.append(Finding(
            "medium",
            "Segurança não informada",
            "Não foi possível confirmar o tipo de criptografia.",
            "Confira no painel do roteador e prefira WPA3.",
        ))
    else:
        score -= 10
        findings.append(Finding(
            "medium",
            "Segurança não reconhecida",
            f"Valor informado: {security}.",
            "Confirme a configuração no roteador e use WPA3 quando possível.",
        ))

    encryption_upper = (network.encryption or "").upper()
    security_upper = security.upper()
    if "TKIP" in encryption_upper or "TKIP" in security_upper:
        score -= 20
        findings.append(Finding(
            "high",
            "Criptografia TKIP legada",
            "TKIP é antigo, limita desempenho e enfraquece a configuração mesmo com WPA2.",
            "No roteador autorizado, troque TKIP ou modo misto por AES/CCMP; prefira WPA3 ou WPA2/WPA3.",
        ))
    elif encryption_upper in {"UNKNOWN", "DESCONHECIDA", "DESCONHECIDO"}:
        score -= 10
        findings.append(Finding(
            "medium",
            "Criptografia desconhecida",
            "O sistema não confirmou o algoritmo de criptografia desta rede.",
            "Confira autenticação e criptografia no roteador autorizado; prefira WPA3 com AES/CCMP ou GCMP.",
        ))
    elif security != "open" and not encryption_upper and network.authentication:
        findings.append(Finding(
            "info",
            "Algoritmo de criptografia não informado",
            "A autenticação foi lida, mas o sistema não informou AES/CCMP, TKIP ou outro algoritmo.",
            "Confirme no roteador autorizado e desative TKIP se estiver ativo.",
        ))

    if network.wps is True:
        score -= 25
        findings.append(Finding(
            "high",
            "WPS ativado",
            "WPS por PIN é um recurso legado e amplia a superfície de risco.",
            "Desative o WPS no painel do roteador. Conecte aparelhos pela senha ou QR Code.",
        ))
    elif network.wps is None:
        findings.append(Finding(
            "info",
            "WPS não verificado",
            "O Windows/Linux não forneceu evidência confiável do estado do WPS nesta leitura. Não afirmamos que esteja ligado ou desligado.",
            "Confira no painel do roteador próprio ou autorizado e deixe o WPS desativado.",
        ))

    ssid_lower = network.ssid.lower()
    default_markers = (
        "tplink", "tp-link", "d-link", "dlink", "netgear", "linksys", "asus_",
        "vivo-", "vivo_", "claro-", "claro_", "oi_", "oi-", "tim_", "tim-",
        "huawei-", "zte-", "mercusys", "intelbras", "default", "wireless",
    )
    if any(marker in ssid_lower for marker in default_markers):
        score -= 5
        findings.append(Finding(
            "low",
            "SSID parece padrão de fábrica",
            "Nomes padrão podem revelar modelo ou operadora.",
            "Use um nome próprio, sem endereço, telefone ou nome da família.",
        ))

    if network.signal is not None:
        if network.signal >= 85:
            findings.append(Finding(
                "info",
                "Sinal muito forte neste ponto",
                f"Sinal de {network.signal}% onde a leitura foi feita. Isto é apenas informativo e não prova vulnerabilidade; redes fora do seu escopo não devem ser alteradas.",
                "Somente na sua rede autorizada: se a cobertura passa muito do necessário, avalie reduzir a potência.",
            ))
        elif network.signal < 35:
            score -= 5
            findings.append(Finding(
                "low",
                "Sinal fraco",
                f"Sinal informado em {network.signal}%.",
                "Reposicione o roteador ou avalie um ponto de acesso cabeado.",
            ))

    peer_list = list(peers)
    same_ssid_bssids = {
        (peer.bssid or "").lower()
        for peer in peer_list
        if peer.ssid == network.ssid and peer.bssid
    }
    if len(same_ssid_bssids) > 1:
        findings.append(Finding(
            "info",
            "Mesmo SSID em vários pontos de acesso",
            f"Foram vistos {len(same_ssid_bssids)} BSSIDs para este SSID. Pode ser mesh, repetidor ou vários roteadores; confirme se todos são seus/autorizados.",
            "No inventário autorizado, identifique cada BSSID e padronize WPA3/WPA2, WPS desligado e firmware.",
        ))

    if network.channel is not None and _is_crowded(network, peer_list):
        score -= 5
        findings.append(Finding(
            "low",
            "Canal congestionado",
            f"Outras redes próximas usam o canal {network.channel} ou canais sobrepostos.",
            "Prefira canais 1, 6 ou 11 em 2,4 GHz, ou use 5 GHz/6 GHz quando disponível.",
        ))

    if not findings:
        findings.append(Finding(
            "info",
            "Sem alertas principais",
            "Os metadados informados não mostraram problema evidente.",
            "Mantenha firmware, senha e inventário de aparelhos atualizados.",
        ))

    score = max(0, min(100, score))
    for finding in findings:
        _enrich_finding(finding)
    return AuditResult(network, score, _grade(score), _risk(score), findings)


_IMPACT_BY_SEVERITY = {
    "critical": "Risco imediato: facilita acesso indevido à rede e aos aparelhos conectados.",
    "high": "Risco alto: enfraquece a proteção da rede e deve ser corrigido primeiro.",
    "medium": "Risco moderado: reduz a margem de segurança e merece correção planejada.",
    "low": "Impacto baixo: melhora organização, desempenho ou exposição de informações.",
    "info": "Informativo: não é falha confirmada; serve para conferência e manutenção.",
}


def _enrich_finding(finding: Finding) -> None:
    """Preenche impacto e passo a passo de correção para a interface."""
    if not finding.impact:
        finding.impact = _IMPACT_BY_SEVERITY.get(finding.severity, _IMPACT_BY_SEVERITY["info"])
    if finding.steps:
        return
    title = finding.title.lower()
    if "wps" in title:
        steps = [
            "Entre no painel do roteador próprio ou autorizado com o responsável.",
            "Procure Wi-Fi / WPS e desative o WPS, principalmente o modo PIN.",
            "Salve, reinicie o roteador se ele pedir e conecte aparelhos pela senha ou QR Code.",
            "Rode um novo scan e registre o reteste no cliente autorizado.",
        ]
    elif "aberta" in title or "wep" in title or "wpa" in title or "tkip" in title or "criptografia" in title or "segurança" in title:
        steps = [
            "Entre no painel do roteador próprio ou autorizado com o responsável.",
            "Em Wi-Fi / Segurança, escolha WPA3 ou transição WPA2/WPA3 com AES/CCMP.",
            "Desative WEP, WPA antigo e TKIP; defina senha longa, única e diferente da do painel.",
            "Reconecte os aparelhos autorizados e rode um novo scan de reteste.",
        ]
    elif "canal" in title:
        steps = [
            "Veja no painel quais canais estão livres no local autorizado.",
            "Em 2,4 GHz prefira 1, 6 ou 11; em 5/6 GHz escolha canal pouco usado.",
            "Salve e rode um novo scan para comparar sinal e congestionamento.",
        ]
    elif "ssid" in title:
        steps = [
            "No painel do roteador autorizado, troque o nome da rede por um nome próprio.",
            "Não use endereço, telefone, nome da família ou modelo do equipamento.",
            "Avise os usuários autorizados e reconecte os aparelhos.",
        ]
    elif "sinal" in title:
        steps = [
            "Meça o sinal nos pontos onde a rede autorizada é usada.",
            "Reposicione o roteador longe de metal e obstáculos, ou avalie ponto de acesso cabeado.",
            "Rode um novo scan no mesmo ponto para comparar.",
        ]
    else:
        steps = [
            finding.action,
            "Registre evidência da conferência com o responsável pela rede autorizada.",
            "Rode um novo scan e compare o score no reteste.",
        ]
    finding.steps = steps


def _is_crowded(network: Network, peers: list[Network]) -> bool:
    if network.channel is None:
        return False
    count = 0
    for peer in peers:
        if peer is network or peer.channel is None:
            continue
        if peer.ssid == network.ssid and peer.bssid == network.bssid:
            continue
        if abs(peer.channel - network.channel) <= 2 and network.channel <= 14:
            count += 1
        elif peer.channel == network.channel and network.channel > 14:
            count += 1
    return count >= 2


def _grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 65:
        return "C"
    if score >= 45:
        return "D"
    return "E"


def _risk(score: int) -> str:
    if score >= 85:
        return "baixo"
    if score >= 65:
        return "moderado"
    if score >= 45:
        return "alto"
    return "crítico"


def build_audit(
    networks: list[Network],
    source: str,
    source_kind: str = "input",
) -> dict[str, Any]:
    results = [analyze_network(network, networks) for network in networks]
    results.sort(
        key=lambda item: (
            not item.network.connected,
            -(item.network.signal or -1),
            item.score,
            item.network.ssid.lower(),
        )
    )
    average = round(sum(item.score for item in results) / len(results)) if results else 0
    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    actions: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for result in results:
        for finding in result.findings:
            key = (finding.title, finding.action)
            if finding.severity != "info" and key not in seen:
                seen.add(key)
                actions.append({
                    "ssid": result.network.ssid,
                    "severity": finding.severity,
                    "title": finding.title,
                    "action": finding.action,
                })
    actions.sort(key=lambda item: severity_order.get(item["severity"], 9))
    return {
        "tool": "Miranda Wi-Fi Guard",
        "author": "Allan Miranda (Mirandadeveloper)",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "source_kind": source_kind,
        "is_real_scan": source_kind == "real_scan",
        "is_demo": source_kind == "demo",
        "authorized_use_only": True,
        "summary": {
            "networks": len(results),
            "average_score": average,
            "grade": _grade(average),
            "risk": _risk(average),
            "critical_or_high": sum(
                1 for result in results
                for finding in result.findings
                if finding.severity in {"critical", "high"}
            ),
            "open_networks": sum(1 for item in results if item.network.security == "open"),
            "weak_networks": sum(
                1 for item in results
                if item.network.security in {"open", "WEP", "WPA"}
                or "TKIP" in (item.network.encryption or "").upper()
            ),
            "wpa2_without_wpa3": sum(1 for item in results if item.network.security == "WPA2"),
            "unknown_security": sum(1 for item in results if item.network.security == "unknown"),
            "wps_unverified": sum(1 for item in results if item.network.wps is None),
            "connected_networks": [
                item.network.ssid for item in results if item.network.connected
            ],
            "unique_ssids": len({item.network.ssid for item in results}),
        },
        "results": [result.to_dict() for result in results],
        "priority_actions": actions,
    }
