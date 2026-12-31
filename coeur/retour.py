"""Un dossier de retour, en programmation orientée objet.

Même structure que l'exercice `Robot` du cours :

    Robot                       Retour
    nombre_robots               nombre_retours        (attribut de classe)
    version_firmware            delai_max             (attribut de classe)
    energie                     reste_a_rembourser    (attribut d'instance)
    travailler()                rembourser()
    recharger()                 rouvrir()
    mettre_a_jour_firmware()    changer_delai()       (méthode de classe)
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date


class Retour:
    # Attributs de classe : partagés par tous les retours.
    nombre_retours: int = 0
    delai_max: int = 30

    def __init__(
        self,
        id_retour: str,
        article: str,
        montant: float,
        date_achat: date,
        date_retour: date,
        motif: str = "",
        rembourse: bool = False,
    ) -> None:
        if montant < 0:
            raise ValueError("Le montant ne peut pas être négatif.")
        # Attributs d'instance : propres à chaque retour.
        self.id_retour = id_retour
        self.article = article
        self.montant = montant
        self.date_achat = date_achat
        self.date_retour = date_retour
        self.motif = motif
        self.reste_a_rembourser = 0.0 if rembourse else montant
        self.etat = "clôturé" if rembourse else "ouvert"
        Retour.nombre_retours += 1

    @property
    def delai(self) -> int:
        """Nombre de jours entre l'achat et le retour."""
        return (self.date_retour - self.date_achat).days

    @property
    def dans_les_delais(self) -> bool:
        return self.delai <= self.delai_max

    def rembourser(self, somme: float) -> float:
        """Rembourse une somme et renvoie ce qui a vraiment été versé.

        Le reste ne passe jamais sous zéro ; à zéro, le dossier se clôture seul.
        """
        if somme <= 0:
            raise ValueError("La somme doit être positive.")
        if not self.dans_les_delais:
            raise ValueError(f"Retour fait après {self.delai} jours : le maximum est de {self.delai_max}.")
        versement = min(somme, self.reste_a_rembourser)
        self.reste_a_rembourser = round(self.reste_a_rembourser - versement, 2)
        if self.reste_a_rembourser == 0:
            self.etat = "clôturé"
        return versement

    def rouvrir(self) -> None:
        """Annule les remboursements et rouvre le dossier."""
        self.reste_a_rembourser = self.montant
        self.etat = "ouvert"

    def afficher_infos(self) -> str:
        return (
            f"Retour : {self.id_retour} | Article : {self.article} | "
            f"Reste : {self.reste_a_rembourser:.2f} € | État : {self.etat} | "
            f"Délai max : {self.delai_max} jours"
        )

    @classmethod
    def changer_delai(cls, jours: int) -> None:
        """Change la règle pour tous les retours, déjà créés ou à venir."""
        if jours < 1:
            raise ValueError("Le délai doit être d'au moins un jour.")
        cls.delai_max = jours

    @classmethod
    def depuis_lignes(cls, lignes: Iterable[dict]) -> list[Retour]:
        """Crée un objet par ligne de la base."""
        return [
            cls(
                id_retour=ligne["id_retour"],
                article=ligne["article"],
                montant=float(ligne["montant"]),
                date_achat=ligne["date_achat"].date(),
                date_retour=ligne["date_retour"].date(),
                motif=ligne["motif"],
                rembourse=ligne["statut"] == "Remboursé",
            )
            for ligne in lignes
        ]

    def __repr__(self) -> str:
        return f"Retour({self.id_retour!r}, {self.montant}, {self.etat!r})"
