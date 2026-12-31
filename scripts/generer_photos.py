"""Crée les photos fictives des vêtements retournés (donnees/photos/).

Chaque image est dessinée par le code : un fond (bois, lin ou carrelage), un
vêtement à la matière tissée, puis un défaut éventuel (tache, trou, accroc).
Des métadonnées EXIF sont ajoutées pour la page « Images ».

Usage : python scripts/generer_photos.py
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

DOSSIER = Path(__file__).resolve().parent.parent / "donnees" / "photos"
LARGEUR, HAUTEUR = 900, 1100

TEINTES = {
    "bleu": (62, 92, 150),
    "écru": (222, 211, 188),
    "noir": (48, 48, 54),
    "vert": (84, 120, 92),
    "rose": (214, 142, 160),
    "terracotta": (186, 98, 70),
}
CATEGORIES = ["T-shirt", "Pull", "Robe", "Pantalon", "Jupe", "Veste"]

# Contours de la moitié droite du vêtement, x = distance à l'axe central.
CONTOURS = {
    "T-shirt": [(70, 215), (150, 235), (300, 340), (235, 445), (180, 405), (185, 860), (0, 872)],
    "Pull": [(70, 215), (150, 235), (245, 330), (330, 800), (248, 822), (182, 470), (188, 850), (0, 860)],
    "Robe": [(60, 170), (120, 175), (150, 330), (110, 480), (175, 720), (260, 950), (0, 985)],
    "Pantalon": [(135, 170), (150, 260), (175, 480), (185, 960), (72, 966), (40, 560), (0, 430)],
    "Jupe": [(120, 280), (135, 330), (205, 600), (275, 860), (0, 895)],
    "Veste": [(75, 200), (165, 225), (262, 330), (335, 790), (245, 815), (196, 470), (200, 800), (0, 805)],
}
CREUX = {"T-shirt": 275, "Pull": 250, "Robe": 280, "Pantalon": 170, "Jupe": 280, "Veste": 250}


@dataclass(frozen=True)
class Photo:
    """Description d'une photo à générer."""

    numero: int
    categorie: str
    couleur: str
    defaut: str

    @property
    def fichier(self) -> str:
        return f"photo_{self.numero:02d}_{self.categorie.lower()}_{self.defaut}.jpg"


def liste_photos() -> list[Photo]:
    """36 photos : chaque vêtement en six couleurs, avec ou sans défaut."""
    defauts = ["tache", "aucun", "trou", "aucun", "accroc", "tache"]
    return [
        Photo(i + 1, categorie, couleur, defauts[(i + i // 6) % 6])
        for i, (categorie, couleur) in enumerate(product(CATEGORIES, TEINTES))
    ]


def bruit_doux(alea: np.random.Generator, grain: int) -> np.ndarray:
    """Bruit lissé entre -1 et 1 : plis du tissu, veines du bois..."""
    petit = alea.integers(0, 255, (HAUTEUR // grain + 2, LARGEUR // grain + 2), dtype=np.uint8)
    grand = Image.fromarray(petit).resize((LARGEUR, HAUTEUR), Image.Resampling.BICUBIC)
    return np.asarray(grand, dtype=float) / 127.5 - 1


def en_image(tableau: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(tableau, 0, 255).astype(np.uint8))


def dessiner_fond(alea: np.random.Generator, genre: int) -> Image.Image:
    y, x = np.mgrid[0:HAUTEUR, 0:LARGEUR]
    if genre == 0:  # parquet clair
        base = np.full((HAUTEUR, LARGEUR, 3), (196, 164, 128), float)
        veines = np.sin(x / 9 + bruit_doux(alea, 160) * 9) * 5 + bruit_doux(alea, 60) * 5
        lames = (x // 180) % 2 * 9
        base += (veines + lames)[..., None]
        base[(x % 180) < 3] -= 50
    elif genre == 1:  # drap en lin
        base = np.full((HAUTEUR, LARGEUR, 3), (226, 222, 214), float)
        base += (bruit_doux(alea, 170) * 11 + ((x + y) % 4 - 1.5) * 2)[..., None]
    else:  # carrelage gris
        base = np.full((HAUTEUR, LARGEUR, 3), (176, 180, 184), float)
        base += (bruit_doux(alea, 90) * 7)[..., None]
        base[((x % 300) < 5) | ((y % 300) < 5)] -= 34
    return en_image(base + alea.normal(0, 3, (HAUTEUR, LARGEUR, 1)))


def masque_vetement(categorie: str) -> Image.Image:
    centre = LARGEUR // 2
    droite = CONTOURS[categorie]
    points = [(centre + x, y) for x, y in droite] + [(centre - x, y) for x, y in reversed(droite)]
    masque = Image.new("L", (LARGEUR, HAUTEUR), 0)
    dessin = ImageDraw.Draw(masque)
    dessin.polygon(points, fill=255)
    rayon, haut = droite[0][0], droite[0][1]
    if categorie != "Pantalon":
        creux = CREUX[categorie] - haut
        if creux > 0:
            dessin.ellipse((centre - rayon, haut - creux, centre + rayon, haut + creux), fill=0)
    # Flou + seuil : arrondit les angles du polygone.
    return masque.filter(ImageFilter.GaussianBlur(9)).point(lambda v: min(255, max(0, (v - 118) * 18)))


def dessiner_details(image: Image.Image, categorie: str, fonce: tuple, clair: tuple) -> None:
    """Coutures, boutons, plis."""
    d = ImageDraw.Draw(image)
    c = LARGEUR // 2
    if categorie in ("T-shirt", "Pull", "Robe", "Veste"):
        r, haut = CONTOURS[categorie][0]
        creux = max(CREUX[categorie] - haut, 25)
        d.arc((c - r - 14, haut - creux - 14, c + r + 14, haut + creux + 14), 5, 175, fill=fonce, width=4)
    if categorie == "T-shirt":
        for s in (-1, 1):
            d.line([(c + s * 172, 250), (c + s * 180, 405)], fill=fonce, width=3)
        d.line([(c - 184, 838), (c + 184, 838)], fill=fonce, width=2)
    elif categorie == "Pull":
        for x in range(-184, 188, 9):
            d.line([(c + x, 805), (c + x, 852)], fill=fonce, width=2)
        d.line([(c - 186, 802), (c + 186, 802)], fill=fonce, width=3)
        for s in (-1, 1):
            d.line([(c + s * 246, 775), (c + s * 326, 755)], fill=fonce, width=3)
            d.line([(c + s * 160, 245), (c + s * 183, 470)], fill=fonce, width=3)
    elif categorie == "Robe":
        d.line([(c - 111, 480), (c + 111, 480)], fill=fonce, width=6)
        for x in (-80, -35, 12, 60, 95):
            d.line([(c + x, 490), (c + x * 2.1, 950)], fill=fonce, width=3)
    elif categorie == "Pantalon":
        d.line([(c - 140, 212), (c + 140, 212)], fill=fonce, width=4)
        d.line([(c, 212), (c, 430)], fill=fonce, width=3)
        d.ellipse((c - 9, 183, c + 9, 201), fill=clair, outline=fonce)
        for s in (-1, 1):
            d.arc((c + s * 145 - 75, 170, c + s * 145 + 75, 310), 0 if s < 0 else 90, 90 if s < 0 else 180,
                  fill=fonce, width=3)
            d.line([(c + s * 110, 330), (c + s * 128, 955)], fill=fonce, width=2)
    elif categorie == "Jupe":
        d.line([(c - 128, 318), (c + 128, 318)], fill=fonce, width=5)
        for x in range(-108, 120, 24):
            d.line([(c + x, 322), (c + x * 2.1, 885)], fill=fonce, width=3)
    elif categorie == "Veste":
        d.line([(c, 255), (c, 803)], fill=fonce, width=5)
        for y in range(300, 800, 82):
            d.ellipse((c + 12, y, c + 30, y + 18), fill=clair, outline=fonce, width=2)
        for s in (-1, 1):
            g, dr = sorted((c + s * 62, c + s * 158))
            d.rounded_rectangle((g, 390, dr, 490), 8, outline=fonce, width=3)
            d.line([(g, 420), (dr, 420)], fill=fonce, width=3)
            d.line([(c + s * 175, 240), (c + s * 198, 470)], fill=fonce, width=3)


def ajouter_defaut(image: Image.Image, fond: Image.Image, defaut: str, alea: np.random.Generator) -> Image.Image:
    if defaut == "aucun":
        return image
    x, y = LARGEUR // 2 + int(alea.choice([-105, 105])), int(alea.integers(570, 680))
    masque = Image.new("L", image.size, 0)
    d = ImageDraw.Draw(masque)
    if defaut == "tache":
        for _ in range(16):
            dx, dy = alea.normal(0, 24, 2)
            r = int(alea.integers(12, 36))
            d.ellipse((x + dx - r, y + dy - r, x + dx + r, y + dy + r), fill=200)
        masque = masque.filter(ImageFilter.GaussianBlur(5))
        return Image.composite(Image.new("RGB", image.size, (92, 52, 28)), image, masque)
    if defaut == "trou":
        angles = np.linspace(0, 2 * np.pi, 22, endpoint=False)
        rayons = alea.uniform(24, 40, 22)
        d.polygon([(x + r * np.cos(a), y + r * np.sin(a)) for a, r in zip(angles, rayons)], fill=255)
    else:  # accroc : déchirure en zigzag
        gauche = [(x - 12 + int(alea.integers(-9, 9)), y - 110 + 22 * i) for i in range(11)]
        droite = [(x + 14 + int(alea.integers(-9, 9)), y + 110 - 22 * i) for i in range(11)]
        d.polygon([(x, y - 130), *gauche, (x, y + 130), *droite], fill=255)
    bord = ImageChops.subtract(masque.filter(ImageFilter.MaxFilter(9)), masque)
    image = Image.composite(Image.new("RGB", image.size, (236, 230, 220)), image, bord.point(lambda v: v * 0.55))
    return Image.composite(fond.point(lambda v: int(v * 0.45)), image, masque)


def generer(photo: Photo) -> Image.Image:
    alea = np.random.default_rng(photo.numero)
    fond = dessiner_fond(alea, photo.numero % 3)
    masque = masque_vetement(photo.categorie)

    # Ombre portée sous le vêtement.
    ombre = ImageChops.offset(masque, 14, 20).filter(ImageFilter.GaussianBlur(20)).point(lambda v: int(v * 0.5))
    image = Image.composite(Image.new("RGB", fond.size, (30, 26, 24)), fond, ombre)

    # Tissu : couleur + trame + plis + volume sur les bords.
    y, x = np.mgrid[0:HAUTEUR, 0:LARGEUR]
    teinte = np.array(TEINTES[photo.couleur], float)
    pas = 7 if photo.categorie == "Pull" else 3
    trame = np.sin(x * 2 * np.pi / pas) * 4 + np.sin(y * 2 * np.pi / pas) * 4
    plis = bruit_doux(alea, 130) * 15 + bruit_doux(alea, 45) * 5
    volume = (np.asarray(masque.filter(ImageFilter.GaussianBlur(24)), float) / 255 - 0.85) * 46
    tissu = en_image(teinte + (trame + plis + volume + alea.normal(0, 3, (HAUTEUR, LARGEUR)))[..., None])
    fonce = tuple(int(v * 0.68) for v in teinte)
    clair = tuple(min(255, int(v * 1.2 + 40)) for v in teinte)
    dessiner_details(tissu, photo.categorie, fonce, clair)
    image.paste(tissu, (0, 0), masque)
    # Le défaut reste dans le vêtement, il ne déborde pas sur le fond.
    image = Image.composite(ajouter_defaut(image, fond, photo.defaut, alea), image, masque)

    # Rendu « photo de téléphone » : légère rotation, lumière de côté, flou fin.
    image = image.rotate(float(alea.uniform(-4, 4)), Image.Resampling.BICUBIC, expand=False)
    marge = 45
    image = image.crop((marge, marge, LARGEUR - marge, HAUTEUR - marge)).resize((LARGEUR, HAUTEUR))
    lumiere = 1.08 - 0.22 * (x / LARGEUR * 0.6 + y / HAUTEUR * 0.4)
    return en_image(np.asarray(image, float) * lumiere[..., None]).filter(ImageFilter.GaussianBlur(0.7))


def main() -> None:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    for photo in liste_photos():
        exif = Image.Exif()
        exif[0x010E] = f"{photo.categorie} {photo.couleur} - image fictive"  # ImageDescription
        exif[0x0131] = "generer_photos.py"  # Software
        exif[0x0132] = f"2026:{(photo.numero % 12) + 1:02d}:{(photo.numero % 27) + 1:02d} 10:{photo.numero:02d}:00"
        exif[0x0112] = 1  # Orientation
        generer(photo).save(DOSSIER / photo.fichier, quality=84, exif=exif, dpi=(72, 72))
    print(f"{len(liste_photos())} photos écrites dans {DOSSIER}")


if __name__ == "__main__":
    main()
