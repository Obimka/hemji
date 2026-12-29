#!/usr/bin/env python3
"""Télécharge hardness et Python pour le meneur intégré au site : python3 site/preparer.py

hardness (https://github.com/Bornholm/hardness, licence MIT) fait tourner un shell et CPython dans le
navigateur du joueur, en WebAssembly : le meneur y lance les outils de outils/ sur une copie de la partie.
Les fichiers vont dans site/vendor/ (hors du dépôt), vérifiés par leur somme SHA-256.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

VERSION = "v0.14.3"
RELEASE = f"https://github.com/Bornholm/hardness/releases/download/{VERSION}/"
SOURCES = f"https://raw.githubusercontent.com/Bornholm/hardness/{VERSION}/web/"
DOSSIER = Path(__file__).resolve().parent / "vendor" / "hardness"
FICHIERS = {
    # Pages JavaScript de hardness, au commit de la version.
    "hardness.js": (SOURCES, "5490dc3669af3fcba51227344f347d058490c545200a78cee9180a1e5cfe92ad"),
    "hardness-async.js": (SOURCES, "65265356d104481613e3534c8f21b5afb7b3fc9f4f79255f9bcbf43840e58911"),
    "hardness-worker.js": (SOURCES, "bb01a417a67dff734162b16606831fecec6f5940a96b4209a5328dd6b5cde612"),
    "opfs.js": (SOURCES, "9b91e56bb3528f5eb49cdb6c7c1edbfeaa1f8b35b89979e45ba24a3bac7d66c5"),
    "stores.js": (SOURCES, "a007d82161d20af60e88f98c91c7aefab216bcb2d7d7bbe651faf536fe277ee4"),
    "remote-commands.js": (SOURCES, "768fc301927d37d558b84a2e60583551434bd4a0e82efe506b3aa6a45246427c"),
    "LICENSE": (f"https://raw.githubusercontent.com/Bornholm/hardness/{VERSION}/", None),
    # Le shell, ses outils (tar, gzip…), CPython 3.15 et sa bibliothèque standard compilée.
    "hardness.wasm": (RELEASE, "fd373cfea5b05a0c552c13abcb028edc6533cb4dff07139a96903e7527cf8f13"),
    "hardness-tools.wasm": (RELEASE, "77c40034fa84a837bfc2393f1999fa03fdc751377609c852176f2a81833f0348"),
    "python.wasm": (RELEASE, "fb224d3d07dbb606e486a4bf34a13d1b3f08cf9ebbb7bb53298104dd12271483"),
    "python-lib-compiled.tar.gz": (RELEASE, "f37ce1dc673c0e60591695474607ff3f7448683ad9262f48580b7ca76e3da974"),
    "modules-licenses.txt": (RELEASE, "a14dece1c6b17dba95b0b691c372ca7ea5c13040fb271761952167ee9b15b2d4"),
}


def somme(octets):
    return hashlib.sha256(octets).hexdigest()


def principal():
    DOSSIER.mkdir(parents=True, exist_ok=True)
    for nom, (adresse, attendue) in FICHIERS.items():
        chemin = DOSSIER / nom
        if chemin.exists() and (attendue is None or somme(chemin.read_bytes()) == attendue):
            continue
        print(f"{nom}…", flush=True)
        with urllib.request.urlopen(adresse + nom, timeout=120) as r:
            octets = r.read()
        if attendue and somme(octets) != attendue:
            sys.exit(f"{nom} : somme SHA-256 inattendue, fichier refusé.")
        chemin.write_bytes(octets)
    print(f"hardness {VERSION} prêt dans {DOSSIER}")


if __name__ == "__main__":
    principal()
