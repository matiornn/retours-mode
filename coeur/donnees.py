"""Import, validation, nettoyage et filtrage de fichiers CSV."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from pandas.api import types as pdt

CHEMIN_BASE = Path(__file__).resolve().parent.parent / "donnees" / "retours.csv"
ENCODAGES = ("utf-8-sig", "cp1252")
SEUIL_TYPE = 0.9  # part de valeurs convertibles pour proposer un changement de type


class FichierInvalide(ValueError):
    """Le fichier importé ne peut pas être lu comme un CSV."""


@dataclass(frozen=True)
class Bilan:
    """Résumé de la qualité d'un tableau."""

    lignes: int
    colonnes: int
    manquantes: int
    doublons: int
    types_a_corriger: dict[str, str]

    @property
    def taux_complet(self) -> float:
        cellules = self.lignes * self.colonnes
        return 1 - self.manquantes / cellules if cellules else 0.0


def lire_csv(contenu: bytes) -> pd.DataFrame:
    """Lit un CSV en trouvant seul l'encodage et le séparateur."""
    if not contenu.strip():
        raise FichierInvalide("Le fichier est vide.")
    for encodage in ENCODAGES:
        try:
            texte = contenu.decode(encodage)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise FichierInvalide("L'encodage du fichier n'est pas reconnu (essaie UTF-8).")

    try:
        separateur = csv.Sniffer().sniff(texte.split("\n", 1)[0], delimiters=",;\t|").delimiter
    except csv.Error:
        separateur = ","
    try:
        df = pd.read_csv(io.StringIO(texte), sep=separateur)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as erreur:
        raise FichierInvalide(f"Le fichier n'est pas un CSV valide : {erreur}") from erreur
    if df.empty:
        raise FichierInvalide("Le fichier a un en-tête mais aucune ligne.")
    return df


# --- Types -----------------------------------------------------------------

def vers_nombre(serie: pd.Series) -> pd.Series:
    """Convertit « 1 249,90 € » en 1249.9. Ce qui n'est pas un nombre devient vide."""
    texte = serie.astype("string").str.replace("[\\s\u00a0\u202f€$%]", "", regex=True)
    return pd.to_numeric(texte.str.replace(",", ".", regex=False), errors="coerce").astype("float64")


def vers_date(serie: pd.Series) -> pd.Series:
    """Convertit les dates AAAA-MM-JJ et JJ/MM/AAAA, même mélangées."""
    texte = serie.astype("string").str.strip()
    iso = pd.to_datetime(texte.str.slice(0, 10), format="%Y-%m-%d", errors="coerce")
    return iso.fillna(pd.to_datetime(texte, format="%d/%m/%Y", errors="coerce"))


def est_texte(serie: pd.Series) -> bool:
    return pdt.is_string_dtype(serie) or pdt.is_object_dtype(serie)


def type_suggere(serie: pd.Series) -> str | None:
    """Renvoie « nombre » ou « date » si une colonne de texte cache un autre type."""
    valeurs = serie.dropna()
    if valeurs.empty or not est_texte(serie):
        return None
    for nom, convertir in (("date", vers_date), ("nombre", vers_nombre)):
        if convertir(valeurs).notna().mean() >= SEUIL_TYPE:
            return nom
    return None


def types_a_corriger(df: pd.DataFrame) -> dict[str, str]:
    suggestions = {colonne: type_suggere(df[colonne]) for colonne in df.columns}
    return {colonne: genre for colonne, genre in suggestions.items() if genre}


# --- Validation et nettoyage -------------------------------------------------

def valider(df: pd.DataFrame) -> Bilan:
    return Bilan(
        lignes=len(df),
        colonnes=df.shape[1],
        manquantes=int(df.isna().sum().sum()),
        doublons=int(df.duplicated().sum()),
        types_a_corriger=types_a_corriger(df),
    )


def detail_colonnes(df: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par colonne : type, valeurs manquantes, valeurs uniques, conseil."""
    corrections = types_a_corriger(df)
    return pd.DataFrame(
        {
            "Colonne": df.columns,
            "Type lu": [nom_type(df[c]) for c in df.columns],
            "Manquantes": df.isna().sum().to_numpy(),
            "% manquant": (df.isna().mean() * 100).round(1).to_numpy(),
            "Uniques": df.nunique().to_numpy(),
            "À convertir en": [corrections.get(c, "") for c in df.columns],
        }
    )


def nom_type(serie: pd.Series) -> str:
    if pdt.is_bool_dtype(serie):
        return "booléen"
    if pdt.is_datetime64_any_dtype(serie):
        return "date"
    if pdt.is_numeric_dtype(serie):
        return "nombre"
    return "texte"


def nettoyer(df: pd.DataFrame, doublons: bool = True, types: bool = True) -> pd.DataFrame:
    """Retire les doublons et corrige les types. Les valeurs manquantes sont gardées."""
    propre = df.copy()
    if types:
        for colonne, genre in types_a_corriger(propre).items():
            propre[colonne] = (vers_date if genre == "date" else vers_nombre)(propre[colonne])
    if doublons:
        propre = propre.drop_duplicates()
    return propre.reset_index(drop=True)


def charger_base() -> pd.DataFrame:
    """Base de retours nettoyée, avec le délai entre l'achat et le retour."""
    df = nettoyer(lire_csv(CHEMIN_BASE.read_bytes()))
    df["delai_jours"] = (df["date_retour"] - df["date_achat"]).dt.days
    return df


# --- Statistiques et filtres -------------------------------------------------

def colonnes_par_type(df: pd.DataFrame) -> dict[str, list[str]]:
    groupes: dict[str, list[str]] = {"nombre": [], "date": [], "texte": [], "booléen": []}
    for colonne in df.columns:
        groupes[nom_type(df[colonne])].append(colonne)
    return groupes


def statistiques(df: pd.DataFrame) -> pd.DataFrame:
    """Statistiques descriptives des colonnes numériques."""
    nombres = df[colonnes_par_type(df)["nombre"]]
    if nombres.empty:
        return pd.DataFrame()
    stats = nombres.describe().T
    stats["médiane"] = nombres.median()
    stats = stats.rename(
        columns={"count": "effectif", "mean": "moyenne", "std": "écart-type", "25%": "Q1", "75%": "Q3"}
    )
    ordre = ["effectif", "moyenne", "écart-type", "min", "Q1", "médiane", "Q3", "max"]
    return stats[ordre].round(2)


def filtrer_intervalle(df: pd.DataFrame, colonne: str, mini, maxi) -> pd.DataFrame:
    """Garde les lignes entre deux bornes incluses (nombres ou dates)."""
    if nom_type(df[colonne]) == "date":
        mini = pd.Timestamp(mini)
        maxi = pd.Timestamp(maxi) + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)
    return df[df[colonne].between(mini, maxi)]


def filtrer_categories(df: pd.DataFrame, colonne: str, valeurs: list) -> pd.DataFrame:
    """Garde les lignes dont la valeur est dans la liste. Une liste vide ne filtre rien."""
    return df[df[colonne].isin(valeurs)] if valeurs else df
