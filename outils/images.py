"""Appel au générateur d'images, commun aux portraits et aux lieux.

Deux façons de générer, dans cet ordre :
  HEMJI_IMAGES_URL    une API d'images compatible OpenAI (…/v1), avec HEMJI_IMAGES_CLE et HEMJI_IMAGES_MODELE
                      (défaut flux-2-klein-4b) : c'est ce qui sert sur un serveur hébergé ;
  HEMJI_IMAGES        un script local (défaut : celui de la compétence cf-image-bridge de Claude Code).
"""
import base64
import json
import os
import urllib.error
import urllib.request
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

from commun import Erreur, ecrire_json
from tactique import plat

class SansGenerateur(Erreur):
    """Aucun générateur d'images n'est installé sur cet ordinateur."""


# Script qui reçoit --out CHEMIN et la description de l'image, et écrit CHEMIN.jpg, .png ou .webp.
GENERATEUR = Path(os.environ.get("HEMJI_IMAGES", Path.home() / ".claude/skills/cf-image-bridge/scripts/generate.py"))


def apparence(jeu, valeurs):
    """Ce que le jeu impose de montrer dans un portrait selon la fiche (jeu.json, « portrait_selon ») : le peuple, par exemple.

    `valeurs` : celles des champs cités, dans l'ordre. Le premier est obligatoire : sans lui, le générateur dessine un humain.
    """
    regle = jeu.manifeste.get("portrait_selon")
    if not regle:
        return ""
    textes = {plat(nom): texte for noms, texte in regle["textes"].items() for nom in noms.split("|")}
    valeurs, champ = [v for v in valeurs if v], regle["champs"][0]
    inconnues = [v for v in valeurs if plat(v) not in textes]
    if not valeurs or inconnues:
        raise Erreur(f"Portrait : « {champ} » {'inconnu : ' + ', '.join(inconnues) if inconnues else 'manquant'}. "
                     f"Valeurs : {', '.join(noms.split('|')[0] for noms in regle['textes'])}.")
    return " ".join(textes[plat(v)] for v in valeurs) + " "


def generer(jeu, style, description, selon=()):
    """Renvoie (extension, octets). `style` est une clé du manifeste du jeu.

    L'appel dure plusieurs secondes : relire la fiche ensuite, avant d'y noter l'image,
    pour ne pas effacer ce qui a changé entre-temps.
    """
    if not jeu.manifeste.get(style):
        raise Erreur(f"Le jeu ne définit pas « {style} » dans jeu.json.")
    if style == "style_portrait":
        description = apparence(jeu, selon) + description
    if os.environ.get("HEMJI_IMAGE_FICHIER"):
        return image_fournie(Path(os.environ["HEMJI_IMAGE_FICHIER"]))
    if sys.platform == "wasi":
        # Meneur intégré au site : Python tourne dans le navigateur, sans réseau ni sous-processus.
        raise Erreur(f"Ici, l'image se génère d'abord avec la commande du shell `image`, puis se donne à "
                     f"cet outil : image --jeu {jeu.id} --style {style.removeprefix('style_')} "
                     f"--description \"…\" > .images/derniere, puis relance cette commande précédée de "
                     f"HEMJI_IMAGE_FICHIER=.images/derniere")
    if os.environ.get("HEMJI_IMAGES_URL"):
        return par_api(f"{description.strip().rstrip('.')}. {jeu.manifeste[style]}")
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


def par_api(invite):
    """POST {url}/images/generations (format OpenAI, réponse en b64_json) : (extension, octets)."""
    url = os.environ["HEMJI_IMAGES_URL"].rstrip("/") + "/images/generations"
    cle = os.environ.get("HEMJI_IMAGES_CLE", "")
    corps = {"model": os.environ.get("HEMJI_IMAGES_MODELE", "flux-2-klein-4b"), "prompt": invite,
             "size": "1024x1024", "response_format": "b64_json"}
    requete = urllib.request.Request(url, data=json.dumps(corps).encode(), headers={
        "Content-Type": "application/json", **({"Authorization": f"Bearer {cle}"} if cle else {}),
        # Cloudflare répond 403 (code 1010) au User-Agent par défaut de Python.
        "User-Agent": "hemji/1"})
    try:
        with urllib.request.urlopen(requete, timeout=300) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        raise Erreur(f"Image non créée : HTTP {e.code} {e.read()[:300].decode(errors='replace')}")
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise Erreur(f"Image non créée : {getattr(e, 'reason', e)}")
    try:
        item = d["data"][0]
        octets = base64.b64decode(item["b64_json"])
    except (KeyError, IndexError, TypeError, ValueError):
        raise Erreur("Image non créée : réponse sans b64_json.")
    type_ = item.get("media_type") or d.get("media_type") or ""
    extension = {"image/png": ".png", "image/webp": ".webp"}.get(type_)
    if not extension:
        extension = ".png" if octets.startswith(b"\x89PNG") else ".webp" if octets.startswith(b"RIFF") else ".jpg"
    return extension, octets


def image_fournie(chemin):
    """Image déjà générée ailleurs (meneur intégré au site : commande `image` du shell) : (extension, octets)."""
    if not chemin.is_file():
        raise Erreur(f"HEMJI_IMAGE_FICHIER : {chemin} n'existe pas.")
    octets = chemin.read_bytes()
    for debut, extension in ((b"\x89PNG", ".png"), (b"\xff\xd8", ".jpg"), (b"RIFF", ".webp")):
        if octets.startswith(debut):
            return extension, octets
    raise Erreur(f"HEMJI_IMAGE_FICHIER : {chemin} n'est pas une image (JPEG, PNG ou WebP) : "
                 + octets[:200].decode(errors="replace"))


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
    # Seulement l'ancienne image de cette fiche : une fiche copiée peut encore porter le nom de celle d'un autre.
    if ancien and ancien != fichier and Path(ancien).stem == nom:
        (dossier / ancien).unlink(missing_ok=True)
    fiche[cle] = fichier
    fiche[f"{cle}_description"] = description
    ecrire_json(chemin, fiche)
    return dossier / fichier
