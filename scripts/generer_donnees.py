"""Crée la base fictive de retours clients (donnees/retours.csv).

La base est inventée, mais reproductible : la graine du hasard est fixée, donc
relancer le script redonne exactement le même fichier. Des défauts sont ajoutés
exprès (doublons, valeurs manquantes, prix en texte, dates dans deux formats)
pour que la page « Données » ait quelque chose à détecter.

Usage : python scripts/generer_donnees.py
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent / "donnees"
NB_RETOURS = 1200
NB_CLIENTS = 760
DEBUT, FIN = date(2026, 1, 1), date(2026, 12, 30)

# article -> (catégorie, prix moyen)
ARTICLES = {
    "T-shirt col rond": ("T-shirt", 24.9),
    "T-shirt oversize": ("T-shirt", 29.9),
    "Pull en laine": ("Pull", 69.9),
    "Pull col montant": ("Pull", 59.9),
    "Robe fluide": ("Robe", 64.9),
    "Robe de soirée": ("Robe", 119.0),
    "Jean droit": ("Pantalon", 74.9),
    "Pantalon à pinces": ("Pantalon", 69.0),
    "Jupe plissée": ("Jupe", 49.9),
    "Veste en jean": ("Veste", 99.0),
}
COULEURS = ["bleu", "écru", "noir", "vert", "rose", "terracotta"]
TAILLES = ["XS", "S", "M", "L", "XL"]
CANAUX = {"En ligne": 0.58, "Boutique": 0.24, "Marketplace": 0.18}
STATUTS = ["Demandé", "Reçu", "Contrôlé", "Accepté", "Remboursé"]

# motif -> (poids, note moyenne, phrases)
MOTIFS = {
    "Trop petit": (0.27, 2.7, [
        "la taille est beaucoup trop petite, impossible de le fermer",
        "ça taille petit, je suis déçue car la coupe est jolie",
        "trop serré aux épaules alors que je prends toujours cette taille",
        "le guide des tailles n'est pas fiable, c'est trop serré partout",
    ]),
    "Trop grand": (0.15, 3.1, [
        "beaucoup trop large pour moi, dommage car la matière est agréable",
        "ça taille grand, prenez une taille en dessous",
        "la coupe n'est pas terrible, trop ample à la taille",
    ]),
    "Défaut qualité": (0.20, 1.6, [
        "une couture a lâché au premier essayage, qualité horrible",
        "article reçu avec une tache, c'est inacceptable",
        "il y avait un trou dans le tissu, vraiment nul",
        "le tissu est fragile et rêche, très mauvaise qualité",
        "déjà abîmé après un seul lavage, je suis furieux",
    ]),
    "Couleur différente": (0.13, 2.5, [
        "la couleur est terne, rien à voir avec la photo du site",
        "sur la photo la couleur est magnifique, en vrai elle est moche",
        "la teinte ne correspond pas, je suis déçu",
    ]),
    "Livraison tardive": (0.09, 2.0, [
        "colis arrivé en retard, trop tard pour mon événement",
        "livraison très lente et aucune nouvelle du transporteur",
        "dix jours de retard, le service client n'est pas efficace",
    ]),
    "Changement d'avis": (0.16, 4.1, [
        "le produit est superbe mais finalement je ne le porterai pas",
        "très belle qualité, je le rends juste parce que j'ai changé d'avis",
        "rien à redire, article conforme et confortable, c'était un cadeau en double",
        "j'adore la matière mais je n'en ai pas besoin",
    ]),
}
FINS_POSITIVES = [
    "Retour facile et remboursement rapide, merci !",
    "Service client parfait.",
    "Je recommande la boutique malgré tout.",
    "Je recommanderai avec plaisir.",
]
FINS_NEGATIVES = [
    "Je ne recommande pas.",
    "Expérience décevante.",
    "Plus jamais.",
    "J'attends toujours mon remboursement, c'est pénible.",
]
FINS_NEUTRES = ["Je renvoie le colis demain.", "Retour déposé en point relais.", "À voir pour un échange.", ""]
# Bruit de réseaux sociaux : sert à montrer les fonctions de nettoyage du cours.
BRUITS = [
    "@ourlet_mode {t}",
    "RT @ourlet_mode : {t}",
    "{t} #retour #mode",
    "{t} photo ici https://exemple.fr/p/{n}",
    "{t} www.exemple.fr/avis/{n}",
]


def choisir(poids: dict[str, float], alea: random.Random) -> str:
    """Tire une clé au hasard selon son poids."""
    return alea.choices(list(poids), weights=list(poids.values()))[0]


def ecrire_avis(motif: str, note: int, alea: random.Random) -> str:
    """Assemble un avis cohérent avec le motif et la note."""
    phrase = alea.choice(MOTIFS[motif][2])
    texte = phrase[0].upper() + phrase[1:] + "."
    fins = FINS_POSITIVES if note >= 4 else FINS_NEGATIVES if note <= 2 else FINS_NEUTRES
    if alea.random() < 0.7:
        texte = f"{texte} {alea.choice(fins)}".strip()
    if alea.random() < 0.16:
        texte = alea.choice(BRUITS).format(t=texte, n=alea.randint(100, 999))
    return texte


def tirer_statut(date_retour: date, alea: random.Random) -> str:
    """Plus le retour est ancien, plus il a de chances d'être terminé."""
    anciennete = (FIN - date_retour).days
    if anciennete < 8:
        poids = [40, 35, 18, 5, 2]
    elif anciennete < 25:
        poids = [10, 18, 25, 25, 22]
    else:
        poids = [3, 4, 5, 9, 79]
    statut = alea.choices(STATUTS, weights=poids)[0]
    if statut in ("Accepté", "Remboursé") and alea.random() < 0.12:
        return "Refusé"
    return statut


def creer_retour(numero: int, alea: random.Random) -> dict[str, object]:
    """Crée une ligne propre, sans défaut."""
    article = alea.choice(list(ARTICLES))
    categorie, prix_moyen = ARTICLES[article]
    motif = choisir({m: v[0] for m, v in MOTIFS.items()}, alea)

    # Les retours sont plus nombreux après les soldes (janvier, juillet) et Noël.
    while True:
        jour = DEBUT + timedelta(days=alea.randint(0, (FIN - DEBUT).days))
        force = {1: 1.0, 2: 0.7, 7: 0.95, 8: 0.75, 11: 0.8, 12: 1.0}.get(jour.month, 0.55)
        force *= {0: 1.0, 5: 0.7, 6: 0.35}.get(jour.weekday(), 0.8)
        if alea.random() < force:
            break
    delai = min(75, max(2, round(alea.lognormvariate(2.6, 0.55))))
    note = min(5, max(1, round(alea.gauss(MOTIFS[motif][1], 0.8) - max(0, delai - 30) * 0.02)))
    quantite = alea.choices([1, 2, 3], weights=[84, 12, 4])[0]
    prix = round(prix_moyen * alea.choice([1, 1, 1, 0.8, 0.7]), 2)
    return {
        "id_retour": f"R{numero:05d}",
        "id_client": f"C{alea.randint(1, NB_CLIENTS):04d}",
        "date_achat": (jour - timedelta(days=delai)).isoformat(),
        "date_retour": jour.isoformat(),
        "article": article,
        "categorie": categorie,
        "taille": alea.choices(TAILLES, weights=[10, 25, 32, 22, 11])[0],
        "couleur": alea.choice(COULEURS),
        "prix": prix,
        "quantite": quantite,
        "montant": round(prix * quantite, 2),
        "canal": choisir(CANAUX, alea),
        "motif": motif,
        "note": note,
        "avis": ecrire_avis(motif, note, alea),
        "statut": tirer_statut(jour, alea),
        "photo": "",
    }


def attribuer_photos(lignes: list[dict]) -> None:
    """Associe chaque photo du dossier à un retour du même type (voir generer_photos.py)."""
    from generer_photos import liste_photos

    libres = list(lignes)
    for photo in liste_photos():
        for ligne in libres:
            meme_defaut = (ligne["motif"] == "Défaut qualité") == (photo.defaut != "aucun")
            if meme_defaut and ligne["categorie"] == photo.categorie and ligne["couleur"] == photo.couleur:
                ligne["photo"] = photo.fichier
                if photo.defaut != "aucun":
                    ligne["avis"] = {
                        "tache": "Article reçu avec une tache, c'est inacceptable. Photo jointe.",
                        "trou": "Il y avait un trou dans le tissu, vraiment nul. Photo jointe.",
                        "accroc": "Le tissu est déchiré à l'ouverture du colis, qualité horrible. Photo jointe.",
                    }[photo.defaut]
                libres.remove(ligne)
                break
        else:
            raise ValueError(f"Aucun retour ne correspond à {photo.fichier}")


def abimer(lignes: list[dict], alea: random.Random) -> list[dict]:
    """Ajoute les défauts volontaires, puis des doublons."""
    for ligne in lignes:
        if ligne["photo"]:
            continue
        if alea.random() < 0.05:
            ligne["avis"] = ""
        if alea.random() < 0.02:
            ligne["taille"] = ""
        if alea.random() < 0.015:
            ligne["note"] = ""
        if alea.random() < 0.02:
            ligne["prix"] = f"{ligne['prix']:.2f} €".replace(".", ",")
        if alea.random() < 0.03:
            ligne["date_achat"] = date.fromisoformat(ligne["date_achat"]).strftime("%d/%m/%Y")
    return lignes + [dict(ligne) for ligne in alea.sample(lignes, 24)]


def main() -> None:
    alea = random.Random(2026)
    lignes = [creer_retour(i, alea) for i in range(1, NB_RETOURS + 1)]
    attribuer_photos(lignes)
    lignes = abimer(lignes, alea)
    lignes.sort(key=lambda ligne: (ligne["date_retour"], ligne["id_retour"]))
    chemin = DOSSIER / "retours.csv"
    with chemin.open("w", newline="", encoding="utf-8") as fichier:
        redacteur = csv.DictWriter(fichier, fieldnames=list(lignes[0]))
        redacteur.writeheader()
        redacteur.writerows(lignes)
    print(f"{len(lignes)} lignes écrites dans {chemin}")


if __name__ == "__main__":
    main()
