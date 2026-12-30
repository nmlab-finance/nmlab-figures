#!/usr/bin/env python3
"""Envoie des fichiers du miroir local vers la forge NMLab, en un seul commit.

Usage : push_to_forge.py "<message>" <chemins relatifs…>
        push_to_forge.py "<message>" --delete <chemins relatifs…>

La forge (source.nmlab.io/nicolas/nmlab-figures) est le dépôt principal. Elle recopie
chaque commit sur GitHub, que Google Colab sait ouvrir : ne jamais écrire sur GitHub
directement, la copie suivante l'effacerait.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

TOOLS = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.normpath(os.path.join(TOOLS, "..", "nmlab-figures"))
API = "https://source.nmlab.io/api/v1/repos/nicolas/nmlab-figures/"
MIRROR = "https://api.github.com/repos/nmlab-finance/nmlab-figures/commits/main"
TOKEN_FILE = os.path.expanduser("~/cms-workspace/.forge-token")


def call(method: str, path: str, payload: dict | None = None) -> dict:
    """Appelle l'API de la forge ; arrête le script sur un refus."""
    with open(TOKEN_FILE, encoding="utf-8") as handle:
        token = handle.read().strip()
    request = urllib.request.Request(
        API + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization": f"token {token}", "Content-Type": "application/json"},
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"  ✗ forge HTTP {error.code} : {error.read().decode()[:300]}")


def remote_files() -> dict[str, str]:
    """Empreinte Git de chaque fichier présent sur la forge."""
    files: dict[str, str] = {}
    page = 1
    while True:
        tree = call("GET", f"git/trees/main?recursive=true&per_page=1000&page={page}")
        files.update({item["path"]: item["sha"] for item in tree["tree"] if item["type"] == "blob"})
        if not tree.get("truncated") or not tree["tree"]:
            return files
        page += 1


def blob_sha(content: bytes) -> str:
    """Empreinte que Git donnerait à ce contenu."""
    return hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()


def push(message: str, paths: list[str], delete: bool = False) -> None:
    """Crée, met à jour ou supprime les fichiers en un commit ; les inchangés sont ignorés."""
    remote = remote_files()
    changes: list[dict[str, str]] = []
    for path in paths:
        path = path.replace(os.sep, "/")
        if delete:
            if path in remote:
                changes.append({"operation": "delete", "path": path, "sha": remote[path]})
            continue
        with open(os.path.join(REPO_DIR, path), "rb") as handle:
            content = handle.read()
        if remote.get(path) == blob_sha(content):
            continue
        change = {"operation": "create", "path": path, "content": base64.b64encode(content).decode()}
        if path in remote:
            change |= {"operation": "update", "sha": remote[path]}
        changes.append(change)
    if not changes:
        print("  = rien à envoyer, la forge est à jour")
        return
    result = call("POST", "contents", {"branch": "main", "message": message, "files": changes})
    sha = result["commit"]["sha"]
    print(f"  ✓ {len(changes)} fichier(s) en un commit → {sha[:9]}")
    for _ in range(6):                             # la copie GitHub suit en quelques secondes
        time.sleep(4)
        try:
            with urllib.request.urlopen(MIRROR, timeout=20) as response:
                if json.load(response)["sha"] == sha:
                    print("  ✓ copie GitHub à jour (Colab)")
                    return
        except urllib.error.URLError:
            break
    print("  ! copie GitHub pas encore confirmée : voir Paramètres > Miroir sur la forge")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    text, *rest = sys.argv[1:]
    push(text, [arg for arg in rest if arg != "--delete"], delete="--delete" in rest)
