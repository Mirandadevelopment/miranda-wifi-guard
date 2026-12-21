"""Persistência local do sistema Miranda Wi-Fi Guard.

Tudo fica num JSON dentro de ``.miranda-wifi-guard/`` (pasta já ignorada
pelo Git), fora dos relatórios públicos. Nada sai deste computador.
Dados de demonstração fictícia ficam marcados como ``is_demo`` nos scans
e nunca se misturam com cliente real sem o rótulo.
"""

from __future__ import annotations

import json
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DATA_DIR = Path(".miranda-wifi-guard")
MAX_SCANS = 100


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class LocalStore:
    """Estado local: scans, clientes autorizados, checklist e relatórios."""

    def __init__(self, root: str | Path = DEFAULT_DATA_DIR):
        self.root = Path(root)
        self.state_path = self.root / "state.json"
        self.reports_dir = self.root / "reports"
        self._lock = threading.Lock()
        self._state = self._load()

    # ------------------------------------------------------------- base
    def _load(self) -> dict[str, Any]:
        defaults: dict[str, Any] = {
            "scans": [], "clients": [], "checklist": {}, "reports": [],
        }
        if not self.state_path.exists():
            return defaults
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return defaults
        if not isinstance(data, dict):
            return defaults
        for key, value in defaults.items():
            if not isinstance(data.get(key), type(value)):
                data[key] = value
        return data

    def _save(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(self._state, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        tmp.replace(self.state_path)

    # ------------------------------------------------------------ scans
    def add_scan(self, audit: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._state["scans"].append(audit)
            self._state["scans"] = self._state["scans"][-MAX_SCANS:]
            self._save()
            return audit

    def scans(self) -> list[dict[str, Any]]:
        return list(self._state["scans"])

    def last_scan(self, source_kind: str | None = None) -> dict[str, Any] | None:
        for audit in reversed(self._state["scans"]):
            if source_kind is None or audit.get("source_kind") == source_kind:
                return audit
        return None

    # --------------------------------------------------------- clientes
    def clients(self) -> list[dict[str, Any]]:
        return list(self._state["clients"])

    def get_client(self, client_id: str) -> dict[str, Any] | None:
        for client in self._state["clients"]:
            if client.get("id") == client_id:
                return client
        return None

    def upsert_client(self, data: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            client = dict(data)
            client_id = str(client.get("id") or "").strip()
            existing = self.get_client(client_id) if client_id else None
            if existing is None:
                slug = re.sub(r"[^a-z0-9]+", "-", str(client.get("company", "")).lower()).strip("-")
                client_id = f"{slug or 'cliente'}-{uuid.uuid4().hex[:8]}"
                client["id"] = client_id
                client.setdefault("created_at", _now())
                self._state["clients"].append(client)
            else:
                created = existing.get("created_at")
                existing.clear()
                existing.update(client)
                existing["id"] = client_id
                if created:
                    existing.setdefault("created_at", created)
                client = existing
            client["updated_at"] = _now()
            self._save()
            return client

    # -------------------------------------------------------- checklist
    def checklist_state(self) -> dict[str, list[str]]:
        return {key: list(value) for key, value in self._state["checklist"].items()}

    def set_checklist_item(self, network_key: str, item_id: str, done: bool) -> list[str]:
        with self._lock:
            items = self._state["checklist"].setdefault(network_key, [])
            if done and item_id not in items:
                items.append(item_id)
            if not done and item_id in items:
                items.remove(item_id)
            self._save()
            return list(items)

    # -------------------------------------------------------- relatórios
    def add_report(self, meta: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._state["reports"].append(meta)
            self._state["reports"] = self._state["reports"][-100:]
            self._save()
            return meta

    def reports(self) -> list[dict[str, Any]]:
        return list(self._state["reports"])
