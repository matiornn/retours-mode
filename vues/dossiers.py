"""Dossiers : un retour réunit une ligne du CSV, un avis et parfois une photo.

Chaque dossier est un objet `Retour` (voir coeur/retour.py). Les objets sont créés
une seule fois pour toute l'application : la règle de délai est un attribut de
classe, elle est donc la même pour tous les visiteurs, comme le firmware des robots.
"""

from html import escape

import streamlit as st

from coeur.images import DOSSIER_PHOTOS
from coeur.retour import Retour
from coeur.texte import analyser_sentiment
from interface import composants as ui

df = ui.base_retours()


@st.cache_resource(show_spinner=False)
def creer_dossiers() -> dict[str, Retour]:
    Retour.nombre_retours = 0  # évite de compter deux fois si le cache est vidé
    return {r.id_retour: r for r in Retour.depuis_lignes(df.to_dict("records"))}


dossiers = creer_dossiers()

with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    st.title("Dossiers", anchor=False, width="content")
    avec_photo = st.toggle("Seulement avec une photo", True)

st.html(
    '<div class="note" style="font-size:16px;max-width:900px">Cas concret : au service client, tu ouvres un retour, tu lis '
    "l'avis, tu regardes la photo, puis tu décides de rembourser ou non. Les trois types de données du projet "
    "sont réunis au même endroit.</div>"
)

# --- Règle commune ---
gauche, milieu, droite = st.columns([1.6, 1, 1], gap="small")
with gauche.container(key="carte_regle", height="stretch"):
    ui.titre("Délai maximum pour rendre un article", "Attribut de classe : le changement vaut pour tous les dossiers.")
    delai = st.slider("Jours", 7, 60, Retour.delai_max, label_visibility="collapsed")
    if delai != Retour.delai_max:
        Retour.changer_delai(delai)
hors_delai = sum(not r.dans_les_delais for r in dossiers.values())
with milieu:
    ui.carte_chiffre("total", "Dossiers créés", ui.nombre(Retour.nombre_retours), "compteur nombre_retours")
with droite:
    ui.carte_chiffre("hors_delai", "Hors délai", ui.nombre(hors_delai), f"rendus après {Retour.delai_max} jours")

# --- Un dossier ---
choix = df[df["photo"].notna()] if avec_photo else df
with st.container(key="carte_choix"):
    # On propose d'abord un dossier encore à traiter.
    ouverts = [i for i, d in enumerate(choix["statut"]) if d not in ("Remboursé", "Refusé")]
    identifiant = st.selectbox(
        "Dossier", choix["id_retour"], index=ouverts[0] if ouverts else 0,
        format_func=lambda i: f"{i} · {dossiers[i].article} · {dossiers[i].motif}"
    )
ligne, retour = df.set_index("id_retour").loc[identifiant], dossiers[identifiant]


def agir(action, *arguments) -> None:
    try:
        action(*arguments)
    except ValueError as erreur:
        st.session_state["erreur_dossier"] = str(erreur)


photo, infos, argent = st.columns([1, 1.4, 1.2], gap="small")
with photo.container(key="carte_photo", height="stretch"):
    if isinstance(ligne["photo"], str):
        st.image(DOSSIER_PHOTOS / ligne["photo"], width="stretch")
    else:
        ui.titre("Pas de photo", "Le client n'en a pas envoyé.")

with infos.container(key="carte_detail", height="stretch"):
    ui.titre(retour.article)
    st.html(
        ui.fiche(
            {
                "Client": ligne["id_client"],
                "Taille et couleur": f"{ligne['taille'] if isinstance(ligne['taille'], str) else 'inconnue'}, {ligne['couleur']}",
                "Achat": f"{retour.date_achat:%d/%m/%Y}",
                "Retour": f"{retour.date_retour:%d/%m/%Y}, après {retour.delai} jours",
                "Motif": retour.motif,
                "Canal": ligne["canal"],
                "Statut dans la base": ligne["statut"],
            }
        )
    )
    if isinstance(ligne["avis"], str):
        sentiment = analyser_sentiment(ligne["avis"])
        st.html(
            f'<div class="resultat">{escape(ligne["avis"])}</div>'
            f'<div style="margin-top:14px"><span class="pilule"><span>Sentiment</span>{sentiment.etiquette}</span></div>'
        )

with argent.container(key="carte_remboursement", height="stretch"):
    ui.titre("Reste à rembourser")
    verse = retour.montant - retour.reste_a_rembourser
    st.html(
        f'<div class="ligne" style="margin:18px 0 24px"><div class="grand">{ui.nombre(retour.reste_a_rembourser, 2)} €</div>'
        f'<span class="pilule">{"Clôturé" if retour.etat == "clôturé" else "Ouvert"}</span></div>'
        + ui.jauges([("Déjà remboursé", f"{ui.nombre(verse, 2)} € sur {ui.nombre(retour.montant, 2)} €",
                      verse / retour.montant if retour.montant else 1, ui.VERT)])
    )
    if retour.etat == "ouvert":
        somme = st.number_input("Somme à rembourser (€)", 0.01, None, max(0.01, retour.reste_a_rembourser), key=f"somme_{identifiant}_{verse}")
        st.button("Rembourser", type="primary", on_click=agir, args=(retour.rembourser, somme), disabled=not retour.dans_les_delais)
        if not retour.dans_les_delais:
            st.caption(f"Hors délai : {retour.delai} jours pour {retour.delai_max} autorisés.")
    else:
        st.button("Rouvrir le dossier", on_click=agir, args=(retour.rouvrir,))
    if erreur := st.session_state.pop("erreur_dossier", None):
        st.error(erreur)

with st.container(key="carte_objet"):
    ui.titre("L'objet Python", "Résultat de afficher_infos(), comme dans l'exercice Robot.")
    st.code(retour.afficher_infos(), language=None, wrap_lines=True)
