"""Appel au générateur d'images, commun aux portraits et aux lieux."""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

from commun import Erreur, ecrire_json

class SansGenerateur(Erreur):
    """Aucun générateur d'images n'est installé sur cet ordinateur."""


# Script qui reçoit --out CHEMIN et la description de l'image, et écrit CHEMIN.jpg, .png ou .webp.
GENERATEUR = Path(os.environ.get("HEMJI_IMAGES", Path.home() / ".claude/skills/cf-image-bridge/scripts/generate.py"))


def generer(jeu, style, description):
    """Renvoie (extension, octets). `style` est une clé du manifeste du jeu.

    L'appel dure plusieurs secondes : relire la fiche ensuite, avant d'y noter l'image,
    pour ne pas effacer ce qui a changé entre-temps.
    """
    if not jeu.manifeste.get(style):
        raise Erreur(f"Le jeu ne définit pas « {style} » dans jeu.json.")
    if not GENERATEUR.exists():
        raise SansGenerateur(f"Pas de générateur d'images sur cet ordinateur ({GENERATEUR}) : "
                     "joue sans images, sans le redire au joueur à chaque fois.")
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([sys.executable, "-I", str(GENERATEUR), "--out", f"{tmp}/image",
                            f"{description.strip().rstrip('.')}. {jeu.manifeste[style]}"],
                           capture_output=True, text=True)
        images = [x for x in Path(tmp).iterdir() if x.suffix in (".jpg", ".jpeg", ".png", ".webp")]
        if r.returncode or not images:
            raise Erreur("Image non créée : " + (r.stderr.strip() or r.stdout.strip()))
        return images[0].suffix, images[0].read_bytes()


def initiales(nom):
    """« Frère Anselme » -> « FA », « Ada » -> « A »."""
    mots = re.findall(r"[^\W\d_]+", nom)
    pleins = [m for m in mots if m[0].isupper()] or mots
    if not pleins:
        return "?"
    return (pleins[0][0] + (pleins[-1][0] if len(pleins) > 1 else "")).upper()


def remplacant(jeu, nom):
    """Portrait d'attente aux couleurs du jeu, quand aucun générateur n'est installé : (extension, octets)."""
    t = {"fond": "#1b1b1b", "panneau": "#262626", "trait": "#444444", "texte": "#eeeeee", "accent": "#c8a060",
         **(jeu.manifeste.get("theme") or {})}
    c = {k: escape(str(v), {'"': "&quot;"}) for k, v in t.items()}
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="1024" height="1024">
<rect width="512" height="512" fill="{c['fond']}"/>
<circle cx="256" cy="256" r="196" fill="{c['panneau']}" stroke="{c['accent']}" stroke-width="6"/>
<circle cx="256" cy="256" r="176" fill="none" stroke="{c['trait']}" stroke-width="2"/>
<text x="256" y="256" dy="0.35em" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif"
 font-size="150" letter-spacing="6" fill="{c['texte']}">{escape(initiales(nom))}</text>
</svg>
"""
    return ".svg", svg.encode()


def attacher(chemin, fiche, cle, dossier, nom, image, description):
    """Enregistre l'image et la note dans la fiche, en remplaçant l'ancienne."""
    extension, octets = image
    ancien, fichier = fiche.get(cle), nom + extension
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / fichier).write_bytes(octets)
    if ancien and ancien != fichier:
        (dossier / ancien).unlink(missing_ok=True)
    fiche[cle] = fichier
    fiche[f"{cle}_description"] = description
    ecrire_json(chemin, fiche)
    return dossier / fichier
