"""Point d'entrée : streamlit run app.py"""

import streamlit as st

from interface.composants import afficher_entete

st.set_page_config(page_title="ourlet · Retours clients", page_icon="🧵", layout="wide")

PAGES = {
    "Accueil": st.Page("vues/accueil.py", title="Accueil", default=True),
    "Données": st.Page("vues/donnees.py", title="Données"),
    "Texte": st.Page("vues/texte.py", title="Texte"),
    "Images": st.Page("vues/images.py", title="Images"),
    "Dossiers": st.Page("vues/dossiers.py", title="Dossiers"),
}

page = st.navigation(list(PAGES.values()), position="hidden")
afficher_entete(PAGES, page)
page.run()
