from datetime import date

import pandas as pd
import pytest
from PIL import Image

from coeur import donnees, images, indicateurs, texte
from coeur.retour import Retour

# --- CSV ---

def test_base_nettoyee():
    df = donnees.charger_base()
    assert len(df) == 1200
    assert df["id_retour"].is_unique
    assert donnees.nom_type(df["prix"]) == "nombre"
    assert df[["date_achat", "date_retour", "prix", "montant"]].notna().all().all()
    assert (df["delai_jours"] > 0).all()


def test_base_brute_a_des_defauts():
    bilan = donnees.valider(donnees.lire_csv(donnees.CHEMIN_BASE.read_bytes()))
    assert bilan.doublons == 24
    assert bilan.manquantes > 0
    assert bilan.types_a_corriger == {"date_achat": "date", "date_retour": "date", "prix": "nombre"}


@pytest.mark.parametrize("contenu", ["ville;prix\nNiort;1,5\nPau;2", "ville,prix\nNiort,1.5\nPau,2"])
def test_separateur_detecte(contenu):
    df = donnees.nettoyer(donnees.lire_csv(contenu.encode()))
    assert df["prix"].tolist() == [1.5, 2]


def test_encodage_windows():
    assert donnees.lire_csv("nom;n\nété;1".encode("cp1252"))["nom"][0] == "été"


@pytest.mark.parametrize("contenu", [b"", b"   ", b"a,b\n"])
def test_csv_vide_refuse(contenu):
    with pytest.raises(donnees.FichierInvalide):
        donnees.lire_csv(contenu)


def test_conversions():
    assert donnees.vers_nombre(pd.Series(["1 249,90 €", "x"])).tolist()[0] == 1249.9
    dates = donnees.vers_date(pd.Series(["2026-02-03", "03/02/2026"]))
    assert dates.nunique() == 1


def test_filtres():
    df = pd.DataFrame({"n": [1, 5, 9], "c": ["a", "b", "a"]})
    assert donnees.filtrer_intervalle(df, "n", 1, 5)["n"].tolist() == [1, 5]
    assert donnees.filtrer_categories(df, "c", ["a"])["n"].tolist() == [1, 9]
    assert len(donnees.filtrer_categories(df, "c", [])) == 3


# --- Texte ---

def test_nettoyage():
    brut = "RT @ourlet : L'article est TOP ! #mode https://exemple.fr/1 www.exemple.fr"
    assert texte.nettoyer_texte(brut) == "l article est top mode"
    assert texte.extraire_mots(brut) == ["article", "top", "mode"]


@pytest.mark.parametrize(
    ("phrase", "attendu"),
    [
        ("Superbe robe, merci !", "Positif"),
        ("Je ne recommande pas.", "Négatif"),
        ("Qualité horrible, je suis déçu.", "Négatif"),
        ("Ce n'est pas terrible.", "Négatif"),
        ("Je dépose le colis demain.", "Neutre"),
        ("Pas de problème, article superbe", "Positif"),
        ("", "Neutre"),
    ],
)
def test_sentiment(phrase, attendu):
    assert texte.analyser_sentiment(phrase).etiquette == attendu


def test_stats_texte():
    stats = texte.calculer_stats("Belle robe. Belle couleur !")
    assert (stats.mots, stats.mots_uniques, stats.phrases) == (4, 3, 2)
    assert texte.calculer_stats("").mots == 0


# --- Images ---

@pytest.mark.parametrize("nom", list(images.TRANSFORMATIONS))
@pytest.mark.parametrize("taille", [(120, 80), (1, 1)])
def test_transformations(nom, taille):
    image = Image.new("RGB", taille, (200, 30, 30))
    assert images.TRANSFORMATIONS[nom].appliquer(image).mode == "RGB"


def test_chaine_et_dimensions():
    image = Image.new("RGB", (120, 80))
    assert images.appliquer_chaine(image, [("Pivoter", 90), ("Redimensionner", 50)]).size == (40, 60)


def test_metadonnees_et_transparence():
    contenu = images.exporter(Image.new("RGBA", (10, 20), (0, 0, 0, 0)))
    image = images.ouvrir_image(contenu)
    assert images.lire_metadonnees(image, contenu, "a.png")["Dimensions"] == "10 × 20 px"
    assert images.preparer(image).getpixel((0, 0)) == (255, 255, 255)


def test_image_invalide():
    with pytest.raises(images.ImageInvalide):
        images.ouvrir_image(b"pas une image")


def test_photos_de_la_base_existent():
    photos = donnees.charger_base()["photo"].dropna()
    assert len(photos) == 36
    assert all((images.DOSSIER_PHOTOS / p).exists() for p in photos)


# --- Classe Retour ---

@pytest.fixture
def retour(monkeypatch):
    monkeypatch.setattr(Retour, "nombre_retours", 0)
    monkeypatch.setattr(Retour, "delai_max", 30)
    return Retour("R1", "Robe", 50.0, date(2026, 1, 1), date(2026, 1, 21))


def test_compteur(retour):
    Retour("R2", "Jupe", 10, date(2026, 1, 1), date(2026, 1, 2))
    assert Retour.nombre_retours == 2


def test_reste_jamais_negatif(retour):
    assert retour.rembourser(30) == 30
    assert retour.rembourser(100) == 20
    assert (retour.reste_a_rembourser, retour.etat) == (0, "clôturé")
    retour.rouvrir()
    assert (retour.reste_a_rembourser, retour.etat) == (50, "ouvert")


def test_delai_partage(retour):
    Retour.changer_delai(14)
    nouveau = Retour("R2", "Jupe", 10, date(2026, 1, 1), date(2026, 1, 2))
    assert retour.delai_max == nouveau.delai_max == 14
    with pytest.raises(ValueError):
        retour.rembourser(10)


# --- Accueil ---

def test_parcours_decroissant():
    df = donnees.charger_base()
    valeurs = [n for _, n in indicateurs.parcours(df)]
    assert valeurs[0] == len(df)
    assert valeurs == sorted(valeurs, reverse=True)
    assert sum(indicateurs.par_jour_semaine(df)) == len(df)
    assert indicateurs.evolution(1, 0) is None
