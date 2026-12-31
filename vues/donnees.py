"""Données : import, validation, filtres, statistiques et graphiques d'un CSV."""

import pandas as pd
import streamlit as st

from coeur import donnees
from interface import composants as ui
from interface import graphiques as gr

MAX_CATEGORIES = 30


@st.cache_data(show_spinner=False)
def lire(contenu: bytes) -> pd.DataFrame:
    return donnees.lire_csv(contenu)


# --- Import ---
with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    st.title("Données", anchor=False, width="content")
    source = st.segmented_control(
        "Source", ["Base de retours", "Mon fichier CSV"], default="Base de retours", required=True, label_visibility="collapsed"
    )

if source == "Mon fichier CSV":
    with st.container(key="carte_import"):
        fichier = st.file_uploader("Choisis un fichier CSV (virgule, point-virgule ou tabulation)", type="csv")
    if fichier is None:
        st.stop()
    contenu, nom = fichier.getvalue(), fichier.name
else:
    contenu, nom = donnees.CHEMIN_BASE.read_bytes(), "retours.csv"

try:
    brut = lire(contenu)
except donnees.FichierInvalide as erreur:
    st.error(str(erreur))
    st.stop()

# --- Validation ---
bilan = donnees.valider(brut)
for colonne, (cle, titre, valeur, note) in zip(
    st.columns(4, gap="small"),
    [
        ("lignes", "Lignes", ui.nombre(bilan.lignes), f"{bilan.colonnes} colonnes"),
        ("vides", "Valeurs manquantes", ui.nombre(bilan.manquantes), f"tableau rempli à {ui.nombre(bilan.taux_complet * 100, 1)} %"),
        ("doublons", "Lignes en double", ui.nombre(bilan.doublons), "lignes identiques à une autre"),
        ("types", "Types à corriger", ui.nombre(len(bilan.types_a_corriger)), ", ".join(bilan.types_a_corriger) or "rien à signaler"),
    ],
):
    with colonne:
        ui.carte_chiffre(cle, titre, valeur, note)

with st.container(key="carte_qualite"):
    ui.titre("Qualité des colonnes", f"Contrôle du fichier {nom} tel qu'il a été importé.")
    st.dataframe(
        donnees.detail_colonnes(brut),
        hide_index=True,
        height=250,
        column_config={"% manquant": st.column_config.ProgressColumn(format="%.1f %%", min_value=0, max_value=100)},
    )
    with st.container(horizontal=True, gap="large"):
        sans_doublons = st.toggle("Retirer les doublons", True)
        corriger = st.toggle("Corriger les types", True)

df = donnees.nettoyer(brut, sans_doublons, corriger)
if source == "Base de retours" and corriger:
    df["delai_jours"] = (df["date_retour"] - df["date_achat"]).dt.days

# --- Filtres ---
groupes = donnees.colonnes_par_type(df)
categories = [c for c in groupes["texte"] + groupes["booléen"] if 1 < df[c].nunique() <= MAX_CATEGORIES]
filtrables = groupes["date"] + groupes["nombre"] + categories
par_defaut = [c for c in ("date_retour", "prix", "categorie", "motif") if c in filtrables] or filtrables[:3]

with st.container(key="carte_filtres"):
    ui.titre("Filtres")
    choisies = st.multiselect("Colonnes à filtrer", filtrables, par_defaut, key=f"filtres_{nom}")
    filtre = df
    for debut in range(0, len(choisies), 4):
        for colonne, champ in zip(st.columns(4), choisies[debut:debut + 4]):
            cle, serie = f"filtre_{nom}_{champ}", df[champ].dropna()
            with colonne:
                if champ in categories:
                    valeurs = st.multiselect(champ, sorted(serie.unique(), key=str), key=cle, placeholder="Tout")
                    filtre = donnees.filtrer_categories(filtre, champ, valeurs)
                    continue
                if serie.nunique() < 2:
                    st.caption(f"{champ} : une seule valeur, rien à filtrer.")
                    continue
                if champ in groupes["date"]:
                    bornes = (serie.min().date(), serie.max().date())
                    choix = st.date_input(champ, bornes, *bornes, format="DD/MM/YYYY", key=cle)
                else:
                    bornes = (float(serie.min()), float(serie.max()))
                    choix = st.slider(champ, *bornes, bornes, key=cle)
                # Tant que rien n'est réglé, les lignes vides restent.
                if len(choix) == 2 and tuple(choix) != bornes:
                    filtre = donnees.filtrer_intervalle(filtre, champ, *choix)
    st.html(f'<div class="note">{ui.nombre(len(filtre))} lignes gardées sur {ui.nombre(len(df))}.</div>')

if filtre.empty:
    st.warning("Aucune ligne ne correspond à ces filtres.")
    st.stop()

# --- Graphiques et statistiques ---
nombres = [c for c in groupes["nombre"] if filtre[c].notna().any()]
if nombres:
    gauche, droite = st.columns(2, gap="small")
    with gauche.container(key="carte_histo", height="stretch"):
        ui.titre("Histogramme")
        a, b = st.columns(2)
        champ = a.selectbox("Colonne", nombres, key=f"h_{nom}")
        classes = b.slider("Nombre de classes", 5, 60, 25)
        gr.afficher(gr.histogramme(filtre[champ], classes), "histo")
    with droite.container(key="carte_boites", height="stretch"):
        ui.titre("Boîtes à moustaches")
        a, b = st.columns(2)
        champ = a.selectbox("Colonne", nombres, key=f"b_{nom}", index=min(1, len(nombres) - 1) if "prix" not in nombres else nombres.index("prix"))
        regroupables = [c for c in categories if df[c].nunique() <= 12]
        groupe = b.selectbox("Par", [None, *regroupables], key=f"g_{nom}", format_func=lambda c: c or "Aucun groupe",
                             index=regroupables.index("categorie") + 1 if "categorie" in regroupables else 0)
        gr.afficher(gr.boites(filtre, champ, groupe), "boites")

    gauche, droite = st.columns(2, gap="small")
    with gauche.container(key="carte_corr", height="stretch"):
        ui.titre("Corrélations", "1 : évoluent ensemble. −1 : en sens inverse. 0 : aucun lien linéaire.")
        variables = [c for c in nombres if filtre[c].nunique() > 1]
        if len(variables) > 1:
            gr.afficher(gr.correlations(filtre[variables]), "corr", 440)
        else:
            st.caption("Il faut au moins deux colonnes numériques qui varient.")
    with droite.container(key="carte_stats", height="stretch"):
        ui.titre("Statistiques descriptives")
        st.dataframe(donnees.statistiques(filtre))
        textes = [c for c in categories if filtre[c].notna().any()]
        if textes:
            resume = filtre[textes].astype("string").describe().T
            resume.columns = ["effectif", "valeurs", "la plus fréquente", "fois"]
            st.dataframe(resume)
else:
    st.info("Ce fichier n'a aucune colonne numérique : pas de graphique à afficher.")

with st.container(key="carte_table"):
    ui.titre("Tableau filtré")
    dates = {c: st.column_config.DateColumn(format="DD/MM/YYYY") for c in groupes["date"]}
    st.dataframe(filtre, hide_index=True, height=300, column_config=dates)
    st.download_button(
        "Télécharger le CSV nettoyé", filtre.to_csv(index=False).encode("utf-8-sig"), "donnees_nettoyees.csv", "text/csv",
        icon=":material/download:",
    )
