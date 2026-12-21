"""Histórico local, comparação e tendência de auditorias."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DEFAULT_HISTORY = Path(".miranda-wifi-guard") / "history.json"


def load_history(path: str | Path = DEFAULT_HISTORY) -> list[dict[str, Any]]:
    file_path = Path(path)
    if not file_path.exists():
        return []
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return data if isinstance(data, list) else []


def append_history(audit: dict[str, Any], path: str | Path = DEFAULT_HISTORY) -> list[dict[str, Any]]:
    file_path = Path(path)
    history = load_history(file_path)
    history.append(audit)
    history = history[-100:]
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(
        json.dumps(history, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return history


def compare_audits(current: dict[str, Any], previous: dict[str, Any] | None) -> dict[str, Any]:
    if not previous:
        return {
            "available": False,
            "message": "Primeira auditoria registrada. Rode novamente para comparar.",
            "score_delta": None,
            "improved_networks": [],
            "worsened_networks": [],
            "new_networks": [],
            "removed_networks": [],
        }
    current_map = {_key(item): item for item in current.get("results", [])}
    previous_map = {_key(item): item for item in previous.get("results", [])}
    improved, worsened = [], []
    for key in sorted(current_map.keys() & previous_map.keys()):
        delta = current_map[key]["score"] - previous_map[key]["score"]
        entry = {
            "ssid": current_map[key]["network"]["ssid"],
            "before": previous_map[key]["score"],
            "after": current_map[key]["score"],
            "delta": delta,
        }
        if delta > 0:
            improved.append(entry)
        elif delta < 0:
            worsened.append(entry)
    return {
        "available": True,
        "message": "Comparação com a auditoria anterior concluída.",
        "score_delta": current["summary"]["average_score"] - previous["summary"]["average_score"],
        "improved_networks": improved,
        "worsened_networks": worsened,
        "new_networks": sorted(
            current_map[key]["network"]["ssid"]
            for key in current_map.keys() - previous_map.keys()
        ),
        "removed_networks": sorted(
            previous_map[key]["network"]["ssid"]
            for key in previous_map.keys() - current_map.keys()
        ),
    }


def score_trend(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "generated_at": item.get("generated_at", ""),
            "source": item.get("source", ""),
            "score": item.get("summary", {}).get("average_score", 0),
            "networks": item.get("summary", {}).get("networks", 0),
        }
        for item in history[-20:]
    ]


def _key(result: dict[str, Any]) -> str:
    network = result.get("network", {})
    return (network.get("bssid") or network.get("ssid") or "").lower()
