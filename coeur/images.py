"""Lecture, métadonnées et transformations d'images.

Chaque transformation est une fonction enregistrée avec le décorateur
`@transformation`. Pour en ajouter une, il suffit d'écrire la fonction :
elle apparaît seule dans l'application.
"""

from __future__ import annotations

import io
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import ExifTags, Image, ImageEnhance, ImageFilter, ImageOps, UnidentifiedImageError

DOSSIER_PHOTOS = Path(__file__).resolve().parent.parent / "donnees" / "photos"
FORMATS = {"JPEG", "PNG"}
COTE_MAX = 4000


class ImageInvalide(ValueError):
    """Le fichier n'est pas une image JPG ou PNG lisible."""


@dataclass(frozen=True)
class Reglage:
    """Curseur affiché pour une transformation."""

    nom: str
    mini: float
    maxi: float
    defaut: float
    pas: float
    unite: str = ""


@dataclass(frozen=True)
class Transformation:
    nom: str
    fonction: Callable[..., Image.Image]
    reglage: Reglage | None = None

    def appliquer(self, image: Image.Image, valeur: float | None = None) -> Image.Image:
        if self.reglage is None:
            return self.fonction(image)
        return self.fonction(image, self.reglage.defaut if valeur is None else valeur)


TRANSFORMATIONS: dict[str, Transformation] = {}


def transformation(nom: str, reglage: Reglage | None = None):
    """Décorateur : ajoute la fonction à la liste des transformations."""

    def enregistrer(fonction: Callable[..., Image.Image]) -> Callable[..., Image.Image]:
        TRANSFORMATIONS[nom] = Transformation(nom, fonction, reglage)
        return fonction

    return enregistrer


@transformation("Niveaux de gris")
def gris(image: Image.Image) -> Image.Image:
    return ImageOps.grayscale(image).convert("RGB")


@transformation("Redimensionner", Reglage("Taille", 10, 200, 50, 5, " %"))
def redimensionner(image: Image.Image, pourcentage: float) -> Image.Image:
    facteur = pourcentage / 100
    taille = [min(COTE_MAX, max(1, round(cote * facteur))) for cote in image.size]
    return image.resize(tuple(taille), Image.Resampling.LANCZOS)


@transformation("Pivoter", Reglage("Angle", -180, 180, 90, 5, "°"))
def pivoter(image: Image.Image, angle: float) -> Image.Image:
    """Angle positif = sens des aiguilles d'une montre."""
    return image.rotate(-angle, Image.Resampling.BICUBIC, expand=True, fillcolor=(248, 248, 248))


@transformation("Miroir")
def miroir(image: Image.Image) -> Image.Image:
    return ImageOps.mirror(image)


@transformation("Recadrer", Reglage("Bords retirés", 1, 45, 15, 1, " %"))
def recadrer(image: Image.Image, pourcentage: float) -> Image.Image:
    largeur, hauteur = image.size
    dx, dy = int(largeur * pourcentage / 100), int(hauteur * pourcentage / 100)
    return image.crop((dx, dy, max(dx + 1, largeur - dx), max(dy + 1, hauteur - dy)))


@transformation("Luminosité", Reglage("Force", 0.2, 2.0, 1.3, 0.1, "×"))
def luminosite(image: Image.Image, force: float) -> Image.Image:
    return ImageEnhance.Brightness(image).enhance(force)


@transformation("Contraste", Reglage("Force", 0.2, 3.0, 1.5, 0.1, "×"))
def contraste(image: Image.Image, force: float) -> Image.Image:
    return ImageEnhance.Contrast(image).enhance(force)


@transformation("Flou", Reglage("Rayon", 1, 20, 5, 1, " px"))
def flou(image: Image.Image, rayon: float) -> Image.Image:
    return image.filter(ImageFilter.GaussianBlur(rayon))


@transformation("Contours")
def contours(image: Image.Image) -> Image.Image:
    """Traits foncés sur fond clair : pratique pour repérer un trou ou un accroc."""
    lisse = np.asarray(ImageOps.grayscale(image).filter(ImageFilter.GaussianBlur(2)), dtype=float)
    # Force du contour = écart avec le pixel voisin, à l'horizontale et à la verticale.
    ecart_x = np.abs(np.diff(lisse, axis=1, prepend=lisse[:, :1]))
    ecart_y = np.abs(np.diff(lisse, axis=0, prepend=lisse[:1]))
    force = np.clip((np.hypot(ecart_x, ecart_y) - 2) * 22, 0, 255)
    return Image.fromarray((255 - force).astype(np.uint8)).convert("RGB")


@transformation("Négatif")
def negatif(image: Image.Image) -> Image.Image:
    return ImageOps.invert(image)


# --- Lecture et mesures --------------------------------------------------------


def ouvrir_image(contenu: bytes) -> Image.Image:
    """Ouvre une image JPG ou PNG. Le format et l'EXIF restent accessibles."""
    try:
        image = Image.open(io.BytesIO(contenu))
        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as erreur:
        raise ImageInvalide("Ce fichier n'est pas une image lisible.") from erreur
    if image.format not in FORMATS:
        raise ImageInvalide(f"Format {image.format} non pris en charge : utilise un JPG ou un PNG.")
    return image


def preparer(image: Image.Image) -> Image.Image:
    """Remet l'image à l'endroit (EXIF) et la passe en RVB sur fond blanc."""
    droite = ImageOps.exif_transpose(image)
    if droite.mode in ("RGBA", "LA", "P", "PA"):
        rgba = droite.convert("RGBA")
        fond = Image.new("RGBA", rgba.size, "white")
        return Image.alpha_composite(fond, rgba).convert("RGB")
    return droite.convert("RGB")


def lire_metadonnees(image: Image.Image, contenu: bytes, nom: str) -> dict[str, str]:
    largeur, hauteur = image.size
    infos = {
        "Fichier": nom,
        "Format": str(image.format),
        "Dimensions": f"{largeur} × {hauteur} px",
        "Poids": f"{len(contenu) / 1024:.0f} Ko",
        "Mode couleur": image.mode,
        "Mégapixels": f"{largeur * hauteur / 1e6:.2f}".replace(".", ","),
    }
    for code, valeur in image.getexif().items():
        nom_exif = ExifTags.TAGS.get(code)
        if nom_exif and isinstance(valeur, (str, int, float)):
            infos[f"EXIF {nom_exif}"] = str(valeur).strip("\x00 ")
    return infos


def appliquer_chaine(image: Image.Image, etapes: list[tuple[str, float | None]]) -> Image.Image:
    """Applique les transformations l'une après l'autre, dans l'ordre donné."""
    for nom, valeur in etapes:
        image = TRANSFORMATIONS[nom].appliquer(image, valeur)
    return image


def histogramme(image: Image.Image) -> dict[str, np.ndarray]:
    """Part des pixels (en %) pour chaque niveau de rouge, vert et bleu, en 64 classes."""
    pixels = np.asarray(image.convert("RGB"))
    total = pixels.shape[0] * pixels.shape[1]
    return {
        canal: np.histogram(pixels[..., i], bins=64, range=(0, 256))[0] / total * 100
        for i, canal in enumerate(("Rouge", "Vert", "Bleu"))
    }


def couleurs_dominantes(image: Image.Image, nombre: int = 5) -> list[tuple[str, float]]:
    """Couleurs principales (code hexadécimal, part de l'image)."""
    petite = image.convert("RGB")
    petite.thumbnail((200, 200))
    reduite = petite.quantize(nombre, method=Image.Quantize.MEDIANCUT)
    palette = reduite.getpalette()
    total = petite.width * petite.height
    comptes = sorted(reduite.getcolors(), reverse=True)
    return [("#" + bytes(palette[i * 3:i * 3 + 3]).hex(), n / total) for n, i in comptes]


def exporter(image: Image.Image, format_: str = "PNG") -> bytes:
    tampon = io.BytesIO()
    image.save(tampon, format=format_, **({"quality": 92} if format_ == "JPEG" else {}))
    return tampon.getvalue()
