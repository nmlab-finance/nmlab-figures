# Copyright 2026 NMLab
# SPDX-License-Identifier: GPL-3.0-or-later
"""Style NMLab pour matplotlib : le design des figures de nmlab.io.

Module partagé par tous les notebooks du dépôt, dans Colab ou en local.

Exemple :

    import nmlab_style as nm

    nm.setup()
    gdp = nm.load_fred("GDPC1", start="2000")
    fig = nm.figure(height_px=1045)
    ax = nm.axes(fig)
    ax.plot(gdp.index, gdp, color=nm.COLORS["blue"])
    nm.year_axis(ax, every=5)
    nm.header(fig, "Titre", "Sous-titre")
    nm.footer(fig, "Note de bas de figure. Source : FRED.")
"""

import datetime as dt
import io
import logging
import pathlib
import textwrap
from typing import Any
import urllib.request
import zipfile

import matplotlib as mpl
from matplotlib import axes as mpl_axes
from matplotlib import figure as mpl_figure
from matplotlib import font_manager
from matplotlib import patches
from matplotlib import ticker
import matplotlib.pyplot as plt
import pandas as pd

# Couleurs du design system.
COLORS: dict[str, str] = {
    "bg": "#0d1826",  # fond de figure
    "card": "#17233a",  # cartes et encarts
    "edge": "#31405c",  # liserés, axes, bandes de récession
    "text": "#f3f6fb",  # titres
    "muted": "#8ba0bd",  # sous-titres, axes, notes
    "grid": "#1e2e46",  # grille discrète
    "blue": "#3399dd",
    "blue2": "#3f9fe0",
    "rose": "#f46079",
    "amber": "#e6a93c",
    "teal": "#39b3a6",
    "green": "#4bb573",
}

WIDTH_PX = 1747  # largeur standard des figures NMLab
DPI = 100

_INTER_WEIGHTS = ("Regular", "Medium", "SemiBold", "Bold", "ExtraBold")
_EPOCH = dt.date(1970, 1, 1)  # origine des dates de matplotlib

_logger = logging.getLogger(__name__)


def _install_inter() -> None:
    """Télécharge la police Inter, une seule fois, et la déclare."""
    cache = pathlib.Path.home() / ".cache" / "nmlab_fonts"
    cache.mkdir(parents=True, exist_ok=True)
    paths = {name: cache / f"Inter-{name}.ttf" for name in _INTER_WEIGHTS}
    if not all(path.exists() for path in paths.values()):
        with urllib.request.urlopen(
            "https://github.com/rsms/inter/releases/download/v4.1/"
            "Inter-4.1.zip",
            timeout=60,
        ) as response:
            archive = io.BytesIO(response.read())
        with zipfile.ZipFile(archive) as fonts:
            for name, path in paths.items():
                path.write_bytes(fonts.read(f"extras/ttf/Inter-{name}.ttf"))
    for path in paths.values():
        font_manager.fontManager.addfont(path)


def setup() -> dict[str, str]:
    """Applique à matplotlib la police Inter et le thème sombre NMLab.

    Sans réseau, la police par défaut de matplotlib est conservée.

    Returns:
        Les couleurs du design system, par nom.
    """
    try:
        _install_inter()
        mpl.rcParams["font.family"] = "Inter"
    except (OSError, KeyError, zipfile.BadZipFile) as error:
        _logger.warning("Police Inter indisponible : %s", error)
    mpl.rcParams.update(
        {
            "figure.facecolor": COLORS["bg"],
            "savefig.facecolor": COLORS["bg"],
            "axes.facecolor": COLORS["bg"],
            "axes.edgecolor": COLORS["edge"],
            "axes.linewidth": 1.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.labelcolor": COLORS["muted"],
            "axes.labelsize": 20,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.color": COLORS["grid"],
            "grid.linewidth": 1.2,
            "xtick.color": COLORS["edge"],
            "ytick.color": COLORS["edge"],
            "xtick.labelcolor": COLORS["muted"],
            "ytick.labelcolor": COLORS["muted"],
            "xtick.labelsize": 20,
            "ytick.labelsize": 20,
            "text.color": COLORS["text"],
            "font.size": 20,
            "lines.linewidth": 2.9,
            "figure.dpi": DPI,
        }
    )
    return COLORS


def load_fred(series_id: str, start: str | None = None) -> pd.Series:
    """Charge une série de FRED (CSV public, sans clé).

    Args:
        series_id: Code FRED de la série, par exemple « GDPC1 ».
        start: Début de la période, par exemple « 1995 », ou None pour tout
            l'historique.

    Returns:
        La série, indexée par date.
    """
    table = pd.read_csv(
        f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}",
        index_col="observation_date",
        parse_dates=True,
    )
    series: pd.Series = table[series_id]
    return series.loc[start:] if start else series


def figure(height_px: int = 1045) -> mpl_figure.Figure:
    """Crée une figure au format NMLab : 1747 pixels de large, fond sombre.

    Args:
        height_px: Hauteur de la figure, en pixels.

    Returns:
        La figure vide.
    """
    return plt.figure(figsize=(WIDTH_PX / DPI, height_px / DPI), dpi=DPI)


def _height_px(fig: mpl_figure.Figure) -> float:
    """Mesure la hauteur d'une figure.

    Args:
        fig: Figure à mesurer.

    Returns:
        La hauteur, en pixels.
    """
    return float(fig.get_size_inches()[1]) * DPI


def axes(
    fig: mpl_figure.Figure,
    *,
    left: float = 0.075,
    right: float = 0.982,
    top: float | None = None,
    bottom: float | None = None,
) -> mpl_axes.Axes:
    """Ajoute des axes qui laissent la place du titre et de la note.

    Args:
        fig: Figure à compléter.
        left: Bord gauche, en part de la largeur.
        right: Bord droit, en part de la largeur.
        top: Bord haut, en part de la hauteur, ou None pour la marge standard.
        bottom: Bord bas, en part de la hauteur, ou None pour la marge
            standard.

    Returns:
        Les axes créés.
    """
    height_px = _height_px(fig)
    if top is None:
        top = 1 - 258 / height_px
    if bottom is None:
        bottom = 160 / height_px
    return fig.add_axes((left, bottom, right - left, top - bottom))


def header(
    fig: mpl_figure.Figure, title: str, subtitle: str | None = None
) -> None:
    """Écrit le titre et le sous-titre, en haut à gauche.

    Args:
        fig: Figure à compléter.
        title: Titre de la figure.
        subtitle: Sous-titre, ou None pour s'en passer.
    """
    height_px = _height_px(fig)
    fig.text(
        0.0458,
        1 - 38 / height_px,
        title,
        fontsize=36,
        fontweight=800,
        color=COLORS["text"],
        va="top",
        ha="left",
    )
    if subtitle:
        fig.text(
            0.0458,
            1 - 102 / height_px,
            subtitle,
            fontsize=21.5,
            color=COLORS["muted"],
            va="top",
            ha="left",
        )


def footer(
    fig: mpl_figure.Figure, note: str | None = None, *, signature: bool = True
) -> None:
    """Écrit la note en bas à gauche et la signature en bas à droite.

    Args:
        fig: Figure à compléter.
        note: Texte de la note, ou None pour s'en passer.
        signature: Vrai pour ajouter la signature « NMLab ».
    """
    height_px = _height_px(fig)
    if note:
        fig.text(
            0.0458,
            14 / height_px,
            note,
            fontsize=16.5,
            color=COLORS["muted"],
            va="bottom",
            ha="left",
            linespacing=1.65,
        )
    if signature:
        fig.text(
            0.9715,
            14 / height_px,
            "▪ NMLab",
            fontsize=16.5,
            color=COLORS["muted"],
            va="bottom",
            ha="right",
        )


def blank_axes(fig: mpl_figure.Figure) -> mpl_axes.Axes:
    """Ajoute une toile plein cadre, sans axes ni grille, pour les schémas.

    Les coordonnées sont des pixels, l'origine est en bas à gauche. Une unité
    vaut un pixel dans les deux directions : les coins de `card` restent ronds.

    Args:
        fig: Figure à compléter.

    Returns:
        Les axes créés.
    """
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, WIDTH_PX)
    ax.set_ylim(0, _height_px(fig))
    ax.axis("off")
    return ax


def card(  # noqa: PLR0913 : signature employée par les notebooks publiés
    ax: mpl_axes.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    edge: str,
    fill: str | None = None,
    lw: float = 2.4,
    radius: float = 16,
) -> patches.FancyBboxPatch:
    """Dessine une carte arrondie sur une toile de `blank_axes`.

    Args:
        ax: Axes sur lesquels dessiner.
        x: Bord gauche, en pixels.
        y: Bord bas, en pixels.
        w: Largeur, en pixels.
        h: Hauteur, en pixels.
        edge: Couleur du liseré.
        fill: Couleur du fond, ou None pour celle des cartes.
        lw: Épaisseur du liseré.
        radius: Rayon des coins, en pixels.

    Returns:
        La carte dessinée.
    """
    box = patches.FancyBboxPatch(
        (x + radius, y + radius),
        w - 2 * radius,
        h - 2 * radius,
        boxstyle=f"round,pad={radius},rounding_size={radius}",
        linewidth=lw,
        edgecolor=edge,
        facecolor=fill or COLORS["card"],
        zorder=2,
    )
    ax.add_patch(box)
    return box


def wrap_text(
    ax: mpl_axes.Axes,
    xy: tuple[float, float],
    text: str,
    *,
    chars: int = 42,
    **style: str | float,
) -> int:
    """Écrit un texte replié sur plusieurs lignes.

    Args:
        ax: Axes sur lesquels écrire.
        xy: Position du coin supérieur gauche, en pixels.
        text: Texte à écrire ; ses retours à la ligne sont conservés.
        chars: Nombre maximal de caractères par ligne.
        **style: Réglages transmis à matplotlib : fontsize, color, etc.

    Returns:
        Le nombre de lignes écrites.
    """
    lines: list[str] = []
    for paragraph in text.split("\n"):
        lines += textwrap.wrap(paragraph, chars) or [""]
    defaults: dict[str, Any] = {
        "fontsize": 19,
        "color": COLORS["muted"],
        "fontweight": 500,
        "ha": "left",
        "va": "top",
        "linespacing": 1.5,
        "zorder": 5,
    }
    settings: dict[str, Any] = {**defaults, **style}
    ax.text(*xy, "\n".join(lines), **settings)
    return len(lines)


def day(date: str | dt.date) -> float:
    """Convertit une date en position sur un axe de dates.

    Args:
        date: Date au format AAAA-MM-JJ, ou objet date (« Timestamp » compris).

    Returns:
        Le nombre de jours depuis le 1er janvier 1970, unité de matplotlib.
    """
    moment = pd.Timestamp(date)
    return float((moment - pd.Timestamp(_EPOCH)) / pd.Timedelta(days=1))


def thousands(lang: str = "fr") -> ticker.Formatter:
    """Prépare les graduations de grands nombres : 845 000 ou 845,000.

    Args:
        lang: Langue des nombres, « fr » ou « en ».

    Returns:
        Le formateur à donner à un axe.
    """
    separator = " " if lang == "fr" else ","
    return ticker.FuncFormatter(
        lambda value, _: f"{value:,.0f}".replace(",", separator)
    )


class _YearLocator(ticker.Locator):
    """Place une graduation au 1er janvier, toutes les `every` années."""

    def __init__(self, every: int) -> None:
        """Retient l'écart demandé.

        Args:
            every: Écart entre deux graduations, en années.
        """
        self._every = every

    def __call__(self) -> list[float]:
        """Calcule les graduations de l'intervalle affiché.

        Returns:
            Les positions, en jours depuis l'origine de matplotlib.
        """
        if self.axis is None:
            return []
        return self.tick_values(*self.axis.get_view_interval())

    def tick_values(self, vmin: float, vmax: float) -> list[float]:
        """Calcule les graduations d'un intervalle.

        Args:
            vmin: Début de l'intervalle, en jours.
            vmax: Fin de l'intervalle, en jours.

        Returns:
            Les positions, en jours depuis l'origine de matplotlib.
        """
        first = _day_to_date(vmin).year // self._every
        last = -(-_day_to_date(vmax).year // self._every)
        return [
            (dt.date(number * self._every, 1, 1) - _EPOCH).days
            for number in range(first, last + 1)
        ]


def _day_to_date(position: float) -> dt.date:
    """Convertit une position de matplotlib en date.

    Args:
        position: Nombre de jours depuis l'origine de matplotlib.

    Returns:
        La date correspondante.
    """
    return _EPOCH + dt.timedelta(days=float(position))


def year_axis(ax: mpl_axes.Axes, every: int | None = None) -> None:
    """Gradue l'axe horizontal en années.

    Args:
        ax: Axes dont l'abscisse est une date.
        every: Écart entre deux graduations, en années, ou None pour laisser
            matplotlib choisir.
    """
    if every is not None:
        ax.xaxis.set_major_locator(_YearLocator(every))
    ax.xaxis.set_major_formatter(
        ticker.FuncFormatter(lambda day, _: str(_day_to_date(day).year))
    )
