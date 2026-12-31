# Données du projet

Ces données sont fictives. Elles ont été créées par les scripts du dossier [`scripts/`](../scripts).

| Fichier | Contenu |
|---|---|
| [`retours.csv`](retours.csv) | 1 224 lignes : 1 200 retours et 24 doublons volontaires |
| [`photos/`](photos) | 36 photos JPG de 900 × 1100 px |
| [`exemple_avis.txt`](exemple_avis.txt) | un avis pour essayer l'import de la page Texte |

## Colonnes de `retours.csv`

Le séparateur est la virgule et l'encodage est UTF-8.

| Colonne | Signification |
|---|---|
| `id_retour`, `id_client` | numéros du retour et du client |
| `date_achat`, `date_retour` | dates, parfois écrites JJ/MM/AAAA exprès pour `date_achat` |
| `article`, `categorie`, `taille`, `couleur` | description du vêtement |
| `prix`, `quantite`, `montant` | prix unitaire en euros, quantité, total |
| `canal` | En ligne, Boutique ou Marketplace |
| `motif` | raison du retour |
| `note` | note du client, de 1 à 5 |
| `avis` | texte écrit par le client |
| `statut` | Demandé, Reçu, Contrôlé, Accepté, Refusé ou Remboursé |
| `photo` | nom du fichier dans `photos/`, vide s'il n'y en a pas |

## Aperçu des photos

Le nom du fichier donne le vêtement et le défaut : `tache`, `trou`, `accroc` ou `aucun`.

<p>
<img src="photos/photo_01_t-shirt_tache.jpg" width="130" alt="photo_01_t-shirt_tache.jpg">
<img src="photos/photo_08_pull_trou.jpg" width="130" alt="photo_08_pull_trou.jpg">
<img src="photos/photo_15_robe_accroc.jpg" width="130" alt="photo_15_robe_accroc.jpg">
<img src="photos/photo_23_pantalon_aucun.jpg" width="130" alt="photo_23_pantalon_aucun.jpg">
<img src="photos/photo_26_jupe_tache.jpg" width="130" alt="photo_26_jupe_tache.jpg">
<img src="photos/photo_36_veste_accroc.jpg" width="130" alt="photo_36_veste_accroc.jpg">
</p>
