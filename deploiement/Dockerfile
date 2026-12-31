# Hemji, le site et son meneur intégré. Construire depuis la racine du dépôt :
#   docker build -f deploiement/Dockerfile -t hemji:local .
# Les parties et les comptes vivent dans des volumes : /app/donnees, /app/secrets, /app/comptes.
FROM python:3.12-slim

RUN useradd --create-home --uid 1000 hemji
WORKDIR /app
# Le code reste à root, en lecture seule pour le service ; il n'écrit que les parties et les comptes.
COPY . /app
RUN mkdir -p donnees secrets comptes site/vendor \
 && chown hemji:hemji donnees secrets comptes site/vendor && chmod 700 secrets comptes
USER hemji
# hardness et Python pour le navigateur, vérifiés par leur empreinte (28 Mo).
RUN python3 site/preparer.py

ENV PYTHONUNBUFFERED=1 HEMJI_PROXY=1
VOLUME ["/app/donnees", "/app/secrets", "/app/comptes"]
EXPOSE 8765
# Au démarrage, contrôle toutes les 2 s : un proxy comme Traefik n'envoie personne avant le premier réussi.
HEALTHCHECK --interval=1m --timeout=5s --start-period=1m --start-interval=2s CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/logo.svg', timeout=4)"
# Écouter au-delà du conteneur demande au moins un compte : voir deploiement/LISEZMOI.md.
CMD ["python3", "site/serveur.py", "--hote", "0.0.0.0", "--port", "8765"]
