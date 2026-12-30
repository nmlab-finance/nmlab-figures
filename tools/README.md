# Outils des notebooks

**Les notebooks sont la source du code.** On modifie la cellule de code du `.ipynb`, on le contrôle,
on l'envoie. Les anciens scripts qui fabriquaient les notebooks (`build_*.py`, `gen_*.py`, `nb_kit.py`)
sont retirés depuis le 30 décembre 2026 : les relancer remettrait l'ancien code.

## Commandes

Depuis la racine du dépôt, avec un Python 3.12 ou plus et `pip install -r tools/requirements.txt` :

| Pour | Commande |
|---|---|
| Créer une figure | `python -m tools.notebooks new macro/08-comprendre-pib/fig09-nom.ipynb` |
| Mettre en forme | `python -m tools.notebooks fix <chemins…>` |
| Contrôler | `python -m tools.notebooks check <chemins…>` (sans chemin : tout le dépôt) |
| Dessiner, fr et en | `python -m tools.notebooks render <chemins…> --out images` |
| Envoyer | `python -m tools.push_to_forge "<message>" <chemins…>` |
| Supprimer | `python -m tools.push_to_forge "<message>" --delete <chemins…>` |

Sur le serveur NMLab, `~/cms-workspace/notebooks` lance ces commandes avec le bon Python :
`~/cms-workspace/notebooks check`, `~/cms-workspace/notebooks push "<message>" <chemins…>`.

## Ce qui est contrôlé

1. **Structure** : une cellule de texte puis une seule cellule de code, aucun résultat enregistré, une
   ligne `LANG = "fr"`, la licence GNU GPL v3 dans l'introduction et en tête du code, un nom de la forme
   `figNN-nom.ipynb`.
2. **ruff** : toutes les règles (`select = ["ALL"]`), convention de documentation de Google, 80 colonnes,
   et la mise en forme.
3. **pylint** : 10/10 avec le `pylintrc` publié par Google, plus le greffon qui vérifie que chaque
   argument, valeur rendue et exception est décrit.
4. **mypy** : mode `strict`, deux fois. La seconde passe importe le style de façon classique, pour que
   mypy voie ses vrais types au lieu de `Any`.

L'envoi relance ces contrôles et s'arrête au premier écart. Si `nmlab_style.py`, `pyproject.toml` ou
`pylintrc` change, tout le dépôt est contrôlé.

Trois règles de ruff sont coupées parce qu'elles en contredisent d'autres : `D203` et `D213` (contraires
à la convention de Google), `COM812` (contraire au formateur). Une seule exception vit dans le code :
`nm.card` garde ses nombreux arguments, que des copies faites par des lecteurs emploient.

## Écrire une figure

- `load_…()` charge ou contient les données, `build_figure()` dessine et rend la figure, `main()` relie
  les deux. Ne jamais finir la cellule par une expression : Colab afficherait l'image deux fois.
- Une date placée à la main sur un axe s'écrit `nm.day("2024-09-18")`.
- Un texte à replier dans une carte s'écrit avec `nm.wrap_text()`, un axe en années avec `nm.year_axis()`.
- Renommer un notebook oblige à changer le bouton de son article en même temps.

## Boutons Colab

`gen-inline.js` et `colab-badge-official.svg` fabriquent les boutons « Générer/Modifier l'image dans
Google Colab ».

## Jeton

`push_to_forge.py` lit `~/cms-workspace/.forge-token` (compte `nmlab-notebooks`, limité à ce dépôt).
Ce fichier est secret et ne va jamais dans le dépôt.
