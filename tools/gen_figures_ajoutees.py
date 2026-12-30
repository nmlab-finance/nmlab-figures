#!/usr/bin/env python3
"""Assemble les 15 notebooks à partir du code de production des figures.

Le code des figures vit dans newfigs/figs_{a,b,c}.py ; on le transpose ici en
cellules autonomes (SETUP + data + fig) conformes à la convention du dépôt.
"""
import sys, os, re, inspect
sys.path.insert(0, "/home/claudeagent/cms-workspace/nmlab-figures-tools")
sys.path.insert(0, "/home/claudeagent/cms-workspace/newfigs")
os.chdir("/home/claudeagent/cms-workspace/newfigs")
import nb_kit
from meta_figures_ajoutees import CH, HELPERS

import figs_a, figs_b, figs_c
MODS = {}
for m in (figs_a, figs_b, figs_c):
    MODS.update({k: (m, v) for k, v in m.FIGS.items()})

# (clé, sujet, nom notebook, titre fr, titre en, live)
SPEC = [
 ("deux-moteurs", "productivite", "fig02-deux-moteurs", "Les deux sources de la productivité", "The two sources of productivity", False),
 ("ptf", "ia", "fig02-ptf", "Un second indicateur : la productivité globale des facteurs",
  "A second indicator: total factor productivity", True),
 ("equation-croissance", "demographie", "fig02-equation-croissance", "L'équation la plus simple de la macroéconomie",
  "The simplest equation in macroeconomics", False),
 ("dependance-japon", "demographie", "fig05-dependance-japon", "Le Japon vieillit : un peu plus d'un adulte par senior en 2050",
  "Japan is aging: a little more than one adult per senior by 2050", False),
 ("gap-inflation", "potentielle", "fig04-gap-inflation", "Le lien entre l'activité et les prix s'est affaibli",
  "The link between activity and prices has weakened", True),
 ("signe-du-gap", "potentielle", "fig07-signe-du-gap", "Ce que dit le signe de l'écart",
  "What the sign of the gap says", False),
 ("epargne-investissement", "epargne", "fig01-epargne-investissement", "Épargne et investissement : même cycle, écart variable",
  "Saving and investment: same cycle, shifting gap", True),
 ("epargne-ue-us", "epargne", "fig07-epargne-ue-us", "L'Europe ne manque pas d'épargne",
  "Europe does not lack savings", False),
 ("taux-actualisation", "climat", "fig04-taux-actualisation", "Le taux d'actualisation décide de tout",
  "The discount rate decides everything", False),
 ("anatomie-page-fred", "fred", "fig02-anatomie-page-fred", "Anatomie d'une page de série FRED",
  "Anatomy of a FRED series page", False),
 ("sa-contre-nsa", "fred", "fig06-sa-contre-nsa", "Deux lettres qui changent la lecture : CPIAUCSL ou CPIAUCNS",
  "Two letters that change the reading: CPIAUCSL or CPIAUCNS", True),
 ("script-quatre-gestes", "python", "fig03-script-quatre-gestes", "Le script en quatre gestes",
  "The script in four moves", False),
 ("trois-erreurs", "python", "fig06-trois-erreurs", "Trois erreurs classiques, trois remèdes d'une ligne",
  "Three classic errors, three one-line fixes", False),
 ("surprise-pas-niveau", "anticipee", "fig02-surprise-pas-niveau", "Le marché paie la surprise, jamais le niveau",
  "Markets pay for the surprise, never the level", False),
 ("trois-formes-efficience", "anticipee", "fig01-trois-formes-efficience", "Les trois formes d'efficience de Fama",
  "Fama's three forms of efficiency", False),
]


def cell_for(key):
    """Reconstruit le code autonome d'une figure : dict LABELS + corps de fonction."""
    mod, func = MODS[key]
    tkey = key.replace("-", "_")
    labels = mod.T[tkey]
    src = inspect.getsource(func)
    body = src.split("\n", 1)[1]
    body = re.sub(r'^\s*"""[\s\S]*?"""\n', "", body)          # docstring éventuelle
    body = body.replace('t = T["%s"][lang]' % tkey, "t = LABELS[lang]")
    body = re.sub(r"return save\(fig, f?\"[^\"]*\"\)", "return fig", body)
    body = "\n".join(l[4:] if l.startswith("    ") else l for l in body.split("\n"))
    lab = "LABELS = {\n"
    for lg in ("fr", "en"):
        lab += f'    "{lg}": dict(\n'
        for k, v in labels[lg].items():
            lab += f"        {k}={v!r},\n"
        lab += "    ),\n"
    lab += "}"
    return f'''{HELPERS}


{lab}


def build_figure(lang: str = "fr") -> Figure:
    """Construit la figure NMLab (libellés selon ``lang``)."""
{chr(10).join("    " + l if l.strip() else l for l in body.strip().split(chr(10)))}


build_figure(LANG)'''


by_ch = {}
for key, ch, name, fr, en, live in SPEC:
    by_ch.setdefault(ch, []).append(
        dict(name=name, fig_fr=fr, fig_en=en, live=live, data="", fig=cell_for(key)))

for ch, figs in by_ch.items():
    meta = CH[ch]
    for f in figs:
        f["data"] = "# (aucune donnée externe à charger)" if not f["live"] else "# données FRED chargées dans build_figure"
    nb_kit.build_all(meta, meta["dir"], figs)
print("\nnotebooks écrits :", sum(len(v) for v in by_ch.values()))
