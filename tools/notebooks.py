# Copyright 2026 NMLab
# SPDX-License-Identifier: GPL-3.0-or-later
"""Contrôle, met en forme, dessine et crée les notebooks du dépôt.

Règles : guide de style Python de Google, ruff (toutes les règles), pylint 10/10
et mypy strict. L'envoi vers la forge passe par le même contrôle.

Usage, depuis la racine du dépôt :
    python -m tools.notebooks check                  tout le dépôt
    python -m tools.notebooks check chemin.ipynb     un ou plusieurs fichiers
    python -m tools.notebooks fix chemin.ipynb       mise en forme automatique
    python -m tools.notebooks render chemin.ipynb    images fr et en
    python -m tools.notebooks new chemin.ipynb       copie du gabarit
"""

import argparse
import asyncio
import contextlib
import json
import logging
import os
import pathlib
import re
import runpy
import shutil
import sys
import tempfile
from typing import Any

import matplotlib as mpl
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
TEMPLATE = "templates/template-figure.ipynb"
STYLE = "nmlab_style.py"
CONFIGS = ("pyproject.toml", "pylintrc")
JOBS = min(4, os.cpu_count() or 1)

_NAME = re.compile(
    r"(macro/\d{2}-[a-z0-9-]+|ateliers/[a-z0-9-]+|marches/[a-z0-9-]+)"
    r"/fig\d{2}-[a-z0-9-]+\.ipynb"
)
_DYNAMIC_IMPORT = 'nm = importlib.import_module("nmlab_style")'
_DOWNLOAD = re.compile(r"(?ms)^urllib\.request\.urlretrieve\(\n.*?^\)\n")
_WAIVER = re.compile(r"#\s*(noqa|type:\s*ignore|pylint:\s*disable|fmt:\s*off)")
_LANG = re.compile(r'(?m)^LANG = "fr"')
_LICENSE = re.compile(
    r"# Copyright \d{4} NMLab\n# SPDX-License-Identifier: GPL-3\.0-or-later\n"
)

_logger = logging.getLogger(__name__)


def list_files() -> list[str]:
    """Liste les notebooks et les fichiers Python du dépôt.

    Returns:
        Les chemins, relatifs à la racine du dépôt.
    """
    folders = ("ateliers", "macro", "marches", "templates")
    notebooks = [p for name in folders for p in ROOT.glob(f"{name}/**/*.ipynb")]
    scripts = [ROOT / STYLE, *ROOT.glob("tools/*.py")]
    return sorted(str(p.relative_to(ROOT)) for p in [*notebooks, *scripts])


def read_code(path: str) -> str:
    """Lit le code d'un notebook.

    Args:
        path: Chemin du notebook, relatif à la racine.

    Returns:
        Le contenu de sa cellule de code.
    """
    notebook = json.loads((ROOT / path).read_text(encoding="utf-8"))
    return "".join(notebook["cells"][-1]["source"]) + "\n"


def write_code(path: str, code: str) -> None:
    """Remplace le code d'un notebook, sans toucher à son introduction.

    Args:
        path: Chemin du notebook, relatif à la racine.
        code: Nouveau contenu de la cellule de code.
    """
    file = ROOT / path
    notebook = json.loads(file.read_text(encoding="utf-8"))
    notebook["cells"][-1]["source"] = code.rstrip("\n").splitlines(
        keepends=True
    )
    text = json.dumps(notebook, ensure_ascii=False, indent=1)
    file.write_text(text + "\n", encoding="utf-8")


def find_structure_errors(path: str) -> list[str]:
    """Vérifie ce que les outils de code ne voient pas.

    Args:
        path: Chemin du notebook, relatif à la racine.

    Returns:
        Les défauts trouvés, en toutes lettres.
    """
    notebook: dict[str, Any] = json.loads(
        (ROOT / path).read_text(encoding="utf-8")
    )
    errors = []
    if path != TEMPLATE and not _NAME.fullmatch(path):
        errors.append("nom attendu : dossier/figNN-nom.ipynb, sans majuscule")
    kinds = [cell["cell_type"] for cell in notebook["cells"]]
    if kinds != ["markdown", "code"]:
        return [*errors, "attendu : une cellule de texte, puis une de code"]
    cell = notebook["cells"][-1]
    if cell.get("outputs") or cell.get("execution_count") is not None:
        errors.append("résultats enregistrés : les effacer avant l'envoi")
    code = "".join(cell["source"])
    if not _LICENSE.match(code):
        errors.append("en-tête de licence GPL absent : reprendre le gabarit")
    if "GNU GPL v3" not in "".join(notebook["cells"][0]["source"]):
        errors.append("licence GNU GPL v3 absente de l'introduction")
    if len(_LANG.findall(code)) != 1:
        errors.append('ligne LANG = "fr" absente')
    if _WAIVER.search(code):
        errors.append("exception aux règles : corriger le code à la place")
    return errors


def _module_name(path: str) -> str:
    """Donne à un notebook un nom de module Python.

    Args:
        path: Chemin du notebook, relatif à la racine.

    Returns:
        Le nom du fichier qui recevra son code.
    """
    stem = path.removesuffix(".ipynb").lower()
    return re.sub(r"[^a-z0-9]+", "_", stem) + ".py"


def _export(paths: list[str], folder: pathlib.Path, *, static: bool) -> None:
    """Copie le code à contrôler dans un dossier de travail.

    Args:
        paths: Notebooks et fichiers Python, relatifs à la racine.
        folder: Dossier de travail, vide.
        static: Vrai pour importer le style de façon classique. mypy connaît
            alors ses vrais types, que l'import après téléchargement lui cache.
    """
    for name in (*CONFIGS, STYLE):
        shutil.copy(ROOT / name, folder / name)
    if any(path.startswith("tools/") for path in paths):
        shutil.copytree(
            ROOT / "tools",
            folder / "tools",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
    for path in paths:
        if path.endswith(".ipynb"):
            code = read_code(path)
            if static:
                code = code.replace(_DYNAMIC_IMPORT, "import nmlab_style as nm")
            (folder / _module_name(path)).write_text(code, encoding="utf-8")


async def _run(
    folder: pathlib.Path, module: str, *arguments: str
) -> tuple[bool, str]:
    """Lance un outil Python dans un dossier.

    Args:
        folder: Dossier où lancer l'outil.
        module: Nom de l'outil.
        *arguments: Arguments de l'outil.

    Returns:
        Vrai si l'outil est satisfait, et ce qu'il a écrit.
    """
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        module,
        *arguments,
        cwd=folder,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    output, _ = await process.communicate()
    return process.returncode == 0, output.decode()


async def _run_checks(
    paths: list[str], folder: pathlib.Path
) -> dict[str, tuple[bool, str]]:
    """Lance les contrôles en parallèle.

    Args:
        paths: Notebooks et fichiers Python, relatifs à la racine.
        folder: Dossier de travail, vide.

    Returns:
        Le verdict et la sortie de chaque contrôle.
    """
    plain, static = folder / "plain", folder / "static"
    for target, is_static in ((plain, False), (static, True)):
        target.mkdir()
        _export(paths, target, static=is_static)
    files = [
        _module_name(path) if path.endswith(".ipynb") else path
        for path in paths
    ]
    score = ("--rcfile=pylintrc", "--score=y", "--fail-under=10")
    mypy = ("--no-error-summary", "--cache-dir=.mypy_cache")
    runs = {
        "mise en forme": _run(plain, "ruff", "format", "--diff", "-q", *files),
        "ruff": _run(
            plain, "ruff", "check", "--output-format", "concise", *files
        ),
        "pylint": _run(plain, "pylint", *score, f"-j{JOBS}", *files),
        "mypy": _run(plain, "mypy", *mypy, *files),
        "mypy, types du style": _run(static, "mypy", *mypy, *files),
    }
    return dict(zip(runs, await asyncio.gather(*runs.values()), strict=True))


def check(paths: list[str]) -> bool:
    """Contrôle des notebooks et des fichiers Python.

    Args:
        paths: Chemins relatifs à la racine.

    Returns:
        Vrai si toutes les règles sont respectées.
    """
    notebooks = [path for path in paths if path.endswith(".ipynb")]
    broken = {path: find_structure_errors(path) for path in notebooks}
    is_clean = True
    for path, errors in broken.items():
        for error in errors:
            is_clean = False
            _logger.error("%s : %s", path, error)
    if not is_clean:
        return False
    with tempfile.TemporaryDirectory() as folder:
        results = asyncio.run(_run_checks(paths, pathlib.Path(folder)))
    for name, (is_ok, output) in results.items():
        if is_ok:
            _logger.info("%s : aucun écart", name)
            continue
        is_clean = False
        report = output.strip()
        for path in notebooks:
            report = report.replace(_module_name(path), path)
        _logger.error("%s : à corriger\n%s", name, report)
    return is_clean


def fix(paths: list[str]) -> None:
    """Applique les corrections automatiques de ruff.

    Args:
        paths: Notebooks, relatifs à la racine.
    """
    with tempfile.TemporaryDirectory() as name:
        folder = pathlib.Path(name)
        _export(paths, folder, static=False)
        files = [_module_name(path) for path in paths]
        asyncio.run(_run(folder, "ruff", "check", "--fix", "-q", *files))
        asyncio.run(_run(folder, "ruff", "format", "-q", *files))
        for path, file in zip(paths, files, strict=True):
            write_code(path, (folder / file).read_text(encoding="utf-8"))


def render(paths: list[str], out: pathlib.Path) -> None:
    """Dessine chaque figure en français et en anglais, avec le style local.

    Args:
        paths: Notebooks, relatifs à la racine.
        out: Dossier qui reçoit les images WebP.
    """
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    mpl.use("Agg")
    sys.path.insert(0, str(ROOT))
    with tempfile.TemporaryDirectory() as folder, contextlib.chdir(folder):
        for path in paths:
            code = _DOWNLOAD.sub("", read_code(path))
            for lang in ("fr", "en"):
                script = pathlib.Path(folder, "figure.py")
                script.write_text(
                    _LANG.sub(f'LANG = "{lang}"', code), encoding="utf-8"
                )
                plt.close("all")
                runpy.run_path(str(script), run_name="__main__")
                image = out / f"{pathlib.Path(path).stem}-{lang}.webp"
                plt.gcf().savefig(
                    image, pil_kwargs={"quality": 92, "method": 6}
                )
                _logger.info("image : %s", image)


def create(path: str) -> None:
    """Crée un notebook à partir du gabarit.

    Args:
        path: Chemin du futur notebook, relatif à la racine.
    """
    target = ROOT / path
    if not _NAME.fullmatch(path):
        sys.exit("Nom attendu : macro/NN-chapitre/figNN-nom.ipynb")
    if target.exists():
        sys.exit(f"{path} existe déjà")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / TEMPLATE, target)
    _logger.info("créé : %s", target)


def main() -> None:
    """Lit la ligne de commande et lance l'action demandée."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description="Entretien des notebooks.")
    parser.add_argument("action", choices=["check", "fix", "render", "new"])
    parser.add_argument("paths", nargs="*", help="relatifs à la racine")
    parser.add_argument("--out", type=pathlib.Path, default="out")
    options = parser.parse_args()
    if options.action == "check":
        paths = options.paths or list_files()
        sys.exit(0 if check(paths) else 1)
    if not options.paths:
        parser.error("indiquer au moins un notebook")
    if options.action == "fix":
        fix(options.paths)
    elif options.action == "render":
        render(options.paths, options.out)
    else:
        for path in options.paths:
            create(path)


if __name__ == "__main__":
    main()
