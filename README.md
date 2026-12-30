# nmlab-figures

Notebooks [Google Colab](https://colab.research.google.com) compagnons des figures « data » des
articles [NMLab](https://nmlab.io) : chaque notebook reproduit une figure du site avec les
**données du jour** (FRED…) et le style NMLab (thème sombre, police Inter).

*Companion Colab notebooks for the data figures of [NMLab](https://nmlab.io) articles: each
notebook rebuilds a figure of the site with **today's data** and the NMLab visual style.*

## Où vit ce dépôt · Where this repository lives

Le dépôt principal est sur la forge de NMLab :
[source.nmlab.io/nicolas/nmlab-figures](https://source.nmlab.io/nicolas/nmlab-figures).
GitHub en garde une copie automatique, parce que Google Colab ne sait pas ouvrir une autre forge.
*The main repository lives on NMLab's own forge. GitHub holds an automatic copy, because Google
Colab cannot open notebooks from another forge.*

## Ouvrir un notebook · Open a notebook

Cliquez le badge « Ouvrir dans Colab » sous une figure d'un article, ou ouvrez directement :
*Click the badge under a figure in an article, or open directly:*

```
https://colab.research.google.com/github/nmlab-finance/nmlab-figures/blob/main/<chemin>.ipynb
```

Dans Colab : **Exécution ▸ Tout exécuter** (*Runtime ▸ Run all*). Passez `LANG = "en"`, sous les
imports, pour les libellés anglais. *Set `LANG = "en"`, below the imports, for English labels.*

## Structure

- `nmlab_style.py` : thème matplotlib NMLab (fond sombre, Inter, en-tête/pied de figure)
- `templates/template-figure.ipynb` : gabarit pour créer une nouvelle figure
- `tools/` : contrôle, rendu et envoi des notebooks ([mode d'emploi](tools/README.md))
- `pyproject.toml`, `pylintrc` : réglages de ruff, mypy et pylint
- `macro/NN-<chapitre>/figNN-<nom>.ipynb` : le parcours « Macroéconomie financière ». Un dossier par
  chapitre, avec son numéro sur le site ; les figures suivent l'ordre de l'article
- `ateliers/` et `marches/` : les articles indépendants du parcours

⚠️ Les boutons des articles pointent sur ces chemins : renommer un notebook oblige à mettre à jour
l'article en même temps. *The site's articles link to these paths: renaming a notebook means updating
its article at the same time.*

## Règles de code · Code rules

Tout le code suit le [guide de style Python de Google](https://google.github.io/styleguide/pyguide.html)
et doit passer, sans aucun écart :

- **ruff** avec toutes ses règles, et sa mise en forme ;
- **pylint** à 10/10, avec la configuration publiée par Google ;
- **mypy** en mode `strict`.

`python -m tools.notebooks check` lance le tout ; `tools/push_to_forge.py` refuse d'envoyer un fichier
qui ne passe pas. *All code follows the Google Python Style Guide and must pass ruff (all rules), pylint
10/10 and mypy strict; the push tool refuses anything that does not.*

## Licence · License

Code sous licence [GNU GPL v3 ou ultérieure](LICENSE), © 2026 NMLab (Nicolas Michaux) : vous pouvez
l'utiliser, le modifier et le partager, à condition de garder la même licence. Le design des figures est
© NMLab ; les données restent la propriété de leurs sources (Federal Reserve Bank of St. Louis / FRED,
BLS, NBER…).
*Code is licensed under the GNU GPL, version 3 or later: you may use, change and share it, provided you
keep the same license. Figure design © NMLab; the data belongs to its sources.*
