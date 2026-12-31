"""Graphiques Plotly au style de l'application."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from interface.composants import BLEU, ORANGE, ROSE, VERT

COULEURS = [BLEU, VERT, ROSE, ORANGE]
SENTIMENTS = {"Négatif": ROSE, "Neutre": "#b9b9b9", "Positif": VERT}
HACHURES = {"shape": "/", "size": 6, "solidity": 0.22, "fgcolor": "rgba(255,255,255,.75)", "fillmode": "overlay"}


def _mettre_en_forme(figure: go.Figure, hauteur: int, legende: bool) -> go.Figure:
    figure.update_layout(
        height=hauteur,
        margin={"l": 8, "r": 8, "t": 8, "b": 8},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Geist, sans-serif", "size": 13, "color": "#5c5c5c"},
        hoverlabel={"bgcolor": "#fff", "bordercolor": "#e3e3e3", "font": {"family": "Geist, sans-serif", "color": "#141414"}},
        separators=", ",
        bargap=0.06,
        showlegend=legende,
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0, "traceorder": "normal"},
    )
    figure.update_xaxes(gridcolor="#e6e6e6", zeroline=False, automargin=True)
    figure.update_yaxes(gridcolor="#e6e6e6", zeroline=False, automargin=True)
    return figure


def afficher(figure: go.Figure, cle: str, hauteur: int = 320, legende: bool = False) -> None:
    st.plotly_chart(_mettre_en_forme(figure, hauteur, legende), theme=None, key=cle, config={"displayModeBar": False})


def histogramme(serie: pd.Series, classes: int) -> go.Figure:
    figure = go.Figure(
        go.Histogram(
            x=serie.dropna(),
            nbinsx=classes,
            marker={"color": BLEU, "pattern": HACHURES, "cornerradius": 4},
            hovertemplate="%{x}<br>%{y} lignes<extra></extra>",
        )
    )
    figure.update_xaxes(title=str(serie.name), showgrid=False)
    figure.update_yaxes(title="Nombre de lignes")
    return figure


def boites(df: pd.DataFrame, colonne: str, groupe: str | None) -> go.Figure:
    figure = go.Figure()
    # Une seule couleur : les groupes sont déjà nommés sur l'axe.
    groupes = [("", df)] if groupe is None else list(df.dropna(subset=[groupe]).groupby(groupe))
    for nom, lignes in groupes:
        figure.add_trace(
            go.Box(
                y=lignes[colonne], name=str(nom), marker={"color": BLEU, "size": 4},
                line={"width": 2}, fillcolor="rgba(47,107,234,.18)",
            )
        )
    figure.update_xaxes(showgrid=False)
    figure.update_yaxes(title=colonne)
    return figure


def correlations(df: pd.DataFrame) -> go.Figure:
    matrice = df.corr().round(2)
    noms = [str(c) for c in matrice.columns]
    figure = go.Figure(
        go.Heatmap(
            z=matrice, x=noms, y=noms, zmin=-1, zmax=1, xgap=3, ygap=3,
            colorscale=[[0, ROSE], [0.5, "#ececec"], [1, BLEU]],
            texttemplate="%{z:.2f}", hovertemplate="%{y} / %{x} : %{z:.2f}<extra></extra>",
            colorbar={"thickness": 10, "outlinewidth": 0, "tickvals": [-1, 0, 1]},
        )
    )
    figure.update_yaxes(autorange="reversed", showgrid=False)
    figure.update_xaxes(showgrid=False)
    return figure


def barres_mots(mots: list[tuple[str, int]]) -> go.Figure:
    figure = go.Figure(
        go.Bar(
            x=[n for _, n in mots], y=[m for m, _ in mots], orientation="h",
            marker={"color": BLEU, "pattern": HACHURES, "cornerradius": 5},
            text=[n for _, n in mots], textposition="outside", cliponaxis=False,
            hovertemplate="%{y} : %{x}<extra></extra>",
        )
    )
    figure.update_yaxes(autorange="reversed", showgrid=False, type="category")
    figure.update_xaxes(visible=False)
    return figure


def sentiments_empiles(tableau: pd.DataFrame) -> go.Figure:
    """Part de chaque sentiment (colonnes) par groupe (lignes), en %."""
    figure = go.Figure()
    for nom, couleur in SENTIMENTS.items():
        if nom in tableau:
            figure.add_trace(
                go.Bar(
                    x=tableau[nom], y=tableau.index.astype(str), name=nom, orientation="h",
                    marker={"color": couleur, "pattern": HACHURES, "line": {"color": "#f8f8f8", "width": 2}},
                    hovertemplate="%{y}<br>" + nom + " : %{x:.0f} %<extra></extra>",
                )
            )
    figure.update_layout(barmode="stack")
    figure.update_xaxes(ticksuffix=" %", range=[0, 100])
    figure.update_yaxes(showgrid=False, type="category", autorange="reversed")
    return figure


def canaux_image(histo: dict) -> go.Figure:
    figure = go.Figure()
    niveaux = list(range(2, 256, 4))
    for (nom, valeurs), couleur in zip(histo.items(), (ROSE, VERT, BLEU)):
        figure.add_trace(
            go.Scatter(x=niveaux, y=valeurs, name=nom, mode="lines", line={"color": couleur, "width": 2, "shape": "hv"},
                       hovertemplate=nom + " : %{y:.1f} %<extra></extra>")
        )
    figure.update_layout(hovermode="x unified")
    figure.update_xaxes(title="Niveau (0 = sombre, 255 = clair)", showgrid=False, range=[0, 256])
    figure.update_yaxes(title="% des pixels", rangemode="tozero")
    return figure
