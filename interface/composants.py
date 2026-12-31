"""Éléments visuels partagés : en-tête, cartes, graphiques SVG de l'accueil."""

from __future__ import annotations

from html import escape
from pathlib import Path

import streamlit as st

from coeur import donnees

BLEU, VERT, ROSE, ORANGE = "#2f6bea", "#3c9a3a", "#dd4488", "#d9821f"
STYLE = Path(__file__).with_name("style.css")

# st.html retire les balises <svg>. Ce petit composant les affiche telles quelles.
_dessin = st.components.v2.component(
    "dessin",
    html="<div></div>",
    js="export default ({ data, parentElement }) => { parentElement.querySelector('div').innerHTML = data; }",
    isolate_styles=False,
)


def dessiner(html: str, cle: str) -> None:
    """Affiche du HTML avec du SVG. Tout texte venant des données doit déjà être échappé."""
    _dessin(data=html, key=cle)


def nombre(valeur: float, decimales: int = 0) -> str:
    """Écriture française : 12 345,6."""
    return f"{valeur:,.{decimales}f}".replace(",", "\u202f").replace(".", ",")


@st.cache_data(show_spinner=False)
def base_retours():
    return donnees.charger_base()


def afficher_entete(pages: dict[str, st.Page], active: st.Page) -> None:
    """Charge le style puis affiche le logo et le menu."""
    st.html(f"<style>{STYLE.read_text(encoding='utf-8')}</style>")
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key="entete"):
        st.html('<div class="marque"><i></i>ourlet</div>', width="content")
        with st.container(horizontal=True, gap="small", width="content", key="nav"):
            for nom, page in pages.items():
                if page.title == active.title:
                    with st.container(width="content", key="nav_active"):
                        st.page_link(page, label=nom)
                else:
                    st.page_link(page, label=nom)
        with st.popover("À propos", icon=":material/info:", width="content"):
            st.markdown(
                "**ourlet** est une boutique de mode fictive. Les 1 200 retours, les avis et les photos "
                "ont été créés par les scripts du dossier `scripts/`. Aucun vrai client."
            )


def titre(texte: str, note: str = "") -> None:
    sous_titre = f'<div class="note">{escape(note)}</div>' if note else ""
    st.html(f'<div class="titre">{escape(texte)}</div>{sous_titre}')


def carte_chiffre(cle: str, nom: str, valeur: str, note: str = "") -> None:
    with st.container(key=f"carte_{cle}"):
        st.html(
            f'<div class="note">{escape(nom)}</div><div class="grand" style="margin:10px 0 8px">{escape(valeur)}</div>'
            f'<div class="note">{escape(note)}</div>'
        )


def pilule_evolution(variation: float | None, hausse_positive: bool = True) -> str:
    """Pastille « ▲ 15 % ». La couleur dit si c'est une bonne nouvelle."""
    if variation is None:
        return ""
    bon = (variation >= 0) == hausse_positive
    fleche = "▲" if variation >= 0 else "▼"
    return (
        f'<span class="pilule"><i style="font-style:normal;font-size:11px;color:{VERT if bon else ROSE}">{fleche}</i>'
        f"{nombre(abs(variation))} %</span>"
    )


def _remplissage(part: float, couleur: str) -> str:
    return f'<i style="--c:{couleur};width:{min(1, part) * 100:.1f}%"></i>' if part > 0 else ""


def jauges(lignes: list[tuple[str, str, float, str]]) -> str:
    """Barres hachurées : (nom, valeur affichée, part entre 0 et 1, couleur)."""
    return "".join(
        f'<div class="jauge"><div><span>{escape(nom)}</span><b>{escape(valeur)}</b></div>'
        f'<div class="piste">{_remplissage(part, couleur)}</div></div>'
        for nom, valeur, part, couleur in lignes
    )


def fiche(lignes: dict[str, str]) -> str:
    corps = "".join(f"<tr><td>{escape(k)}</td><td>{escape(str(v))}</td></tr>" for k, v in lignes.items())
    return f'<table class="fiche">{corps}</table>'


# --- Graphiques dessinés en SVG --------------------------------------------------


def _graduation(maxi: float, nb: int = 4) -> list[int]:
    """Graduations rondes de 0 jusqu'au-dessus du maximum."""
    for pas in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000):
        if pas * nb >= maxi:
            break
    return list(range(0, int(maxi) + pas, pas))


def entonnoir(etapes: list[tuple[str, int]]) -> str:
    """Barres hachurées reliées par des rampes. Le survol change l'étape mise en avant."""
    if not etapes or etapes[0][1] == 0:
        return '<p class="note">Aucun retour sur cette période.</p>'
    x0, col, larg, base, haut = 62, 184, 160, 330, 92
    graduations = _graduation(etapes[0][1])
    echelle = (base - haut) / graduations[-1]
    y = [base - n * echelle for _, n in etapes]
    actif = 2  # étape mise en avant sans survol

    fond, barres, bulles, zones, regles = [], [], [], [], []
    for i, (nom, n) in enumerate(etapes):
        x = x0 + i * col
        fond.append(
            f'<rect class="lum e{i}" x="{x}" y="6" width="{col}" height="{base - 6}" fill="url(#ent-lum)"/>'
            f'<line x1="{x}" y1="6" x2="{x}" y2="{base}" stroke="#dcdcdc"/>'
            f'<text class="nom e{i}" x="{x + 13}" y="27" font-size="14">{escape(nom)}</text>'
            f'<text class="val e{i}" x="{x + 13}" y="60" font-size="28" letter-spacing="-1">{nombre(n)}</text>'
        )
        if i + 1 < len(etapes):
            barres.append(
                f'<polygon points="{x + larg},{y[i]} {x + col},{y[i + 1]} {x + col},{base} {x + larg},{base}" fill="url(#ent-rampe)"/>'
            )
        # Une barre = un dégradé plein + des hachures blanches, plus un dégradé vif quand elle est active.
        forme = f'x="{x}" y="{y[i]:.1f}" width="{larg}" height="{base - y[i]:.1f}"'
        barres.append(
            f'<rect {forme} fill="url(#ent-bleu)"/><rect {forme} fill="url(#ent-trame)"/>'
            f'<rect class="plein e{i}" {forme} fill="url(#ent-plein)"/>'
            f'<rect x="{x + larg / 2 - 14}" y="{y[i] - 13:.1f}" width="28" height="6" rx="3" fill="#8db4f7"/>'
        )
        part_total = n / etapes[0][1] * 100
        if i == 0:
            texte = f'<tspan font-weight="600">{nombre(n)}</tspan> retours au départ'
        else:
            passage = n / etapes[i - 1][1] * 100 if etapes[i - 1][1] else 0
            texte = (
                f'<tspan font-weight="600">{nombre(n)}</tspan> retours | Passage : '
                f'<tspan font-weight="600">{passage:.0f} %</tspan> | Du total : <tspan font-weight="600">{part_total:.0f} %</tspan>'
            )
        l_bulle = 190 if i == 0 else 330
        bx = min(max(x + larg / 2 - l_bulle / 2, 4), x0 + col * len(etapes) - l_bulle)
        by = min(y[i] + 14, base - 66)
        bulles.append(
            f'<g class="bulle e{i}"><rect x="{bx}" y="{by:.1f}" width="{l_bulle}" height="36" rx="14" fill="#f3f7fe" stroke="#fff" '
            f'stroke-width="1.5" filter="url(#ent-ombre)"/><text x="{bx + l_bulle / 2}" y="{by + 23:.1f}" font-size="13.5" '
            f'text-anchor="middle" fill="#333">{texte}</text></g>'
        )
        zones.append(f'<rect class="z{i}" x="{x}" y="6" width="{col}" height="{base - 6}" fill="transparent"/>')
        regles.append(
            f".ent:has(.z{i}:hover) .e{i}{{--v:1}} .ent:has(.z{i}:hover) .e{actif}:not(.e{i}){{--v:0}}"
        )
    axe = "".join(
        f'<text x="0" y="{base - g * echelle + 5:.1f}" font-size="13" fill="#666">{nombre(g)}</text>' for g in graduations[1:]
    )
    fin = x0 + col * len(etapes)
    description = ", ".join(f"{nom} {n}" for nom, n in etapes)
    return f"""<style>
.ent .e{actif}{{--v:1}} {" ".join(regles)}
.ent .lum,.ent .plein,.ent .bulle{{opacity:var(--v,0);transition:opacity .18s}} .ent .bulle{{pointer-events:none}}
.ent .nom,.ent .val{{fill:color-mix(in srgb,#111 calc(var(--v,0)*100%),#8b8b8b)}}
</style><div class="graphe"><svg class="ent large" viewBox="0 0 {fin + 4} {base + 16}" role="img" aria-label="Parcours : {escape(description)}">
<defs>
<linearGradient id="ent-bleu" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#2548d8"/><stop offset=".45" stop-color="#4b86f0"/><stop offset="1" stop-color="#d5e3f8"/></linearGradient>
<linearGradient id="ent-plein" x1="0" y1="1" x2="1" y2="0"><stop stop-color="#3f8cff"/><stop offset=".5" stop-color="#2a4fe2"/><stop offset="1" stop-color="#1d10a8"/></linearGradient>
<linearGradient id="ent-rampe" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#7f9df0"/><stop offset="1" stop-color="#e9effb"/></linearGradient>
<linearGradient id="ent-lum" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#cfe6fa" stop-opacity="0"/><stop offset="1" stop-color="#a9d2f5"/></linearGradient>
<pattern id="ent-trame" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="2.2" height="8" fill="#fff" fill-opacity=".85"/></pattern>
<filter id="ent-ombre" x="-10%" y="-30%" width="120%" height="190%"><feDropShadow dx="0" dy="5" stdDeviation="5" flood-color="#17357a" flood-opacity=".25"/></filter>
</defs>
{axe}{"".join(fond)}<line x1="{fin}" y1="6" x2="{fin}" y2="{base}" stroke="#dcdcdc"/>{"".join(barres)}{"".join(bulles)}{"".join(zones)}
</svg></div>"""


def escalier(points: list[tuple[str, int]]) -> str:
    """Ligne rose en marches, avec une trame verticale. Le survol donne la valeur."""
    if not points:
        return '<p class="note">Aucun retour sur cette période.</p>'
    larg, base, haut = 330, 345, 56
    pas = larg / len(points)
    maxi = max(v for _, v in points) or 1
    y = [base - v / maxi * (base - haut) for _, v in points]
    trace = f"M0 {y[0]:.1f}" + "".join(
        f" H{(i + 1) * pas:.1f}" + (f" V{y[i + 1]:.1f}" if i + 1 < len(points) else "") for i in range(len(points))
    )
    pic = max(range(len(points)), key=lambda i: points[i][1])
    zones, bulles, regles = [], [], []
    for i, (nom, v) in enumerate(points):
        cx = (i + 0.5) * pas
        texte = f"{nom} : {nombre(v)}"
        lb = len(texte) * 7.4 + 22
        bx = min(max(cx - lb / 2, 0), larg - lb)
        zones.append(f'<rect class="z{i}" x="{i * pas:.1f}" y="0" width="{pas:.1f}" height="{base}" fill="transparent"/>')
        bulles.append(
            f'<g class="b b{i}"><circle cx="{cx:.1f}" cy="{y[i]:.1f}" r="5.5" fill="{ROSE}" stroke="#fff" stroke-width="2.5"/>'
            f'<rect x="{bx:.1f}" y="{y[i] - 46:.1f}" width="{lb:.0f}" height="30" rx="11" fill="#fff" filter="url(#esc-ombre)"/>'
            f'<text x="{bx + lb / 2:.1f}" y="{y[i] - 26:.1f}" font-size="13.5" font-weight="500" text-anchor="middle">{escape(texte)}</text></g>'
        )
        regles.append(f".esc:has(.z{i}:hover) .b{{opacity:0}} .esc:has(.z{i}:hover) .b{i}{{opacity:1}}")
    # Au plus six étiquettes sous l'axe, pour qu'elles ne se touchent pas.
    saut = -(-len(points) // 6) if len(points) > 6 else 1
    axe = "".join(
        f'<text x="{i * pas:.1f}" y="{base + 24}" font-size="12.5" fill="#666">{escape(points[i][0])}</text>'
        for i in range(0, len(points), saut)
        if i * pas < larg - 34
    )
    return f"""<style>.esc .b{{opacity:0;pointer-events:none}} .esc .b{pic}{{opacity:1}} {" ".join(regles)}</style>
<div class="graphe"><svg class="esc" viewBox="-4 0 {larg + 8} {base + 32}" role="img" aria-label="Retours par période, maximum {points[pic][1]} ({escape(points[pic][0])})">
<defs><pattern id="esc-trame" width="9" height="9" patternUnits="userSpaceOnUse"><rect width="4.5" height="9" fill="{ROSE}" fill-opacity=".2"/></pattern>
<linearGradient id="esc-fondu" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity=".25"/></linearGradient>
<mask id="esc-masque"><rect width="{larg}" height="{base}" fill="url(#esc-fondu)"/></mask>
<filter id="esc-ombre" x="-20%" y="-40%" width="140%" height="210%"><feDropShadow dx="0" dy="4" stdDeviation="4" flood-color="#7a1744" flood-opacity=".22"/></filter></defs>
<path d="{trace} V{base} H0 Z" fill="url(#esc-trame)" mask="url(#esc-masque)"/><line x1="0" y1="{base}" x2="{larg}" y2="{base}" stroke="#cfcfcf"/>
<path d="{trace}" fill="none" stroke="{ROSE}" stroke-width="3"/>{axe}{"".join(bulles)}{"".join(zones)}</svg></div>"""


def nuage_points(noms: list[str], valeurs: list[int], couleur: str, prefixe: str) -> str:
    """Petites colonnes de points, deux par rangée. La plus haute colonne est pleine."""
    maxi = max(valeurs) or 1
    pic = valeurs.index(max(valeurs))
    pas, base = 34, 104
    dessins = []
    for i, (nom, v) in enumerate(zip(noms, valeurs)):
        nb = max(1, round(v / maxi * 8)) if v else 0
        ronds = "".join(
            f'<rect x="{i * pas + (k % 2) * 14}" y="{base - 12 - (k // 2) * 14}" width="12" height="12" rx="4.5"/>' for k in range(nb)
        )
        dessins.append(
            f'<g fill="{couleur}" fill-opacity="{1 if i == pic else 0.42}"><title>{escape(nom)} : {nombre(v)}</title>{ronds}'
            f'<rect x="{i * pas}" y="44" width="26" height="60" fill-opacity="0"/></g>'
            f'<text x="{i * pas + 13}" y="{base + 17}" font-size="11.5" fill="#777" text-anchor="middle">{escape(nom)}</text>'
        )
    texte = f"{prefixe} : {noms[pic]}"
    lb = len(texte) * 7 + 22
    bx = max(-20, min(pic * pas + 13 - lb / 2, len(noms) * pas - lb + 12))
    return (
        f'<svg viewBox="-4 0 {len(noms) * pas} {base + 22}" style="max-width:{len(noms) * pas}px" font-family="Geist, sans-serif" role="img" aria-label="{escape(texte)}">{"".join(dessins)}'
        f'<rect x="{bx}" y="4" width="{lb}" height="30" rx="11" fill="#fff" style="filter:drop-shadow(0 4px 5px rgba(0,0,0,.16))"/>'
        f'<text x="{bx + lb / 2}" y="24" font-size="13" text-anchor="middle" fill="#777">{escape(prefixe)} : '
        f'<tspan fill="#141414" font-weight="500">{escape(noms[pic])}</tspan></text></svg>'
    )


def carte_points(valeur: str, graphe: str, ecart: str) -> str:
    return (
        f'<div class="points"><div class="grand">{valeur}</div>{graphe}'
        f'<div class="ref">vs l\'autre période<b>{ecart}</b></div></div>'
    )


def carte_constats(constats: list[tuple[str, str, str]]) -> str:
    """Carte à dégradé qui fait défiler trois constats : (chiffre, phrase, détail)."""
    vues = "".join(
        f'<div class="vue n{i}"><b>{escape(c)}</b><strong>{escape(p)}</strong><p>{escape(d)}</p></div>'
        for i, (c, p, d) in enumerate(constats, start=1)
    )
    barres = "".join(f'<i class="n{i}"></i>' for i in range(1, len(constats) + 1))
    return f"""<div class="constat">
<div class="verre" style="width:230px;height:300px;right:-70px;top:-150px"></div>
<div class="verre" style="width:150px;height:260px;right:85px;top:-190px;opacity:.6"></div>
<div class="grain"></div>
<div class="etiq">À retenir</div>{vues}<div class="barres">{barres}</div></div>"""
