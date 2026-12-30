#!/usr/bin/env python3
"""Notebooks Colab des 14 figures des chapitres 25 et 26.

Le code de production vit dans ~/cms-workspace/ch2526/figs.py et lit des CSV
locaux ; on le transpose ici en cellules autonomes qui rechargent les séries
depuis FRED (ou la BCE pour M3) : ou embarquent les points quand la source
n'est pas rejouable.
"""
import sys, os, re, inspect
sys.path.insert(0, "/home/claudeagent/cms-workspace/nmlab-figures-tools")
sys.path.insert(0, "/home/claudeagent/cms-workspace/ch2526")
os.chdir("/home/claudeagent/cms-workspace/ch2526")
import nb_kit
import figs as F

META = {
 "agregats": dict(num="22", title_fr="Masse monétaire M1, M2 : ce que ces agrégats mesurent vraiment",
            title_en="Money Supply M1, M2: What These Aggregates Really Measure",
            slug_fr="masse-monetaire-m1-m2", slug_en="money-supply-m1-m2",
            dir="macro/22-masse-monetaire-m1-m2"),
 "quantitative": dict(num="23", title_fr="La théorie quantitative de la monnaie (MV = PQ) : relier monnaie, prix et activité",
            title_en="The Quantity Theory of Money (MV = PQ): Linking Money, Prices and Activity",
            slug_fr="theorie-quantitative-monnaie-mv-pq", slug_en="quantity-theory-of-money",
            dir="macro/23-theorie-quantitative-monnaie"),
}

PRELUDE = '''import numpy as np
import pandas as pd
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

C, W = nm.COLORS, nm.WIDTH_PX

EA_M3_KEY = "BSI/M.U2.Y.V.M30.X.1.U2.2300.Z01.E"   # encours M3 zone euro (BCE)


def load(series_id: str, start: str | None = None, end: str | None = None) -> pd.Series:
    """Charge une série en direct : FRED, ou le portail de la BCE pour « EA_M3 »."""
    if series_id == "EA_M3":
        url = (f"https://data-api.ecb.europa.eu/service/data/{EA_M3_KEY}"
               "?format=csvdata&detail=dataonly")
        raw = pd.read_csv(url)
        s = pd.Series(raw["OBS_VALUE"].values,
                      index=pd.PeriodIndex(raw["TIME_PERIOD"], freq="M").to_timestamp())
        s = s.sort_index() / 1000.0                 # millions -> milliards d'euros
    else:
        s = nm.load_fred(series_id)
    return s.loc[start:end]


def T(d: dict, lang: str):
    """Sélectionne le jeu de libellés de la langue demandée."""
    return d[lang]'''

SPEC = [
 ("agregats_01", "agregats", "fig01-saut-m1", "Le mois où M1 a triplé par simple reclassement",
  "The month M1 tripled by mere reclassification", True),
 ("agregats_02", "agregats", "fig02-poupees-russes", "Les poupées russes de la monnaie",
  "The nesting dolls of money", False),
 ("agregats_03", "agregats", "fig03-anatomie-m2", "L'anatomie de M2",
  "The anatomy of M2", True),
 ("agregats_04", "agregats", "fig04-deux-continents", "Mêmes lettres, contenus différents",
  "Same letters, different contents", False),
 ("agregats_05", "agregats", "fig05-frontieres-mouvantes", "Les frontières bougent",
  "The borders move", False),
 ("agregats_06", "agregats", "fig06-dedans-dehors", "Où s'arrête la monnaie",
  "Where money stops", False),
 ("agregats_07", "agregats", "fig07-croissance-agregats", "La croissance des agrégats varie fortement",
  "The growth of the aggregates varies widely", True),
 ("quantitative_01", "quantitative", "fig01-equation-mvpq", "L'équation des échanges, décomposée",
  "The equation of exchange, unpacked", False),
 ("quantitative_02", "quantitative", "fig02-identite", "L'identité qui ne peut pas être fausse",
  "The identity that cannot be false", False),
 ("quantitative_03", "quantitative", "fig03-trois-hypotheses", "Trois hypothèses font la théorie",
  "Three assumptions make the theory", False),
 ("quantitative_04", "quantitative", "fig04-monnaie-prix-long-terme", "Monnaie et prix sur le long terme",
  "Money and prices over the long run", True),
 ("quantitative_05", "quantitative", "fig05-vitesse-m2", "La vitesse n\'est pas stable",
  "Velocity is not stable", True),
 ("quantitative_06", "quantitative", "fig06-monetarisme", "Le monétarisme : inflation vaincue, outil abandonné",
  "Monetarism: inflation beaten, tool abandoned", False),
 ("quantitative_07", "quantitative", "fig07-money-inflation-2020", "Quand la monnaie passe dans les prix",
  "When money passes into prices", True),
]


def cell_for(name):
    """Transpose une fonction figXX(lang) en cellule autonome build_figure(lang)."""
    src = inspect.getsource(getattr(F, name))
    body = src.split("\n", 1)[1]
    body = re.sub(r"^\s*#[^\n]*\n", "", body, count=0)
    body = re.sub(r"\s*save\(fig,[^)]*\)\s*", "\n    return fig\n", body)
    if "return fig" not in body:
        body += "\n    return fig\n"
    return f'''{PRELUDE}


def build_figure(lang: str = "fr") -> Figure:
    """Construit la figure NMLab du chapitre (libellés selon ``lang``)."""
{body.rstrip()}


build_figure(LANG)'''


by_ch = {}
for fn, ch, nb_name, fr, en, live in SPEC:
    by_ch.setdefault(ch, []).append(dict(
        name=nb_name, fig_fr=fr, fig_en=en, live=live,
        data="# (les séries sont chargées dans build_figure)" if live
             else "# (schéma : aucune donnée externe)",
        fig=cell_for(fn)))

for ch, figs in by_ch.items():
    nb_kit.build_all(META[ch], META[ch]["dir"], figs)
print("\ntotal :", sum(len(v) for v in by_ch.values()))
