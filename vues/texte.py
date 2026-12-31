"""Texte : nettoyage, statistiques et sentiment d'un texte ou de tous les avis."""

import re
from html import escape

import pandas as pd
import streamlit as st

from coeur import texte as tx
from interface import composants as ui
from interface import graphiques as gr

EXEMPLE = (
    "RT @ourlet_mode : La robe est superbe mais la taille est beaucoup trop petite… Je suis déçue de la taille, "
    "je ne recommande pas. Le remboursement a été rapide, merci ! #retour https://exemple.fr/p/42"
)
COULEURS = {"Positif": ui.VERT, "Neutre": "#8a8a8a", "Négatif": ui.ROSE}

with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    st.title("Texte", anchor=False, width="content")
    source = st.segmented_control(
        "Source", ["Écrire un texte", "Fichier .txt", "Tous les avis"], default="Écrire un texte", required=True,
        label_visibility="collapsed",
    )


def surligner(brut: str, mots: tuple[tuple[str, float], ...]) -> str:
    """Colorie, dans l'ordre du texte, les mots qui ont compté dans le score."""
    html, position = "", 0
    for mot, poids in mots:
        trouve = re.search(rf"\b{re.escape(mot)}\b", brut[position:], re.IGNORECASE)
        if not trouve:
            continue
        debut, fin = position + trouve.start(), position + trouve.end()
        classe = "pos" if poids > 0 else "neg"
        html += f'{escape(brut[position:debut])}<mark class="{classe}">{escape(brut[debut:fin])}</mark>'
        position = fin
    return (html + escape(brut[position:])).replace("\n", "<br>")


def analyser_un_texte(brut: str) -> None:
    stats, sentiment = tx.calculer_stats(brut), tx.analyser_sentiment(brut)
    for colonne, (cle, nom, valeur, note) in zip(
        st.columns(4, gap="small"),
        [
            ("mots", "Mots", ui.nombre(stats.mots), f"{ui.nombre(stats.caracteres)} caractères"),
            ("uniques", "Mots différents", ui.nombre(stats.mots_uniques), f"{stats.richesse * 100:.0f} % du texte"),
            ("phrases", "Phrases", ui.nombre(stats.phrases), f"{ui.nombre(stats.mots / max(1, stats.phrases), 1)} mots par phrase"),
            ("longueur", "Lettres par mot", ui.nombre(stats.longueur_moyenne, 1), "en moyenne"),
        ],
    ):
        with colonne:
            ui.carte_chiffre(cle, nom, valeur, note)

    gauche, droite = st.columns([1.25, 1], gap="small")
    with gauche.container(key="carte_nettoyage", height="stretch"):
        ui.titre("Nettoyage")
        etapes = st.pills("Étapes, dans l'ordre", list(tx.ETAPES), selection_mode="multi", default=list(tx.ETAPES))
        vides = st.toggle("Retirer les mots vides (le, de, et, pas…)", True)
        mots = tx.simple_tokenize(tx.nettoyer_texte(brut, etapes))
        if vides:
            mots = tx.remove_stopwords(mots)
        st.html(f'<div class="resultat">{escape(" ".join(mots)) or "Plus aucun mot."}</div>')
        st.html(f'<div class="note">{ui.nombre(len(mots))} mots après nettoyage.</div>')
    with droite.container(key="carte_sentiment", height="stretch"):
        ui.titre("Sentiment")
        couleur = COULEURS[sentiment.etiquette]
        st.html(
            f'<div class="ligne" style="margin:14px 0 20px"><div class="grand">{sentiment.etiquette}</div>'
            f'<span class="pilule"><span>Score</span>{ui.nombre(sentiment.score, 2)}</span></div>'
            # Repère : -1 à gauche, 0 au milieu, 1 à droite.
            f'<div style="position:relative;height:10px;border-radius:6px;background:linear-gradient(90deg,{ui.ROSE},#e2e2e2 50%,{ui.VERT})">'
            f'<i style="position:absolute;top:-5px;left:calc({(sentiment.score + 1) * 50:.0f}% - 10px);width:20px;height:20px;'
            f'border-radius:50%;background:{couleur};border:3px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.3)"></i></div>'
            '<div class="note" style="display:flex;justify-content:space-between;margin-top:10px"><span>Négatif</span><span>Positif</span></div>'
        )
        st.html(f'<div class="annote" style="max-height:220px;overflow:auto">{surligner(brut, sentiment.mots)}</div>')
        if not sentiment.mots:
            st.caption("Aucun mot du lexique n'a été trouvé.")

    frequents = tx.mots_frequents([brut])
    if frequents and frequents[0][1] > 1:  # inutile si chaque mot n'apparaît qu'une fois
        with st.container(key="carte_frequents"):
            ui.titre("Mots les plus fréquents")
            gr.afficher(gr.barres_mots(frequents), "mots", max(140, 32 * len(frequents)))


@st.cache_data(show_spinner=False)
def avis_analyses() -> pd.DataFrame:
    df = ui.base_retours().dropna(subset=["avis"]).copy()
    resultats = df["avis"].map(tx.analyser_sentiment)
    df["sentiment"] = resultats.map(lambda s: s.etiquette)
    df["score"] = resultats.map(lambda s: s.score)
    df["mots"] = df["avis"].map(lambda a: tx.calculer_stats(a).mots)
    return df


def analyser_les_avis() -> None:
    df = avis_analyses()
    motifs = st.pills("Motifs", sorted(df["motif"].unique()), selection_mode="multi", label_visibility="collapsed")
    if motifs:
        df = df[df["motif"].isin(motifs)]
    parts = df["sentiment"].value_counts(normalize=True)
    notes = df.dropna(subset=["note"])
    attendu = notes["note"].map(lambda n: "Négatif" if n <= 2 else "Positif" if n >= 4 else "Neutre")
    for colonne, (cle, nom, valeur, note) in zip(
        st.columns(4, gap="small"),
        [
            ("nb_avis", "Avis analysés", ui.nombre(len(df)), "les retours sans avis sont ignorés"),
            ("negatifs", "Avis négatifs", f"{parts.get('Négatif', 0) * 100:.0f} %", f"et {parts.get('Positif', 0) * 100:.0f} % de positifs"),
            ("long_avis", "Longueur", ui.nombre(df["mots"].mean(), 1), "mots par avis en moyenne"),
            ("accord", "Accord avec la note", f"{(attendu == notes['sentiment']).mean() * 100:.0f} %", "1-2 négatif, 3 neutre, 4-5 positif"),
        ],
    ):
        with colonne:
            ui.carte_chiffre(cle, nom, valeur, note)

    gauche, droite = st.columns(2, gap="small")
    with gauche.container(key="carte_motifs", height="stretch"):
        ui.titre("Sentiment par motif de retour")
        gr.afficher(gr.sentiments_empiles(pd.crosstab(df["motif"], df["sentiment"], normalize="index") * 100), "motifs", 380, legende=True)
    with droite.container(key="carte_mots_avis", height="stretch"):
        ui.titre("Mots les plus fréquents")
        gr.afficher(gr.barres_mots(tx.mots_frequents(df["avis"])), "mots_avis", 380)
    with st.container(key="carte_liste"):
        ui.titre("Avis")
        st.dataframe(
            df[["avis", "sentiment", "score", "note", "motif", "article"]].sort_values("score"), hide_index=True, height=320,
            column_config={"avis": st.column_config.TextColumn(width="large")},
        )


if source == "Tous les avis":
    analyser_les_avis()
else:
    with st.container(key="carte_saisie"):
        if source == "Fichier .txt":
            fichier = st.file_uploader("Choisis un fichier .txt", type="txt")
            contenu = ""
            if fichier:
                try:
                    contenu = fichier.getvalue().decode("utf-8-sig")
                except UnicodeDecodeError:
                    contenu = fichier.getvalue().decode("cp1252", errors="replace")
        else:
            contenu = st.text_area("Ton texte", EXEMPLE, height=120)
    if contenu.strip():
        analyser_un_texte(contenu)
    elif source == "Écrire un texte" or fichier:
        st.info("Le texte est vide.")
