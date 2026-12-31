# ourlet · analyse des retours clients

Application Streamlit qui analyse les retours d'une boutique de mode à partir de trois types de données : un tableau CSV, les avis écrits par les clients et leurs photos.

Projet de groupe « Analyse multimodale avec Streamlit », cours de Marius Kwemou.

![Page d'accueil](docs/accueil.png)

## Lancer l'application

Il faut [Python 3.11 ou plus récent](https://www.python.org/downloads/). Sous Windows, coche « Add python.exe to PATH » pendant l'installation.

**1. Récupère le projet** : bouton vert **Code → Download ZIP** puis dézippe, ou :

```bash
git clone https://github.com/matiornn/retours-mode.git
```

**2. Ouvre un terminal dans le dossier du projet et copie ces lignes.**

Mac ou Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Windows (PowerShell ou invite de commandes) :

```bat
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

L'application s'ouvre dans le navigateur, à l'adresse http://localhost:8501. Pour l'arrêter : `Ctrl+C`.

**Sans terminal** : double-clique sur `lancer.command` (Mac) ou `lancer.bat` (Windows). Le premier lancement installe tout et prend quelques minutes. Si Mac bloque le fichier, va dans Réglages Système → Confidentialité et sécurité → « Ouvrir quand même ».

**Les fois suivantes**, une seule ligne suffit :

| Mac ou Linux | Windows |
|---|---|
| `.venv/bin/python -m streamlit run app.py` | `.venv\Scripts\python -m streamlit run app.py` |

## Les fichiers de données

Tout est dans le dépôt, rien à télécharger en plus :

- [`donnees/retours.csv`](donnees/retours.csv) : les retours clients ;
- [`donnees/photos/`](donnees/photos) : les 36 photos jointes aux retours ;
- [`donnees/exemple_avis.txt`](donnees/exemple_avis.txt) : un texte pour essayer l'import de la page Texte.

Le détail des colonnes et un aperçu des photos sont dans [`donnees/README.md`](donnees/README.md).

## Les pages

| Données | Texte |
|---|---|
| ![Page Données](docs/donnees.png) | ![Page Texte](docs/texte.png) |
| **Images** | **Dossiers** |
| ![Page Images](docs/images.png) | ![Page Dossiers](docs/dossiers.png) |

## Où trouver chaque demande du sujet

| Demande | Page | Code |
|---|---|---|
| Import CSV, valeurs manquantes, doublons, types | Données | `coeur/donnees.py` |
| Statistiques, histogramme, boîtes, corrélations | Données | `coeur/donnees.py`, `interface/graphiques.py` |
| Filtres numériques, catégories et dates | Données | `vues/donnees.py` |
| Texte brut ou `.txt`, nettoyage, statistiques, sentiment | Texte | `coeur/texte.py` |
| Images JPG et PNG, métadonnées, transformations | Images | `coeur/images.py` |

Deux pages s'ajoutent au sujet :

- **Accueil** : les chiffres clés d'une période, comparés à une autre.
- **Dossiers** : le cas concret. Une personne du service client ouvre un retour, lit l'avis, regarde la photo et décide de rembourser. La page réunit les trois types de données et montre la programmation objet du cours avec la classe `Retour`.

## Organisation

```
app.py            point d'entrée et menu
vues/             une page par fichier
coeur/            la logique, sans Streamlit : on peut la tester seule
interface/        style CSS, cartes et graphiques
donnees/          retours.csv, photos et texte d'exemple
scripts/          création de la base et des photos
tests/            tests de la logique et de chaque page
```

## Comment les données ont été créées

Tout est fictif. `scripts/generer_donnees.py` crée 1 200 retours et `scripts/generer_photos.py` dessine 36 photos. La graine du hasard est fixe : relancer les scripts redonne les mêmes fichiers.

```bash
python scripts/generer_photos.py
python scripts/generer_donnees.py
```

Le CSV contient des défauts volontaires, que la page Données détecte et corrige : 24 lignes en double, des valeurs manquantes, des prix écrits « 49,90 € » et des dates dans deux formats.

## Notions du cours utilisées

**Classes.** `Retour` suit l'exercice `Robot` :

| `Robot` | `Retour` | Type |
|---|---|---|
| `nombre_robots` | `nombre_retours` | attribut de classe |
| `version_firmware` | `delai_max` | attribut de classe |
| `energie`, jamais négative | `reste_a_rembourser`, jamais négatif | attribut d'instance |
| `travailler()` | `rembourser()` | méthode |
| `recharger()` | `rouvrir()` | méthode |
| `mettre_a_jour_firmware()` | `changer_delai()` | méthode de classe |

Les dossiers sont créés une fois pour toute l'application. Le délai et les remboursements sont donc partagés entre les visiteurs, et reviennent à zéro au redémarrage.

**Nettoyage de texte.** Les fonctions du cours sont reprises avec trois changements :

- le point de `www.` est échappé dans l'expression régulière ;
- l'apostrophe devient une espace, sinon « l'article » donne « larticle » ;
- la liste de mots vides est plus longue.

**Décorateur.** Dans `coeur/images.py`, `@transformation("Nom")` ajoute une fonction à la liste de la page Images.

## Analyse de sentiment

Chaque mot connu a un poids positif ou négatif. Le score tient compte de la négation (« je ne recommande pas ») et des mots comme « très » ou « trop ». Les mots vides sont gardés pour ce calcul, car « pas » en fait partie.

Limites :

- un mot absent du lexique ne compte pas, et l'ironie n'est pas comprise ;
- les avis et le lexique ont été écrits pour ce projet, donc les résultats seraient moins bons sur de vrais avis ;
- le sentiment ne donne la même réponse que la note que dans 61 % des cas, surtout parce que beaucoup d'avis à 3 étoiles sont écrits de façon négative.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Crédits

Police [Geist](https://github.com/vercel/geist-font), licence OFL (`static/GEIST-LICENSE.txt`).
