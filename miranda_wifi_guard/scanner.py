"""Leitura de inventário Wi-Fi por JSON ou NetworkManager/nmcli."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .core import Network


class ScanError(RuntimeError):
    pass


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


def scan_with_nmcli(timeout: int = 20) -> list[Network]:
    """Lista redes visíveis pelo NetworkManager, sem conectar em nenhuma."""
    executable = shutil.which("nmcli")
    if not executable:
        raise ScanError(
            "nmcli não encontrado. Instale o NetworkManager no Linux "
            "ou use --input arquivo.json / --demo."
        )
    command = [
        executable,
        "-t",
        "-f",
        "SSID,BSSID,SIGNAL,CHAN,FREQ,SECURITY",
        "device",
        "wifi",
        "list",
        "--rescan",
        "yes",
    ]
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise ScanError("tempo esgotado ao consultar o nmcli") from exc
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise ScanError(f"nmcli falhou: {detail or 'erro desconhecido'}")
    networks = parse_nmcli_output(completed.stdout)
    if not networks:
        raise ScanError("nenhuma rede foi retornada pelo nmcli")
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
            "ssid": ssid,
            "bssid": bssid,
            "signal": signal,
            "channel": channel,
            "frequency_mhz": frequency,
            "security": security,
            "wps": None,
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
