"""Chaque page doit s'afficher sans erreur."""

import pytest
from streamlit.testing.v1 import AppTest


@pytest.mark.parametrize("page", ["accueil", "donnees", "texte", "images", "dossiers"])
def test_page(page):
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.switch_page(f"vues/{page}.py").run()
    assert not app.exception
    assert not app.error


def test_recherche_accueil():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.text_input[0].set_value("tache").run()
    assert not app.exception


def test_tous_les_avis():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.switch_page("vues/texte.py").run()
    app.segmented_control[0].set_value("Tous les avis").run()
    assert not app.exception
