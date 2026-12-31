"""Calculs de la page d'accueil."""

from __future__ import annotations

import pandas as pd

JOURS = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
MOIS = ["jan", "fév", "mar", "avr", "mai", "juin", "juil", "août", "sep", "oct", "nov", "déc"]

# Étape atteinte dans le parcours. Un retour refusé s'arrête après le contrôle.
RANG_STATUT = {"Demandé": 1, "Reçu": 2, "Contrôlé": 3, "Refusé": 3, "Accepté": 4, "Remboursé": 5}
ETAPES = ["Demandés", "Reçus", "Contrôlés", "Acceptés", "Remboursés"]


def sur_periode(df: pd.DataFrame, debut, fin) -> pd.DataFrame:
    return df[df["date_retour"].between(pd.Timestamp(debut), pd.Timestamp(fin))]


def evolution(actuel: float, reference: float) -> float | None:
    """Variation en %, ou None si la référence est nulle."""
    return (actuel - reference) / reference * 100 if reference else None


def parcours(df: pd.DataFrame) -> list[tuple[str, int]]:
    """Nombre de retours ayant atteint au moins chaque étape."""
    rangs = df["statut"].map(RANG_STATUT)
    return [(nom, int((rangs >= i).sum())) for i, nom in enumerate(ETAPES, start=1)]


def par_jour_semaine(df: pd.DataFrame, colonne: str | None = None) -> list[int]:
    """Nombre de lignes (ou de valeurs différentes de `colonne`) par jour, du lundi au dimanche."""
    groupes = df.groupby(df["date_retour"].dt.dayofweek)
    serie = groupes[colonne].nunique() if colonne else groupes.size()
    return serie.reindex(range(7), fill_value=0).astype(int).tolist()


def volume_par_periode(df: pd.DataFrame, pas: str) -> list[tuple[str, int]]:
    """Nombre de retours par mois ou par semaine, périodes vides comprises."""
    frequence = {"Mois": "M", "Semaine": "W"}[pas]
    periodes = df["date_retour"].dt.to_period(frequence)
    if periodes.empty:
        return []
    comptes = periodes.value_counts().reindex(pd.period_range(periodes.min(), periodes.max()), fill_value=0)
    noms = (
        [MOIS[p.month - 1] for p in comptes.index]
        if pas == "Mois"
        else [f"{p.start_time.day} {MOIS[p.start_time.month - 1]}" for p in comptes.index]
    )
    return list(zip(noms, comptes.astype(int).tolist()))


def par_note(df: pd.DataFrame) -> list[int]:
    """Nombre d'avis pour chaque note, de 1 à 5."""
    return df["note"].value_counts().reindex(range(1, 6), fill_value=0).astype(int).tolist()


def chercher(df: pd.DataFrame, mot: str) -> pd.DataFrame:
    """Avis qui contiennent le mot, sans tenir compte des majuscules."""
    return df[df["avis"].fillna("").str.lower().str.contains(mot.strip().lower(), regex=False)]
