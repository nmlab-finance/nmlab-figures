# Copyright 2026 NMLab
# SPDX-License-Identifier: GPL-3.0-or-later
"""Envoie des fichiers du dépôt local vers la forge NMLab, en un seul commit.

Usage, depuis la racine du dépôt :
    python -m tools.push_to_forge "<message>" <chemins relatifs…>
    python -m tools.push_to_forge "<message>" --delete <chemins relatifs…>

Le code est contrôlé avant l'envoi (voir notebooks.py) : au moindre écart, rien
ne part. La forge (source.nmlab.io/nicolas/nmlab-figures) est le dépôt
principal. Elle recopie chaque commit sur GitHub, que Google Colab sait ouvrir :
ne jamais écrire sur GitHub directement, la copie suivante l'effacerait.
"""

import argparse
import base64
import hashlib
import json
import logging
import pathlib
import sys
import time
from typing import Any
import urllib.error
import urllib.request

from tools import notebooks

FORGE = "source.nmlab.io/api/v1/repos/nicolas/nmlab-figures"
MIRROR = "api.github.com/repos/nmlab-finance/nmlab-figures/commits/main"
TOKEN_FILE = pathlib.Path("~/cms-workspace/.forge-token").expanduser()

_logger = logging.getLogger(__name__)


def call_forge(
    method: str, path: str, payload: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Appelle l'API de la forge et arrête le script sur un refus.

    Args:
        method: Méthode HTTP.
        path: Suite de l'adresse, après celle du dépôt.
        payload: Corps de la requête, ou None.

    Returns:
        La réponse de la forge.
    """
    token = TOKEN_FILE.read_text(encoding="utf-8").strip()
    try:
        with urllib.request.urlopen(
            urllib.request.Request(
                f"https://{FORGE}/{path}",
                data=json.dumps(payload).encode() if payload else None,
                headers={
                    "Authorization": f"token {token}",
                    "Content-Type": "application/json",
                },
                method=method,
            ),
            timeout=120,
        ) as response:
            answer: dict[str, Any] = json.load(response)
    except urllib.error.HTTPError as error:
        reason = error.read().decode()[:300]
        sys.exit(f"Refus de la forge, HTTP {error.code} : {reason}")
    return answer


def list_remote_files() -> dict[str, str]:
    """Relève les fichiers présents sur la forge.

    Returns:
        L'empreinte Git de chaque fichier, par chemin.
    """
    files: dict[str, str] = {}
    page = 1
    while True:
        query = f"recursive=true&per_page=1000&page={page}"
        tree = call_forge("GET", f"git/trees/main?{query}")
        files |= {
            item["path"]: item["sha"]
            for item in tree["tree"]
            if item["type"] == "blob"
        }
        if not tree.get("truncated") or not tree["tree"]:
            return files
        page += 1


def hash_blob(content: bytes) -> str:
    """Calcule l'empreinte que Git donnerait à un contenu.

    Args:
        content: Contenu du fichier.

    Returns:
        L'empreinte, en hexadécimal.
    """
    header = f"blob {len(content)}\0".encode()
    return hashlib.sha1(header + content, usedforsecurity=False).hexdigest()


def list_changes(
    paths: list[str], remote: dict[str, str], *, delete: bool
) -> list[dict[str, str]]:
    """Prépare les modifications à envoyer ; les fichiers inchangés sont omis.

    Args:
        paths: Chemins relatifs à la racine.
        remote: Empreintes des fichiers de la forge.
        delete: Vrai pour supprimer ces chemins de la forge.

    Returns:
        Les modifications, au format de l'API.
    """
    if delete:
        return [
            {"operation": "delete", "path": path, "sha": remote[path]}
            for path in paths
            if path in remote
        ]
    changes = []
    for path in paths:
        content = (notebooks.ROOT / path).read_bytes()
        if remote.get(path) == hash_blob(content):
            continue
        change = {
            "operation": "create",
            "path": path,
            "content": base64.b64encode(content).decode(),
        }
        if path in remote:
            change |= {"operation": "update", "sha": remote[path]}
        changes.append(change)
    return changes


def is_mirrored(sha: str) -> bool:
    """Attend que GitHub ait reçu un commit.

    Args:
        sha: Identifiant du commit.

    Returns:
        Vrai si la copie est arrivée en moins d'une demi-minute.
    """
    for _ in range(6):
        time.sleep(4)
        try:
            with urllib.request.urlopen(
                f"https://{MIRROR}", timeout=20
            ) as response:
                if json.load(response)["sha"] == sha:
                    return True
        except urllib.error.URLError:
            return False
    return False


def check_before_push(paths: list[str]) -> bool:
    """Contrôle les fichiers à envoyer.

    Le style et les réglages valent pour tous les notebooks : s'ils changent,
    tout le dépôt est contrôlé.

    Args:
        paths: Chemins relatifs à la racine.

    Returns:
        Vrai si rien n'empêche l'envoi.
    """
    if {notebooks.STYLE, *notebooks.CONFIGS} & set(paths):
        return notebooks.check(notebooks.list_files())
    code = [path for path in paths if path.endswith((".ipynb", ".py"))]
    return not code or notebooks.check(code)


def main() -> None:
    """Contrôle les fichiers, les envoie et attend la copie GitHub."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description="Envoi vers la forge.")
    parser.add_argument("message", help="message du commit")
    parser.add_argument("paths", nargs="+", help="relatifs à la racine")
    parser.add_argument("--delete", action="store_true")
    options = parser.parse_args()
    if not options.delete and not check_before_push(options.paths):
        sys.exit("Rien n'est envoyé : corriger les écarts ci-dessus.")
    changes = list_changes(
        options.paths, list_remote_files(), delete=options.delete
    )
    if not changes:
        _logger.info("Rien à envoyer : la forge est à jour.")
        return
    commit = {"branch": "main", "message": options.message, "files": changes}
    sha = call_forge("POST", "contents", commit)["commit"]["sha"]
    _logger.info("%d fichier(s) envoyé(s), commit %s", len(changes), sha[:9])
    if is_mirrored(sha):
        _logger.info("Copie GitHub à jour, Colab peut les ouvrir.")
    else:
        _logger.warning(
            "Copie GitHub pas confirmée : voir Paramètres > Miroir sur la forge"
        )


if __name__ == "__main__":
    main()
