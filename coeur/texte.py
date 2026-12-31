"""Nettoyage, statistiques et sentiment d'un texte en français.

Les fonctions de nettoyage viennent du cours. Trois ajustements :
- le point de `www.` est échappé dans l'expression régulière ;
- l'apostrophe est remplacée par une espace avant de retirer la ponctuation,
  sinon « l'article » devient « larticle » ;
- la liste de mots vides est plus longue.
"""

from __future__ import annotations

import re
import string
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass

# --- Nettoyage (cours) -------------------------------------------------------


def to_lower(text: str) -> str:
    return text.lower()


def remove_urls(text: str) -> str:
    return re.sub(r"http\S+|www\.\S+", " ", text)


def remove_mentions(text: str) -> str:
    return re.sub(r"@\w+", " ", text)


def remove_rt(text: str) -> str:
    return re.sub(r"\brt\b", " ", text, flags=re.IGNORECASE)


def remove_hash_keep_word(text: str) -> str:
    return re.sub(r"#(\w+)", r"\1", text)


def split_apostrophes(text: str) -> str:
    text = re.sub(r"aujourd['’]hui", "aujourdhui", text, flags=re.IGNORECASE)
    return re.sub(r"['’]", " ", text)


def remove_punctuation(text: str) -> str:
    translator = str.maketrans("", "", string.punctuation + "«»…–—")
    return text.translate(translator)


def clean_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def simple_tokenize(text: str) -> list[str]:
    return text.split()


FRENCH_STOPWORDS = frozenset(
    ["le", "la", "les", "de", "des", "du", "un", "une", "au", "aux", "en", "et", "je", "tu", "il", "elle", "on", "nous", "vous", "ils", "elles", "ce", "cet", "cette", "ces", "ça", "se", "sa", "ses", "son", "ne", "pas", "plus", "pour", "par", "avec", "sur", "aujourdhui", "l", "d", "j", "m", "t", "s", "c", "n", "qu", "y", "a", "à", "ai", "as", "est", "es", "sont", "été", "suis", "était", "être", "avoir", "avait", "ont", "que", "qui", "quoi", "dont", "où", "ou", "mais", "donc", "car", "ni", "si", "mon", "ma", "mes", "ton", "ta", "tes", "leur", "leurs", "notre", "votre", "me", "te", "lui", "eux", "moi", "toi", "là", "dans", "sans", "sous", "chez", "vers", "très", "trop", "tout", "toute", "tous", "comme", "alors", "même", "juste", "après", "avant", "peu", "aussi", "bien", "fait", "faire"]
)


def remove_stopwords(tokens: Iterable[str]) -> list[str]:
    return [t for t in tokens if t not in FRENCH_STOPWORDS]


# Chaque étape a un nom affiché dans l'application ; l'ordre compte.
ETAPES: dict[str, Callable[[str], str]] = {
    "Minuscules": to_lower,
    "Liens": remove_urls,
    "Mentions @": remove_mentions,
    "RT": remove_rt,
    "Hashtags": remove_hash_keep_word,
    "Apostrophes": split_apostrophes,
    "Ponctuation": remove_punctuation,
}


def nettoyer_texte(texte: str, etapes: Iterable[str] | None = None) -> str:
    """Applique les étapes choisies (toutes par défaut), dans l'ordre de ETAPES."""
    choisies = set(ETAPES if etapes is None else etapes)
    for nom, etape in ETAPES.items():
        if nom in choisies:
            texte = etape(texte)
    return clean_spaces(texte)


def extraire_mots(texte: str, mots_vides: bool = True) -> list[str]:
    """Texte brut -> liste de mots propres. `mots_vides=True` retire les mots vides."""
    mots = simple_tokenize(nettoyer_texte(texte))
    return remove_stopwords(mots) if mots_vides else mots


# --- Statistiques ------------------------------------------------------------


@dataclass(frozen=True)
class StatsTexte:
    caracteres: int
    mots: int
    mots_uniques: int
    phrases: int
    longueur_moyenne: float

    @property
    def richesse(self) -> float:
        """Part de mots différents dans le texte."""
        return self.mots_uniques / self.mots if self.mots else 0.0


def calculer_stats(texte: str) -> StatsTexte:
    mots = extraire_mots(texte, mots_vides=False)
    phrases = [p for p in re.split(r"[.!?…]+(?:\s|$)", remove_urls(texte)) if p.strip()]
    return StatsTexte(
        caracteres=len(texte),
        mots=len(mots),
        mots_uniques=len(set(mots)),
        phrases=len(phrases),
        longueur_moyenne=round(sum(map(len, mots)) / len(mots), 1) if mots else 0.0,
    )


def mots_frequents(textes: Iterable[str], nombre: int = 12) -> list[tuple[str, int]]:
    compteur: Counter[str] = Counter()
    for texte in textes:
        compteur.update(extraire_mots(texte))
    return compteur.most_common(nombre)


# --- Sentiment ---------------------------------------------------------------

LEXIQUE: dict[str, float] = {
    **dict.fromkeys(
        ["superbe", "parfait", "parfaite", "parfaits", "magnifique", "adore", "génial", "géniale", "excellent", "excellente", "impeccable", "ravi", "ravie"], 2.0),
    **dict.fromkeys(
        ["bon", "bonne", "beau", "belle", "joli", "jolie", "agréable", "confortable", "conforme", "facile", "rapide", "merci", "plaisir", "recommande", "recommanderai", "content", "contente", "satisfait", "satisfaite", "fiable", "efficace", "doux", "douce", "aime", "top", "réussi"], 1.0),
    **dict.fromkeys(
        ["petit", "petite", "serré", "serrée", "large", "ample", "grand", "grande", "terne", "lente", "lent", "retard", "tard", "fragile", "rêche", "pénible", "dommage", "différent", "différente", "cher", "chère", "moyen", "moyenne"], -1.0),
    **dict.fromkeys(
        ["horrible", "inacceptable", "nul", "nulle", "furieux", "furieuse", "déçu", "déçue", "décevant", "décevante", "moche", "mauvais", "mauvaise", "abîmé", "abîmée", "tache", "trou", "déchiré", "déchirée", "lâché", "terrible", "déteste", "cassé", "arnaque", "sale"], -2.0),
}
# « pas terrible » reste négatif en français : on ne retourne pas ces mots.
SANS_INVERSION = {"terrible"}
NEGATIONS = {"pas", "jamais", "aucun", "aucune", "sans", "ni", "plus"}
INTENSIFICATEURS = {"très": 1.5, "trop": 1.5, "vraiment": 1.5, "beaucoup": 1.3, "tellement": 1.5}
PORTEE_NEGATION = 3
SEUIL_NEUTRE = 0.15


@dataclass(frozen=True)
class Sentiment:
    score: float  # entre -1 (négatif) et 1 (positif)
    mots: tuple[tuple[str, float], ...]  # mots reconnus et leur poids

    @property
    def etiquette(self) -> str:
        if self.score > SEUIL_NEUTRE:
            return "Positif"
        return "Négatif" if self.score < -SEUIL_NEUTRE else "Neutre"


def analyser_sentiment(texte: str) -> Sentiment:
    """Score basé sur un lexique, la négation et les intensificateurs.

    Les mots vides ne sont PAS retirés avant : « pas » en fait partie, et sans
    lui « je ne recommande pas » deviendrait positif.
    """
    # La négation ne passe pas d'un bout de phrase à l'autre.
    segments = re.split(r"[.!?,;:…]+|\bmais\b", remove_urls(texte.lower()))
    reconnus: list[tuple[str, float]] = []
    for segment in segments:
        mots = extraire_mots(segment, mots_vides=False)
        for i, mot in enumerate(mots):
            poids = LEXIQUE.get(mot)
            if poids is None:
                continue
            precedents = mots[max(0, i - PORTEE_NEGATION):i]
            if precedents:
                poids *= INTENSIFICATEURS.get(precedents[-1], 1.0)
            # « ne recommande pas » : la négation peut aussi suivre le verbe.
            nie = any(p in NEGATIONS for p in precedents) or (
                "ne" in precedents and mots[i + 1:i + 2] and mots[i + 1] in NEGATIONS
            )
            if nie and mot not in SANS_INVERSION:
                poids *= -0.8
            reconnus.append((mot, round(poids, 2)))
    if not reconnus:
        return Sentiment(0.0, ())
    total = sum(p for _, p in reconnus)
    return Sentiment(round(total / (abs(total) + 2), 2), tuple(reconnus))
