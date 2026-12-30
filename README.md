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

Dans Colab : **Exécution ▸ Tout exécuter** (*Runtime ▸ Run all*). Passez `LANG = "en"` dans la
première cellule pour les libellés anglais. *Set `LANG = "en"` in the first cell for English labels.*

## Structure

- `nmlab_style.py` : thème matplotlib NMLab (fond sombre, Inter, en-tête/pied de figure)
- `templates/template-figure.ipynb` : gabarit pour créer une nouvelle figure
- `macro/NN-<chapitre>/figNN-<nom>.ipynb` : le parcours « Macroéconomie financière ». Un dossier par
  chapitre, avec son numéro sur le site ; les figures suivent l'ordre de l'article
- `ateliers/` et `marches/` : les articles indépendants du parcours

⚠️ Les boutons des articles pointent sur ces chemins : renommer un notebook oblige à mettre à jour
l'article en même temps. *The site's articles link to these paths: renaming a notebook means updating
its article at the same time.*

## Licence · License

Code sous licence [MIT](LICENSE) ; design des figures © NMLab ; les données restent la propriété
de leurs sources (Federal Reserve Bank of St. Louis / FRED, BLS, NBER…).
*Code is MIT-licensed; figure design © NMLab; the data belongs to its sources.*
