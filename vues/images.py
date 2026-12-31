"""Images : affichage, métadonnées et transformations."""

from pathlib import Path

import streamlit as st

from coeur import images as im
from interface import composants as ui
from interface import graphiques as gr

with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    st.title("Images", anchor=False, width="content")
    source = st.segmented_control(
        "Source", ["Photos des retours", "Mon image"], default="Photos des retours", required=True, label_visibility="collapsed"
    )

base = ui.base_retours().dropna(subset=["photo"]).set_index("photo").sort_index()

reglages, visuel, infos = st.columns([1, 1.75, 1], gap="small")

with reglages.container(key="carte_reglages", height="stretch"):
    ui.titre("Réglages")
    if source == "Mon image":
        fichier = st.file_uploader("Image JPG ou PNG", type=["jpg", "jpeg", "png"])
        contenu, nom = (fichier.getvalue(), fichier.name) if fichier else (None, "")
    else:
        nom = st.selectbox(
            "Photo", list(base.index), format_func=lambda p: f"{base.at[p, 'id_retour']} · {base.at[p, 'article']} {base.at[p, 'couleur']}"
        )
        contenu = (im.DOSSIER_PHOTOS / nom).read_bytes()

    choix = st.multiselect(
        "Transformations", list(im.TRANSFORMATIONS), ["Niveaux de gris", "Contraste"], placeholder="Choisis une transformation",
        help="Elles s'appliquent l'une après l'autre, dans l'ordre où tu les ajoutes.",
    )
    etapes = []
    for nom_transfo in choix:
        r = im.TRANSFORMATIONS[nom_transfo].reglage
        valeur = None
        if r:
            entier = float(r.pas).is_integer()
            bornes = [int(v) if entier else float(v) for v in (r.mini, r.maxi, r.defaut, r.pas)]
            valeur = st.slider(
                f"{nom_transfo} : {r.nom.lower()}", *bornes, key=f"curseur_{nom_transfo}",
                format=("%d" if entier else "%.1f") + r.unite.replace("%", "%%"),
            )
        etapes.append((nom_transfo, valeur))

if contenu is None:
    with visuel.container(key="carte_attente", height="stretch"):
        ui.titre("Aperçu", "Ajoute une image pour commencer.")
    st.stop()

try:
    originale = im.ouvrir_image(contenu)
except im.ImageInvalide as erreur:
    visuel.error(str(erreur))
    st.stop()

prete = im.preparer(originale)
resultat = im.appliquer_chaine(prete, etapes)


def dimensions(image) -> str:
    return f"{image.width} × {image.height} px"


with visuel.container(key="carte_apercu", height="stretch"):
    ui.titre("Avant / après")
    avant, apres = st.columns(2)
    avant.image(prete, caption=f"Originale · {dimensions(prete)}", width="stretch")
    apres.image(resultat, caption=f"{' → '.join(choix) or 'Sans changement'} · {dimensions(resultat)}", width="stretch")
    st.download_button(
        "Télécharger le résultat", im.exporter(resultat), f"{Path(nom).stem}_modifiee.png", "image/png", icon=":material/download:"
    )

with infos.container(key="carte_infos", height="stretch"):
    ui.titre("Métadonnées")
    st.html(ui.fiche(im.lire_metadonnees(originale, contenu, nom)))

gauche, droite = st.columns([1.6, 1], gap="small")
with gauche.container(key="carte_canaux", height="stretch"):
    ui.titre("Répartition des couleurs", "Calculée sur l'image transformée.")
    gr.afficher(gr.canaux_image(im.histogramme(resultat)), "canaux", 260, legende=True)
with droite.container(key="carte_couleurs", height="stretch"):
    ui.titre("Couleurs dominantes", "Largeur = place dans l'image transformée.")

    def encre(code: str) -> str:
        r, v, b = (int(code[i:i + 2], 16) for i in (1, 3, 5))
        return "#111" if 0.299 * r + 0.587 * v + 0.114 * b > 140 else "#fff"

    blocs = "".join(
        f'<div style="flex:{part:.3f};background:{code};color:{encre(code)}">{code}<br>{part * 100:.0f} %</div>'
        for code, part in im.couleurs_dominantes(resultat)
    )
    st.html(f'<div class="nuancier">{blocs}</div>')
