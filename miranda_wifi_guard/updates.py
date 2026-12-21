"""Verificação de atualização do Miranda Wi-Fi Guard.

Consulta somente a API pública de Releases do GitHub, sem token, quando o
usuário pede. Nunca baixa nem substitui código automaticamente: apenas
informa se há versão nova, mostra as novidades e o link oficial para a
pessoa decidir e baixar com confirmação.

Autor: Allan Miranda (Mirandadeveloper).
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any, Callable

from . import __version__

REPO = "Mirandadevelopment/miranda-wifi-guard"
REPO_URL = f"https://github.com/{REPO}"
RELEASES_URL = f"{REPO_URL}/releases"
CHANGELOG_URL = f"{REPO_URL}/blob/main/CHANGELOG.md"
LATEST_RELEASE_API = f"https://api.github.com/repos/{REPO}/releases/latest"

_VERSION_RE = re.compile(
    r"^v?(\d+)\.(\d+)\.(\d+)"
    r"(?:-([0-9A-Za-z.-]+))?"
    r"(?:\+[0-9A-Za-z.-]+)?$"
)


def parse_version(value: str) -> tuple[tuple[int, int, int], tuple[str, ...]] | None:
    """Converte 'v1.2.3' ou '1.2.3-beta.1' em chave comparável SemVer.

    Retorna None para texto que não é versão válida. Pré-lançamento
    (com hífen) é menor que a versão final de mesmo número, como manda
    o Semantic Versioning.
    """
    match = _VERSION_RE.match(str(value or "").strip())
    if not match:
        return None
    core = (int(match.group(1)), int(match.group(2)), int(match.group(3)))
    prerelease = tuple(match.group(4).split(".")) if match.group(4) else ()
    return core, prerelease


def _prerelease_key(parts: tuple[str, ...]) -> tuple:
    # Sem pré-lançamento = versão final, maior que qualquer pré-lançamento.
    if not parts:
        return (1,)
    key: list[tuple[int, int, str]] = []
    for part in parts:
        if part.isdigit():
            key.append((0, int(part), ""))
        else:
            key.append((1, 0, part))
    return (0, tuple(key))


def compare_versions(a: str, b: str) -> int | None:
    """Compara duas versões SemVer: -1 se a<b, 0 se iguais, 1 se a>b.

    Retorna None se alguma das duas não for versão válida.
    """
    parsed_a, parsed_b = parse_version(a), parse_version(b)
    if parsed_a is None or parsed_b is None:
        return None
    key_a = (parsed_a[0], _prerelease_key(parsed_a[1]))
    key_b = (parsed_b[0], _prerelease_key(parsed_b[1]))
    return (key_a > key_b) - (key_a < key_b)


def is_newer(candidate: str, current: str = __version__) -> bool:
    result = compare_versions(candidate, current)
    return result is not None and result > 0


def _safe_release_url(url: Any) -> str:
    text = str(url or "")
    if text.startswith(f"{REPO_URL}/releases/"):
        return text
    return RELEASES_URL


def _fetch_latest_release(timeout: float = 6.0) -> dict[str, Any]:
    request = urllib.request.Request(
        LATEST_RELEASE_API,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"miranda-wifi-guard/{__version__}",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("resposta inesperada da API do GitHub")
    return data


def check_for_update(
    current: str = __version__,
    fetch_fn: Callable[[], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Verifica a última release pública e compara com a versão atual.

    Nunca baixa código. Em qualquer falha (sem internet, sem release
    publicada, limite da API), retorna ok=False com explicação amigável
    e o link oficial para conferir manualmente.
    """
    base: dict[str, Any] = {
        "current_version": current,
        "repo_url": REPO_URL,
        "releases_url": RELEASES_URL,
        "changelog_url": CHANGELOG_URL,
        "auto_download": False,
    }
    try:
        release = (fetch_fn or _fetch_latest_release)()
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {**base, "ok": False, "update_available": False,
                    "error": "Ainda não há release publicada no GitHub. "
                             "A versão atual continua valendo; confira em breve."}
        if exc.code in {403, 429}:
            return {**base, "ok": False, "update_available": False,
                    "error": "O GitHub limitou as consultas agora. "
                             "Tente de novo daqui a pouco ou confira pelo link."}
        return {**base, "ok": False, "update_available": False,
                "error": f"O GitHub respondeu erro {exc.code}. Tente de novo mais tarde."}
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        return {**base, "ok": False, "update_available": False,
                "error": "Não consegui consultar o GitHub agora "
                         f"(sem internet ou rede bloqueada: {exc}). "
                         "Nada foi baixado; tente de novo quando estiver online."}

    tag = str(release.get("tag_name") or "").strip()
    latest = tag.lstrip("vV")
    comparison = compare_versions(latest, current)
    if comparison is None:
        return {**base, "ok": False, "update_available": False,
                "error": f"A última release tem tag inesperada ({tag or 'vazia'}). "
                         "Confira manualmente pelo link oficial."}

    notes = str(release.get("body") or "").strip()
    return {
        **base,
        "ok": True,
        "update_available": comparison > 0,
        "latest_version": latest,
        "tag": tag,
        "release_name": str(release.get("name") or tag),
        "published_at": str(release.get("published_at") or ""),
        "notes": notes[:4000],
        "release_url": _safe_release_url(release.get("html_url")),
        "message": (
            f"Versão nova disponível: v{latest} (você está na v{current}). "
            "Nada foi baixado automaticamente. Abra a release, leia as "
            "novidades e baixe só se quiser atualizar."
            if comparison > 0 else
            f"Você já está na versão mais recente publicada (v{current})."
        ),
    }
