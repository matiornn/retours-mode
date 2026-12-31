"""Accueil : les chiffres clés des retours sur une période, comparés à une autre."""

from datetime import date
from html import escape

import streamlit as st

from coeur import indicateurs as ind
from coeur.retour import Retour
from coeur.texte import analyser_sentiment
from interface import composants as ui

df = ui.base_retours()
MINI, MAXI = df["date_retour"].min().date(), df["date_retour"].max().date()


def choisir_periode(nom: str, defaut: tuple[date, date]) -> tuple[date, date]:
    choix = st.date_input(nom, defaut, MINI, MAXI, format="DD/MM/YYYY", label_visibility="collapsed", width=265)
    if len(choix) < 2:
        st.stop()  # l'utilisateur n'a cliqué que sur la première date
    return choix


with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    st.title("Vue d'ensemble", anchor=False, width="content")
    with st.container(horizontal=True, vertical_alignment="center", gap="small", width="content", key="controles"):
        periode = choisir_periode("Période", (date(2026, 7, 1), MAXI))
        st.html('<div class="entre">comparé à</div>', width="content")
        reference = choisir_periode("Période de comparaison", (MINI, date(2026, 6, 30)))
        pas = st.selectbox("Pas de temps", ["Semaine", "Mois"], label_visibility="collapsed", width=130)

actuel, avant = ind.sur_periode(df, *periode), ind.sur_periode(df, *reference)
if actuel.empty:
    st.info("Aucun retour sur cette période. Choisis d'autres dates.")
    st.stop()


def signe(valeur: float, decimales: int = 0) -> str:
    return ("+" if valeur >= 0 else "−") + ui.nombre(abs(valeur), decimales)


# --- Première ligne : parcours et montant ---
gauche, droite = st.columns([2.05, 1], gap="small")
with gauche.container(key="carte_parcours"):
    ui.titre("Parcours des retours")
    ui.dessiner(ui.entonnoir(ind.parcours(actuel)), "parcours")
    with st.container(key="explorer"):
        mot = st.text_input(
            ":material/auto_awesome: Que veux-tu chercher dans les avis ?", placeholder="Tape un mot : taille, tache, retard…"
        )
        if mot.strip():
            trouves = ind.chercher(actuel, mot)
            balise = f'<span class="balise">/{escape(mot.strip())}</span>'
            if trouves.empty:
                st.html(f'<div class="reponse">Aucun avis ne contient {balise} sur cette période.</div>')
            else:
                exemple = escape(trouves["avis"].iloc[0])
                st.html(
                    f'<div class="reponse"><b>{len(trouves)} avis</b> avec {balise}. Note moyenne : '
                    f'<b>{ui.nombre(trouves["note"].mean(), 1)}/5</b>. Motif principal : '
                    f'<b>{escape(trouves["motif"].mode()[0])}</b>.<br>« {exemple} »</div>'
                )

with droite.container(key="carte_montant", height="stretch"):
    ui.titre("Montant retourné")
    total = actuel["montant"].sum()
    variation = ind.evolution(total, avant["montant"].sum())
    canaux = actuel.groupby("canal")["montant"].sum()
    couleurs = {"En ligne": ui.VERT, "Boutique": ui.BLEU, "Marketplace": ui.ROSE}
    st.html(
        f'<div class="ligne" style="margin-top:26px"><div class="geant">{ui.nombre(total)} €</div>'
        f'{ui.pilule_evolution(variation, hausse_positive=False)}</div><div class="trait"></div>'
        + ui.jauges(
            [(nom, f"{ui.nombre(canaux.get(nom, 0))} €", canaux.get(nom, 0) / total, c) for nom, c in couleurs.items()]
        )
    )

# --- Deuxième ligne : volume, jours et notes, constats ---
col1, col2, col3 = st.columns([1.15, 1.95, 1.5], gap="small")
with col1.container(key="carte_volume", height="stretch"):
    ui.titre("Retours par semaine" if pas == "Semaine" else "Retours par mois")
    ui.dessiner(ui.escalier(ind.volume_par_periode(actuel, pas)), "volume")

with col2:
    with st.container(key="carte_jours"):
        ui.titre("Retours")
        jours = ui.nuage_points(ind.JOURS, ind.par_jour_semaine(actuel), ui.VERT, "Pic")
        ui.dessiner(ui.carte_points(ui.nombre(len(actuel)), jours, signe(len(actuel) - len(avant))), "jours")
    with st.container(key="carte_notes"):
        ui.titre("Note moyenne")
        notes = ui.nuage_points([f"{n}★" for n in range(1, 6)], ind.par_note(actuel), ui.BLEU, "Le plus donné")
        ecart = signe(actuel["note"].mean() - avant["note"].mean(), 2) if len(avant) else "–"
        ui.dessiner(ui.carte_points(ui.nombre(actuel["note"].mean(), 1), notes, ecart), "notes")

with col3:
    taille = actuel[actuel["motif"].isin(["Trop petit", "Trop grand"])]
    avis = actuel["avis"].dropna()
    negatifs = sum(analyser_sentiment(a).etiquette == "Négatif" for a in avis)
    tardifs = actuel[actuel["delai_jours"] > Retour.delai_max]
    constats = [
        (
            f"{len(taille) / len(actuel) * 100:.0f} %",
            "des retours viennent d'un problème de taille.",
            f"Cela fait {len(taille)} retours et {ui.nombre(taille['montant'].sum())} €.",
        ),
        (
            f"{negatifs / max(1, len(avis)) * 100:.0f} %",
            "des avis laissés sont négatifs.",
            f"{negatifs} avis sur {len(avis)}, d'après l'analyse de sentiment de la page Texte.",
        ),
        (
            f"{len(tardifs) / len(actuel) * 100:.0f} %",
            f"des retours arrivent après {Retour.delai_max} jours.",
            f"{len(tardifs)} dossiers hors délai. La règle se change dans la page Dossiers.",
        ),
    ]
    st.html(ui.carte_constats(constats))
