"""Appel au générateur d'images, commun aux portraits et aux lieux."""
import subprocess
import sys
import tempfile
from pathlib import Path

from commun import Erreur, ecrire_json

GENERATEUR = Path.home() / ".claude/skills/cf-image-bridge/scripts/generate.py"


def generer(jeu, style, description):
    """Renvoie (extension, octets). `style` est une clé du manifeste du jeu.

    L'appel dure plusieurs secondes : relire la fiche ensuite, avant d'y noter l'image,
    pour ne pas effacer ce qui a changé entre-temps.
    """
    if not jeu.manifeste.get(style):
        raise Erreur(f"Le jeu ne définit pas « {style} » dans jeu.json.")
    if not GENERATEUR.exists():
        raise Erreur(f"Générateur d'images introuvable : {GENERATEUR}")
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([sys.executable, "-I", str(GENERATEUR), "--out", f"{tmp}/image",
                            f"{description.strip().rstrip('.')}. {jeu.manifeste[style]}"],
                           capture_output=True, text=True)
        images = [x for x in Path(tmp).iterdir() if x.suffix in (".jpg", ".jpeg", ".png", ".webp")]
        if r.returncode or not images:
            raise Erreur("Image non créée : " + (r.stderr.strip() or r.stdout.strip()))
        return images[0].suffix, images[0].read_bytes()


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
