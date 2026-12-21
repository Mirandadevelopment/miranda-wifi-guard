"""Leitura de inventário Wi-Fi: JSON, nmcli no Linux e netsh no Windows.

Somente leitura de metadados que o sistema operacional já expõe.
Não conecta em rede alguma, não autentica, não testa nem descobre senha.
"""

from __future__ import annotations

import json
import locale
import platform
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path
from typing import Any

from .core import Network


class ScanError(RuntimeError):
    """Falha de leitura do scanner, com diagnóstico acionável para a tela."""

    def __init__(self, message: str, diagnostics: list[dict[str, str]] | None = None):
        super().__init__(message)
        self.diagnostics = diagnostics or zero_network_diagnostics(message=message)


def scanner_status() -> dict[str, Any]:
    """Descreve o scanner disponível neste computador, sem escanear."""
    system = platform.system()
    lowered = system.lower()
    if lowered == "windows":
        tool, available = "netsh wlan (Windows)", bool(shutil.which("netsh"))
        commands = ["netsh wlan show networks mode=bssid", "netsh wlan show interfaces"]
    elif lowered == "linux":
        tool, available = "nmcli / NetworkManager (Linux)", bool(shutil.which("nmcli"))
        commands = ["nmcli device wifi list --rescan yes"]
    else:
        tool, available, commands = "não disponível neste sistema", False, []
    return {
        "system": system or "desconhecido",
        "tool": tool,
        "available": available,
        "commands": commands,
        "read_only": True,
        "note": (
            "Somente leitura de metadados que o sistema já expõe. "
            "Não conecta, não autentica, não testa nem descobre senha."
        ),
    }


def zero_network_diagnostics(
    system: str | None = None, message: str = ""
) -> list[dict[str, str]]:
    """Checklist de diagnóstico quando o scan retorna zero redes ou falha."""
    lowered = (system or platform.system()).lower()
    items = [
        {
            "id": "wifi-ligado",
            "title": "Wi-Fi ligado neste computador",
            "how": "Ative o Wi-Fi nas configurações rápidas e confirme que o modo avião está desligado. Cabo de rede sozinho não lista redes Wi-Fi.",
        },
        {
            "id": "alcance",
            "title": "Existe rede Wi-Fi ao alcance",
            "how": "Aproxime o computador do roteador autorizado e confirme no celular que a rede aparece na lista de Wi-Fi.",
        },
    ]
    if lowered == "windows":
        items.extend([
            {
                "id": "servico-wlan",
                "title": "Serviço WLAN do Windows ativo",
                "how": "Abra Serviços (services.msc) e confira se 'Configuração Automática de WLAN' está em execução e inicialização automática.",
            },
            {
                "id": "localizacao-windows",
                "title": "Permissão de localização do Windows",
                "how": "No Windows 11: Configurações > Privacidade e segurança > Localização. Ative os serviços de localização e permita aplicativos da área de trabalho; sem isso o Windows pode devolver lista vazia.",
            },
            {
                "id": "driver-adaptador",
                "title": "Adaptador e driver Wi-Fi funcionando",
                "how": "No Gerenciador de Dispositivos, confira se o adaptador sem fio está ativado, sem erro, e com driver do fabricante atualizado.",
            },
        ])
    elif lowered == "linux":
        items.extend([
            {
                "id": "networkmanager",
                "title": "NetworkManager ativo",
                "how": "Confira se o serviço NetworkManager está rodando e se o rádio Wi-Fi não está bloqueado (rfkill).",
            },
            {
                "id": "driver-adaptador",
                "title": "Adaptador e driver Wi-Fi funcionando",
                "how": "Confira se a interface sem fio aparece no sistema e se o driver está carregado.",
            },
        ])
    else:
        items.append({
            "id": "sistema-sem-scanner",
            "title": "Scanner automático indisponível neste sistema",
            "how": "Use o Windows (netsh) ou Linux (nmcli) para scan real, importe inventário JSON autorizado ou use a demo fictícia rotulada só para conhecer a tela.",
        })
    if message:
        items.insert(0, {
            "id": "erro-scanner",
            "title": "O que o scanner respondeu",
            "how": message,
        })
    return items


def load_networks_json(path: str | Path) -> list[Network]:
    file_path = Path(path)
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ScanError(f"arquivo não encontrado: {file_path}") from exc
    except json.JSONDecodeError as exc:
        raise ScanError(f"JSON inválido em {file_path}: {exc}") from exc

    if isinstance(data, dict):
        raw_networks: Any = data.get("networks", data.get("redes"))
    else:
        raw_networks = data
    if not isinstance(raw_networks, list) or not raw_networks:
        raise ScanError("o JSON precisa conter uma lista de redes não vazia")
    try:
        return [Network.from_dict(item) for item in raw_networks]
    except ValueError as exc:
        raise ScanError(str(exc)) from exc


def scan_visible_networks(timeout: int = 25) -> tuple[list[Network], str]:
    """Escaneia redes visíveis conforme o sistema. Retorna (redes, fonte)."""
    system = platform.system().lower()
    if system == "windows":
        return scan_with_netsh(timeout=timeout), "netsh do Windows (somente listagem, sem conectar)"
    if system == "linux":
        return scan_with_nmcli(timeout=timeout), "nmcli/NetworkManager (somente listagem, sem conectar)"
    raise ScanError(
        f"escaneamento automático ainda não disponível neste sistema ({platform.system()}). "
        "Use --input arquivo.json com inventário autorizado ou --demo rotulada."
    )


# ---------------------------------------------------------------- Windows

def scan_with_netsh(timeout: int = 25) -> list[Network]:
    """Lista redes visíveis no Windows com netsh, sem conectar em nenhuma."""
    executable = shutil.which("netsh") or "netsh"
    networks_output = _run_netsh(
        [executable, "wlan", "show", "networks", "mode=bssid"], timeout
    )
    networks = parse_netsh_networks(networks_output)
    interfaces_output = ""
    try:
        interfaces_output = _run_netsh(
            [executable, "wlan", "show", "interfaces"], timeout
        )
    except ScanError:
        interfaces_output = ""
    connected = parse_netsh_interfaces(interfaces_output) if interfaces_output else []
    networks = merge_connected(networks, connected)
    if not networks:
        detail = _netsh_no_network_hint(networks_output + "\n" + interfaces_output)
        raise ScanError(detail)
    return networks


def _run_netsh(command: list[str], timeout: int) -> str:
    try:
        completed = subprocess.run(
            command, check=False, capture_output=True, timeout=timeout
        )
    except FileNotFoundError as exc:
        raise ScanError("netsh não encontrado neste Windows.") from exc
    except subprocess.TimeoutExpired as exc:
        raise ScanError("tempo esgotado ao consultar o netsh do Windows") from exc
    output = _decode_windows(completed.stdout or b"")
    error = _decode_windows(completed.stderr or b"")
    if completed.returncode != 0 and not output.strip():
        raise ScanError(f"netsh falhou: {(error or output).strip() or 'erro desconhecido'}")
    return output


def _decode_windows(raw: bytes) -> str:
    if not raw:
        return ""
    candidates = ["utf-8", locale.getpreferredencoding(False), "cp850", "cp1252"]
    seen: set[str] = set()
    best = ""
    best_score = -1
    for encoding in candidates:
        if not encoding or encoding.lower() in seen:
            continue
        seen.add(encoding.lower())
        try:
            text = raw.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
        score = sum(text.lower().count(word) for word in ("ssid", "bssid", "sinal", "signal", "canal", "channel"))
        score -= text.count("\ufffd") * 5
        if score > best_score:
            best, best_score = text, score
    return best or raw.decode("latin-1", errors="replace")


def _netsh_no_network_hint(output: str) -> str:
    text = _fold(output)
    if "interface sem fio" in text or "wireless interface" in text or "nenhuma interface" in text or "no wireless" in text:
        return (
            "nenhuma interface Wi-Fi foi encontrada pelo Windows. Confira se o adaptador "
            "Wi-Fi existe, está ativado e com driver instalado; cabo de rede sozinho não lista Wi-Fi."
        )
    if "localizacao" in text or "location" in text or "permissao" in text or "permission" in text or "acesso negado" in text or "access is denied" in text:
        return (
            "o Windows não liberou a listagem de redes. Ative Wi-Fi e, no Windows 11, confira "
            "Configurações > Privacidade e segurança > Localização, pois ele pode exigir esse "
            "permissão para aplicativos listarem redes. Depois rode de novo."
        )
    return (
        "nenhuma rede Wi-Fi visível foi retornada pelo Windows. Confira se o Wi-Fi está ligado, "
        "se há rede ao alcance e rode novamente; se continuar, use a demo rotulada só para conhecer a tela."
    )


def _fold(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    return "".join(ch for ch in normalized if not unicodedata.combining(ch)).lower().strip()


_LABELS = {
    "network type": "network_type", "tipo de rede": "network_type",
    "authentication": "authentication", "autenticacao": "authentication",
    "encryption": "encryption", "criptografia": "encryption",
    "signal": "signal", "sinal": "signal",
    "radio type": "radio_type", "tipo de radio": "radio_type",
    "channel": "channel", "canal": "channel",
    "basic rates (mbps)": "basic_rates", "taxas basicas (mbps)": "basic_rates",
    "other rates (mbps)": "other_rates", "outras taxas (mbps)": "other_rates",
    "name": "interface_name", "nome": "interface_name",
    "description": "description", "descricao": "description",
    "state": "state", "estado": "state",
    "ssid": "ssid", "bssid": "bssid",
    "receive rate (mbps)": "receive_rate_mbps",
    "taxa de recepcao (mbps)": "receive_rate_mbps",
    "transmit rate (mbps)": "transmit_rate_mbps",
    "taxa de transmissao (mbps)": "transmit_rate_mbps",
    "profile": "profile", "perfil": "profile",
}


def _split_label(line: str) -> tuple[str, str] | None:
    if ":" not in line:
        return None
    label, value = line.split(":", 1)
    return _fold(label), value.strip()


def _frequency_from_channel(channel: int | None) -> int | None:
    if channel is None:
        return None
    if 1 <= channel <= 13:
        return 2412 + (channel - 1) * 5
    if channel == 14:
        return 2484
    if 32 <= channel <= 177:
        return 5000 + channel * 5
    return None


def _signal_int(value: str) -> int | None:
    match = re.search(r"(\d{1,3})\s*%", value or "")
    if match:
        return max(0, min(100, int(match.group(1))))
    match = re.search(r"-?\d+", value or "")
    return int(match.group()) if match else None


def _channel_int(value: str) -> int | None:
    match = re.search(r"\d+", value or "")
    return int(match.group()) if match else None


def parse_netsh_networks(output: str) -> list[Network]:
    """Interpreta `netsh wlan show networks mode=bssid` em PT ou EN."""
    networks: list[Network] = []
    current_ssid: dict[str, str] | None = None
    current_bssid: dict[str, str] | None = None

    def flush_bssid() -> None:
        nonlocal current_bssid
        if current_ssid is None:
            current_bssid = None
            return
        data = dict(current_ssid)
        if current_bssid:
            data.update(current_bssid)
        channel = _channel_int(data.get("channel", ""))
        networks.append(Network.from_dict({
            "ssid": data.get("ssid") or "(rede oculta)",
            "bssid": data.get("bssid", ""),
            "signal": _signal_int(data.get("signal", "")),
            "channel": channel,
            "frequency_mhz": _frequency_from_channel(channel),
            "authentication": data.get("authentication", ""),
            "encryption": data.get("encryption", ""),
            "radio_type": data.get("radio_type", ""),
            "wps": None,
            "notes": "Lido do Windows com netsh; WPS não verificado nesta leitura.",
        }))
        current_bssid = None

    for raw_line in (output or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        ssid_match = re.match(r"SSID\s+\d+\s*:\s*(.*)$", line, re.IGNORECASE)
        if ssid_match:
            if current_ssid is not None:
                flush_bssid()
            current_ssid = {"ssid": ssid_match.group(1).strip()}
            current_bssid = None
            continue
        bssid_match = re.match(r"BSSID\s+\d+\s*:\s*(.*)$", line, re.IGNORECASE)
        if bssid_match and current_ssid is not None:
            if current_bssid is not None:
                flush_bssid()
            current_bssid = {"bssid": bssid_match.group(1).strip()}
            continue
        if current_ssid is None:
            continue
        parsed = _split_label(line)
        if not parsed:
            continue
        label, value = parsed
        key = _LABELS.get(label)
        if not key:
            continue
        if current_bssid is not None and key in {"signal", "radio_type", "channel"}:
            current_bssid[key] = value
        elif key in {"authentication", "encryption", "network_type"}:
            current_ssid[key] = value
        elif current_bssid is None and key in {"signal", "radio_type", "channel"}:
            current_ssid[key] = value
    if current_ssid is not None:
        flush_bssid()
    return networks


def parse_netsh_interfaces(output: str) -> list[Network]:
    """Interpreta `netsh wlan show interfaces` em PT ou EN, só conectadas."""
    blocks: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for raw_line in (output or "").splitlines():
        line = raw_line.strip()
        if not line:
            if current:
                blocks.append(current)
                current = {}
            continue
        parsed = _split_label(line)
        if not parsed:
            continue
        label, value = parsed
        key = _LABELS.get(label)
        if key:
            if key == "interface_name" and current.get("interface_name"):
                blocks.append(current)
                current = {}
            current[key] = value
    if current:
        blocks.append(current)

    connected: list[Network] = []
    for block in blocks:
        state = _fold(block.get("state", ""))
        if state and not any(word in state for word in ("connected", "conectado", "conectada")):
            continue
        ssid = (block.get("ssid") or "").strip()
        if not ssid:
            continue
        channel = _channel_int(block.get("channel", ""))
        connected.append(Network.from_dict({
            "ssid": ssid,
            "bssid": block.get("bssid", ""),
            "signal": _signal_int(block.get("signal", "")),
            "channel": channel,
            "frequency_mhz": _frequency_from_channel(channel),
            "authentication": block.get("authentication", ""),
            "encryption": block.get("encryption", ""),
            "radio_type": block.get("radio_type", ""),
            "connected": True,
            "receive_rate_mbps": block.get("receive_rate_mbps"),
            "transmit_rate_mbps": block.get("transmit_rate_mbps"),
            "interface_name": block.get("interface_name", ""),
            "wps": None,
            "notes": "Rede conectada neste Windows; WPS não verificado nesta leitura.",
        }))
    return connected


def merge_connected(networks: list[Network], connected: list[Network]) -> list[Network]:
    for conn in connected:
        match = None
        for network in networks:
            if conn.bssid and network.bssid and conn.bssid.lower() == network.bssid.lower():
                match = network
                break
        if match is None:
            same = [n for n in networks if n.ssid == conn.ssid]
            match = same[0] if len(same) == 1 else None
        if match is None:
            networks.append(conn)
            continue
        match.connected = True
        match.interface_name = conn.interface_name or match.interface_name
        match.receive_rate_mbps = conn.receive_rate_mbps
        match.transmit_rate_mbps = conn.transmit_rate_mbps
        if match.signal is None:
            match.signal = conn.signal
        if match.channel is None:
            match.channel = conn.channel
            match.frequency_mhz = conn.frequency_mhz
        if not match.radio_type:
            match.radio_type = conn.radio_type
        if not match.authentication:
            match.authentication = conn.authentication
        if not match.encryption:
            match.encryption = conn.encryption
    networks.sort(key=lambda n: (not n.connected, -(n.signal or -1), n.ssid.lower()))
    return networks


# ------------------------------------------------------------------ Linux

def scan_with_nmcli(timeout: int = 20) -> list[Network]:
    """Lista redes visíveis pelo NetworkManager, sem conectar em nenhuma."""
    executable = shutil.which("nmcli")
    if not executable:
        raise ScanError(
            "nmcli não encontrado. Instale o NetworkManager no Linux "
            "ou use --input arquivo.json / --demo."
        )
    command = [
        executable, "-t", "-f", "SSID,BSSID,SIGNAL,CHAN,FREQ,SECURITY",
        "device", "wifi", "list", "--rescan", "yes",
    ]
    try:
        completed = subprocess.run(
            command, check=False, capture_output=True, text=True, timeout=timeout
        )
    except subprocess.TimeoutExpired as exc:
        raise ScanError("tempo esgotado ao consultar o nmcli") from exc
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise ScanError(f"nmcli falhou: {detail or 'erro desconhecido'}")
    networks = parse_nmcli_output(completed.stdout)
    if not networks:
        raise ScanError("nenhuma rede foi retornada pelo nmcli")
    networks.sort(key=lambda n: (-(n.signal or -1), n.ssid.lower()))
    return networks


def parse_nmcli_output(output: str) -> list[Network]:
    networks: list[Network] = []
    for line in output.splitlines():
        if not line.strip():
            continue
        fields = _split_nmcli_line(line)
        if len(fields) < 6:
            continue
        ssid, bssid, signal, channel, frequency, security = fields[:6]
        if not ssid.strip():
            ssid = "(rede oculta)"
        networks.append(Network.from_dict({
            "ssid": ssid, "bssid": bssid, "signal": signal, "channel": channel,
            "frequency_mhz": frequency, "security": security, "wps": None,
            "notes": "Lido do Linux com nmcli; WPS não verificado nesta leitura.",
        }))
    return networks


def _split_nmcli_line(line: str) -> list[str]:
    fields: list[str] = []
    current: list[str] = []
    escaped = False
    for char in line:
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ":":
            fields.append("".join(current))
            current = []
        else:
            current.append(char)
    fields.append("".join(current))
    return fields
