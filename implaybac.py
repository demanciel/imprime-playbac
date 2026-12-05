#!/usr/bin/env python3
"""Prépare un PDF pour l'impression d'une publication sur des feuilles A4.

Ce script s'utilise pour préparer un PDF en vue de son impression sur des feuilles A4 
lorsque les pages intérieures sont en double page (paysage) alors que la première et
la dernière page sont en portrait.

Les pages de couverture (première et dernière) sont conservées telles quelles.
Par défaut, chaque page intérieure est tournée et placée sur une page A4 portrait.

Avec l'option --decoupe, chaque page intérieure est séparée en deux moitiés, placées
successivement sur des pages A4 portrait sans rotation.

Ainsi, le pdf peut être imprimé correctement sur des feuilles A4, avec les pages 
intérieures adaptées au format portrait.

Le script prend en entrée un ou plusieurs fichiers PDF et produit un nouveau PDF
sans écrasement des pdf originaux.
"""

import argparse
from pathlib import Path

try:
    import pymupdf
except ImportError as error:
    raise SystemExit('Installez PyMuPDF : python -m pip install "PyMuPDF>=1.26"') from error


POINTS_PAR_MM = 72 / 25.4
A4_LARGEUR = 210 * POINTS_PAR_MM
A4_HAUTEUR = 297 * POINTS_PAR_MM


def ajouter_page_a4(sortie, page, zone, rotation):
    """Ajoute une page A4 au document de sortie avec le contenu de la page source.

    Args:
        sortie: Document PyMuPDF de sortie.
        page: Page source à ajouter.
        zone: Zone de la page source à inclure.
        rotation: Rotation à appliquer à la page source.
    """
    cible = sortie.new_page(width=A4_LARGEUR, height=A4_HAUTEUR)
    if page.get_contents():
        cible.show_pdf_page(
            cible.rect, page.parent, page.number, clip=zone, rotate=rotation
        )


def convertir(source, destination, decoupe):
    """Convertit un PDF source en un PDF adapté à l'impression A4.

    Args:
        source: Chemin vers le PDF source.
        destination: Chemin vers le PDF de sortie.
        decoupe: Booléen indiquant si les pages doivent être découpées en deux.
    """
    with pymupdf.open(source) as document, pymupdf.open() as sortie:
        if not document.is_pdf or not document.page_count:
            raise ValueError(f"PDF vide ou invalide : {source}")
        if document.needs_pass:
            raise ValueError(f"PDF protégé par mot de passe : {source}")

        for numero, page in enumerate(document):
            if numero in (0, document.page_count - 1):
                sortie.insert_pdf(document, from_page=numero, to_page=numero)
                continue

            if page.rotation:
                page.remove_rotation()

            zone = page.rect

            if not decoupe:
                ajouter_page_a4(sortie, page, zone, 90)
                continue

            milieu = (zone.x0 + zone.x1) / 2
            for gauche, droite in ((zone.x0, milieu), (milieu, zone.x1)):
                moitie = pymupdf.Rect(gauche, zone.y0, droite, zone.y1)
                ajouter_page_a4(sortie, page, moitie, 0)

        with destination.open("xb") as fichier:
            sortie.save(fichier, garbage=3, deflate=True)


def main():
    """Point d'entrée du script."""
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--rotation", action="store_true", help="doubles pages tournées de 90° à gauche, réduites en A4 portrait (défaut)"
    )
    modes.add_argument(
        "--decoupe", action="store_true",
        help="doubles pages découpées en moitié gauche puis droite, chacune en A4 portrait"
    )
    parser.add_argument("pdf", nargs="+", type=Path, help="PDF à traiter")
    parser.add_argument("-o", "--sortie", type=Path, help="nom du PDF produit (uniquement quand un seul fichier pdf en entrée)")

    args = parser.parse_args()

    if args.sortie is not None and len(args.pdf) != 1:
        parser.error("--sortie nécessite exactement un PDF en entrée")

    suffixe = "decoupe" if args.decoupe else "portrait"
    
    for source in args.pdf:
        destination = args.sortie or source.with_name(f"{source.stem}-{suffixe}.pdf")
        try:
            convertir(source, destination, args.decoupe)
        except FileExistsError:
            parser.exit(1, f"Sortie déjà existante, aucun écrasement : {destination}\n")
        except (OSError, RuntimeError, ValueError) as error:
            parser.exit(1, f"Erreur pour {source} : {error}\n")
        print(destination)


if __name__ == "__main__":
    main()