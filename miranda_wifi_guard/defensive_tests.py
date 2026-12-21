"""Testes defensivos autorizados da rede selecionada.

Tudo aqui é leitura de metadados já coletados no scan, mais, somente na
rede em que este computador já está conectado, um ping ao gateway padrão
identificado pelo sistema para medir latência/qualidade do enlace local.

Não varre dispositivos, não conecta em rede de terceiros, não testa,
não descobre e não quebra senha.
"""

from __future__ import annotations

import ipaddress
import platform
import re
import shutil
import subprocess
from typing import Any, Callable

from .core import analyze_network, Network


def _test(test_id: str, title: str, status: str, detail: str,
          recommendation: str = "") -> dict[str, str]:
    return {
        "id": test_id, "title": title, "status": status,
        "detail": detail, "recommendation": recommendation,
    }


def run_defensive_tests(
    result: dict[str, Any],
    peers: list[dict[str, Any]] | None = None,
    *,
    ping_fn: Callable[[], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Executa todos os testes defensivos sobre um resultado de scan."""
    network = Network.from_dict(result["network"])
    peer_networks = [Network.from_dict(p["network"]) for p in (peers or [])]
    analysis = analyze_network(network, peer_networks)
    titles = {f.title: f for f in analysis.findings}
    security = network.security
    encryption = (network.encryption or "").upper()
    tests: list[dict[str, str]] = []

    # Criptografia / autenticação
    if security == "open":
        tests.append(_test("criptografia", "Criptografia da rede", "fail",
                           "Rede aberta, sem senha: qualquer pessoa próxima pode conectar.",
                           "Ative WPA3 ou transição WPA2/WPA3 com senha longa e única."))
    elif security in {"WEP", "WPA"}:
        tests.append(_test("criptografia", "Criptografia da rede", "fail",
                           f"{security} é obsoleto e não protege uma rede atual.",
                           "Migre para WPA3; se o roteador não suportar, substitua o equipamento."))
    elif "TKIP" in encryption:
        tests.append(_test("criptografia", "Criptografia da rede", "fail",
                           "TKIP legado ativo: enfraquece a configuração e limita desempenho.",
                           "Troque TKIP/modo misto por AES/CCMP com WPA3 ou WPA2/WPA3."))
    elif security.startswith("WPA3") or security == "WPA2/WPA3 transition":
        tests.append(_test("criptografia", "Criptografia da rede", "pass",
                           f"{security} ativo, padrão moderno de proteção.",
                           "Mantenha firmware atualizado e senha longa e única."))
    elif security.startswith("WPA2"):
        tests.append(_test("criptografia", "Criptografia da rede", "warn",
                           "WPA2 ainda aceitável, mas WPA3 é a evolução recomendada.",
                           "Ative WPA3 ou transição WPA2/WPA3 e desative TKIP."))
    else:
        tests.append(_test("criptografia", "Criptografia da rede", "unverified",
                           "O sistema não confirmou o tipo de criptografia nesta leitura.",
                           "Confira no painel do roteador autorizado e prefira WPA3."))

    # WPS: só afirma com evidência
    if network.wps is True:
        tests.append(_test("wps", "WPS desativado", "fail",
                           "WPS ativado segundo o inventário informado.",
                           "Desative o WPS, principalmente o modo PIN, no roteador autorizado."))
    elif network.wps is False:
        tests.append(_test("wps", "WPS desativado", "pass",
                           "WPS desativado segundo o inventário informado."))
    else:
        tests.append(_test("wps", "WPS desativado", "unverified",
                           "Windows/Linux normalmente não provam o estado do WPS. Não afirmamos ligado nem desligado.",
                           "Confira com o responsável no painel do roteador autorizado e deixe desativado."))

    # SSID padrão
    if any("SSID parece padrão" in t for t in titles):
        tests.append(_test("ssid", "Nome da rede (SSID)", "warn",
                           "O nome parece padrão de fábrica e pode revelar modelo ou operadora.",
                           "Use nome próprio, sem endereço, telefone ou nome da família."))
    else:
        tests.append(_test("ssid", "Nome da rede (SSID)", "pass",
                           "O nome não segue padrão óbvio de fábrica."))

    # Canal congestionado
    if any("Canal congestionado" in t for t in titles):
        tests.append(_test("canal", "Canal sem congestionamento", "warn",
                           f"Muitas redes próximas no canal {network.channel} ou sobrepostos.",
                           "Na rede autorizada, prefira 1, 6 ou 11 em 2,4 GHz ou migre para 5/6 GHz."))
    elif network.channel is None:
        tests.append(_test("canal", "Canal sem congestionamento", "unverified",
                           "Canal não informado pelo sistema nesta leitura."))
    else:
        tests.append(_test("canal", "Canal sem congestionamento", "pass",
                           f"Canal {network.channel} sem congestionamento evidente no scan."))

    # Qualidade do sinal neste ponto
    if network.signal is None:
        tests.append(_test("sinal", "Qualidade do sinal neste ponto", "unverified",
                           "Sinal não informado pelo sistema nesta leitura."))
    elif network.signal >= 65:
        tests.append(_test("sinal", "Qualidade do sinal neste ponto", "pass",
                           f"Sinal de {network.signal}% onde a leitura foi feita."))
    elif network.signal >= 40:
        tests.append(_test("sinal", "Qualidade do sinal neste ponto", "warn",
                           f"Sinal de {network.signal}%: utilizável, mas pode oscilar.",
                           "Na rede autorizada, reposicione o roteador ou avalie ponto de acesso cabeado."))
    else:
        tests.append(_test("sinal", "Qualidade do sinal neste ponto", "fail",
                           f"Sinal fraco, {network.signal}%, neste ponto de leitura.",
                           "Na rede autorizada, aproxime/reposicione o roteador ou use ponto de acesso cabeado."))

    # Vários BSSIDs com mesmo SSID
    if any("vários pontos de acesso" in t for t in titles):
        tests.append(_test("inventario-bssid", "Inventário de pontos de acesso", "warn",
                           "Mesmo SSID em vários BSSIDs: pode ser mesh/repetidor ou equipamento não inventariado.",
                           "Identifique cada BSSID no escopo autorizado e padronize a configuração."))
    else:
        tests.append(_test("inventario-bssid", "Inventário de pontos de acesso", "pass",
                           "Nenhum BSSID duplicado para este SSID no scan."))

    # Latência/qualidade: só rede conectada, só gateway identificado
    if network.connected:
        ping = (ping_fn or ping_default_gateway)()
        if ping.get("ok"):
            avg = ping.get("avg_ms")
            loss = ping.get("loss_percent")
            status = "pass"
            if (avg is not None and avg > 80) or (loss not in (None, 0)):
                status = "warn"
            if (avg is not None and avg > 200) or (loss is not None and loss >= 50):
                status = "fail"
            tests.append(_test(
                "latencia-gateway", "Latência até o gateway (rede conectada)", status,
                f"Gateway {ping.get('gateway')} · média {avg} ms · perda {loss}% "
                f"em {ping.get('sent', 4)} pacotes. Mede só o enlace local até o roteador.",
                "Se estiver alto, confira sinal, canal congestionado e posição do roteador autorizado."
                if status != "pass" else "",
            ))
        else:
            tests.append(_test(
                "latencia-gateway", "Latência até o gateway (rede conectada)", "unverified",
                ping.get("detail") or "Gateway não identificado com segurança; teste não executado.",
            ))
    else:
        tests.append(_test(
            "latencia-gateway", "Latência até o gateway (rede conectada)", "unverified",
            "Rede não é a conectada neste computador. Por segurança, não medimos latência nem varremos rede de terceiros.",
            "Para medir, conecte-se à sua rede autorizada e rode os testes nela.",
        ))

    counts = {status: sum(1 for t in tests if t["status"] == status)
              for status in ("pass", "warn", "fail", "unverified")}
    return {
        "network": result["network"],
        "score": analysis.score,
        "risk": analysis.risk,
        "tests": tests,
        "counts": counts,
        "scope_note": (
            "Testes defensivos somente leitura sobre metadados do scan. "
            "Ping apenas ao gateway padrão da rede em que este computador já está conectado. "
            "Sem varredura de dispositivos, sem conectar em terceiros e sem testar senha."
        ),
    }


# ------------------------------------------------------------ gateway/ping

def detect_default_gateway(system: str | None = None) -> str | None:
    """Identifica o gateway padrão privado, sem varrer a rede."""
    lowered = (system or platform.system()).lower()
    try:
        if lowered == "windows":
            exe = shutil.which("ipconfig") or "ipconfig"
            out = subprocess.run([exe], capture_output=True, timeout=10).stdout
            text = out.decode("cp850", errors="replace")
            for line in text.splitlines():
                folded = line.lower()
                if "gateway" in folded and ":" in line:
                    candidate = line.rsplit(":", 1)[-1].strip()
                    if _is_private_ipv4(candidate):
                        return candidate
            return None
        exe = shutil.which("ip")
        if not exe:
            return None
        out = subprocess.run(
            [exe, "route", "show", "default"],
            capture_output=True, text=True, timeout=10,
        ).stdout
        match = re.search(r"default\s+via\s+(\d+\.\d+\.\d+\.\d+)", out)
        if match and _is_private_ipv4(match.group(1)):
            return match.group(1)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return None


def _is_private_ipv4(value: str) -> bool:
    try:
        ip = ipaddress.ip_address(value.strip())
    except ValueError:
        return False
    return isinstance(ip, ipaddress.IPv4Address) and ip.is_private and not ip.is_loopback


def ping_default_gateway(count: int = 4) -> dict[str, Any]:
    """Ping curto só ao gateway padrão privado identificado pelo sistema."""
    gateway = detect_default_gateway()
    if not gateway:
        return {"ok": False, "detail": "Gateway padrão privado não identificado com segurança; ping não executado."}
    system = platform.system().lower()
    exe = shutil.which("ping") or "ping"
    command = [exe, "-n", str(count), "-w", "1000", gateway] if system == "windows" \
        else [exe, "-c", str(count), "-W", "1", gateway]
    try:
        completed = subprocess.run(command, capture_output=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return {"ok": False, "gateway": gateway,
                "detail": "Ping ao gateway não concluiu neste computador."}
    text = completed.stdout.decode("cp850" if system == "windows" else "utf-8", errors="replace")
    return {"gateway": gateway, **parse_ping_output(text, count)}


def parse_ping_output(text: str, sent: int = 4) -> dict[str, Any]:
    """Interpreta saída de ping em português ou inglês."""
    loss_match = re.search(r"(\d+(?:[.,]\d+)?)\s*%\s*(?:de\s+)?(?:perda|loss)", text, re.I)
    if not loss_match:
        loss_match = re.search(r"(\d+(?:[.,]\d+)?)%\s*packet loss", text, re.I)
    loss = float(loss_match.group(1).replace(",", ".")) if loss_match else None
    avg: float | None = None
    avg_match = re.search(r"(?:m[ée]dia|average)\s*[=:]\s*(\d+(?:[.,]\d+)?)\s*ms", text, re.I)
    if avg_match:
        avg = float(avg_match.group(1).replace(",", "."))
    else:
        rtt = re.search(r"=\s*[\d.]+/([\d.]+)/[\d.]+", text)
        if rtt:
            avg = float(rtt.group(1))
    times = [float(v.replace(",", ".")) for v in re.findall(r"(?:tempo|time)[=<]\s*(\d+(?:[.,]\d+)?)\s*ms", text, re.I)]
    if avg is None and times:
        avg = round(sum(times) / len(times), 1)
    if loss is None and times:
        loss = round(100 * (sent - len(times)) / sent, 1) if sent else None
    ok = bool(times) or (loss is not None and loss < 100)
    return {
        "ok": ok, "avg_ms": avg, "loss_percent": loss, "sent": sent,
        "detail": "" if ok else "Gateway não respondeu ao ping neste computador.",
    }
