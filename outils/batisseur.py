"""Invente un grand lieu à partir d'une ligne : thème, nombre de salles, étages. Utilisé par lieu.py batir.

Un lieu « creusé » (crypte, grotte, château…) accroche ses salles l'une à l'autre, avec des couloirs et quelques boucles.
Un lieu « en couloir » (hôtel, hôpital, vaisseau…) range les siennes des deux côtés d'un couloir.
Chaque étage est un plan ordinaire (plan.py) : Hemji peut ensuite y changer les noms et les objets.
"""
import random
import unicodedata

from commun import Erreur
from plan import Grille, placer_porte

# Une salle : nom (* : une seule par étage) | sol | forme | largeur | profondeur | meubles | décors. En couloir, la profondeur est fixe.
# Un objet : texte, l, h, place (m : contre un mur, c : au centre, p : ailleurs). site/plan.js sait les dessiner (test_plan.py le vérifie).
THEMES = {
    "crypte": {"sol": "dalles", "etage": "niveau {n}", "escalier": "Escalier descendant", "retour": "Escalier montant",
               "entree": "Entrée|dalles||7-8|6-7|Statue 1 1 m;Statue 1 1 m;Torche 1 1 m;Gravats 2 1 p|", "salles": """
        Salle des tombes|dalles||8-11|7-8|Sarcophage 1 2 p;Sarcophage 1 2 p;Sarcophage 1 2 p;Sarcophage 1 2 p;Torche 1 1 m|
        *Chapelle noire|marbre|pans|9-11|8-10|Autel 3 1 m;Colonne 1 1 p;Colonne 1 1 p;Colonne 1 1 p;Brasero 1 1 m;Brasero 1 1 m|Pentacle 4 4 c
        Ossuaire|terre|irreguliere|6-8|5-7|Jarres 2 1 m;Stèle 1 1 m|Squelette 1 1 p;Squelette 1 1 p;Squelette 1 1 p
        *Scriptorium|parquet||7-9|6-7|Étagère 4 1 m;Étagère 4 1 m;Étagère 3 1 m;Table 2 1 c;Lanterne 1 1 p|
        *Citerne|eau|irreguliere|7-9|6-8|Colonne 1 1 p;Colonne 1 1 p|Passerelle 5 1 c
        *Salle d'embaumement|carrelage||6-8|6-7|Table 3 1 c;Jarres 2 1 m;Étagère 3 1 m;Chaudron 1 1 m|Sang 1 1 p
        Salle effondrée|roche|irreguliere|7-9|6-8|Rochers 3 2 p;Gravats 2 2 p;Ruines 3 2 m|Toile d'araignée 2 2 p
        *Mausolée|marbre|pans|7-9|7-8|Sarcophage 2 3 c;Statue 1 1 m;Statue 1 1 m;Torche 1 1 m|
        Caveau|dalles||5-6|5-6|Tombe 1 2 m;Tombe 1 2 m;Jarres 1 1 m|
        Réserve|dalles||5-6|4-6|Tonneaux 2 1 m;Caisses 2 2 m;Sacs 2 1 m|"""},
    "donjon": {"sol": "dalles", "etage": "niveau {n}", "escalier": "Escalier descendant", "retour": "Escalier montant",
               "entree": "Poste de garde|dalles||7-9|6-7|Table ronde 2 2 c;Râtelier d'armes 3 1 m;Torche 1 1 m;Tonneaux 1 1 m|", "salles": """
        Geôles|dalles||8-9|5-7|Cage 2 2 m;Cage 2 2 m;Cage 2 2 m;Levier 1 1 m|Sang 1 1 p
        Salle des gardes|dalles||6-8|6-7|Lit 1 2 m;Lit 1 2 m;Râtelier d'armes 3 1 m;Table ronde 2 2 c;Cheminée 2 1 m|
        *Armurerie|dalles||6-8|5-7|Râtelier d'armes 4 1 m;Râtelier d'armes 3 1 m;Armure 1 1 m;Enclume 1 1 p;Coffre 1 1 m|
        *Salle du trône|marbre||9-11|8-9|Trône 1 1 m;Colonne 1 1 p;Colonne 1 1 p;Bannière 2 1 m;Bannière 2 1 m;Brasero 1 1 p|Tapis 3 5 c
        *Trésor|marbre|pans|5-6|5-6|Coffre 1 1 m;Trésor 2 2 c;Statue 1 1 m|
        *Laboratoire|carrelage||6-8|6-7|Table d'alchimie 3 1 m;Chaudron 1 1 p;Étagère 3 1 m;Cristaux 1 1 m|
        *Bibliothèque|parquet||7-9|6-7|Étagère 4 1 m;Étagère 4 1 m;Étagère 3 1 m;Table 2 1 c;Lanterne 1 1 p|
        *Cuisine|dalles||6-8|6-7|Cheminée 2 1 m;Table 3 1 c;Chaudron 1 1 p;Tonneaux 2 1 m;Étagère 2 1 m|
        Salle à colonnes|dalles||9-11|7-9|Colonne 1 1 p;Colonne 1 1 p;Colonne 1 1 p;Colonne 1 1 p;Statue 1 1 m;Brasero 1 1 m|
        Tanière|terre|irreguliere|7-9|6-8|Rochers 2 1 m;Nid 2 2 p|Squelette 1 1 p;Toile d'araignée 2 2 p
        Salle inondée|eau||7-9|6-7|Gravats 2 1 m;Colonne 1 1 p|Passerelle 5 1 c
        Réserve|dalles||5-6|4-6|Tonneaux 2 1 m;Caisses 2 2 m;Sacs 2 1 m|"""},
    "grotte": {"sol": "roche", "forme": "irreguliere", "ambiance": "nuit", "etage": "profondeur {n}", "escalier": "Échelle de corde", "retour": "Échelle de corde",
               "entree": "Bouche de la grotte|terre|irreguliere|8-9|6-8|Rochers 2 1 m;Feu 1 1 c|Traces 2 1 p", "salles": """
        Caverne|roche|irreguliere|9-13|8-10|Stalagmites 3 2 p;Stalagmite 2 2 p;Rochers 2 2 m|
        *Salle des cristaux|roche|irreguliere|8-10|7-9|Cristaux 2 1 m;Cristaux 1 2 m;Cristaux 1 1 p;Stalagmites 2 1 p|
        *Lac souterrain|eau|irreguliere|9-12|7-9|Stalagmites 2 1 m;Barque 2 1 m|
        Nid|roche|irreguliere|7-9|7-8|Cocon 1 1 p;Cocon 1 1 p;Cocon 1 1 p|Toile d'araignée 3 3 p;Toile d'araignée 2 2 p;Squelette 1 1 p
        Champignonnière|marais|irreguliere|7-10|6-8|Rochers 2 1 m;Souche 1 1 p|Champignons 2 1 p;Champignons 2 2 p;Champignons 1 1 p
        *Faille|abime|irreguliere|7-9|6-7|Rochers 2 1 m|Passerelle 1 5 c
        *Rivière de lave|lave|irreguliere|8-10|6-7|Rochers 2 1 m|Passerelle 1 5 c
        Boyau|terre|irreguliere|5-7|4-5|Rochers 1 1 m|
        Antre|terre|irreguliere|7-9|6-8|Nid 2 2 p;Rochers 2 1 m|Squelette 1 1 p;Traces 2 1 p
        *Campement|terre|irreguliere|7-9|6-7|Tente 2 2 p;Feu 1 1 c;Tonneaux 2 1 m;Lanterne 1 1 m|"""},
    "mine": {"sol": "terre", "forme": "irreguliere", "ambiance": "nuit", "etage": "galerie {n}", "escalier": "Échelle", "retour": "Échelle",
             "entree": "Carreau de la mine|terre|irreguliere|8-9|6-8|Wagonnet 2 1 p;Caisses 2 1 m;Lanterne 1 1 m|Rails 5 1 c", "salles": """
        Front de taille|terre|irreguliere|8-11|5-6|Filon 2 2 m;Filon 2 1 m;Wagonnet 2 1 p;Étai 1 2 m;Lanterne 1 1 m|Rails 6 1 c;Pioche 1 1 p
        Salle étayée|terre|irreguliere|7-9|6-7|Étai 1 2 p;Étai 1 2 p;Lanterne 1 1 m;Caisses 2 1 m|
        *Poudrière|terre|irreguliere|5-7|5-6|Tonneaux 2 1 m;Tonneaux 2 2 p;Caisses 2 1 m|
        *Puits d'extraction|roche|irreguliere|7-9|7-8|Treuil 2 2 c;Wagonnet 2 1 p;Levier 1 1 m|
        Galerie noyée|eau|irreguliere|8-10|5-6|Étai 1 2 m;Rochers 2 1 m|Passerelle 5 1 c
        Éboulement|roche|irreguliere|7-9|6-7|Rochers 3 2 m;Gravats 2 2 p;Étai 1 2 m|
        Caverne|roche|irreguliere|9-12|7-9|Stalagmites 3 2 p;Rochers 2 2 m;Cristaux 1 2 m|
        *Campement des mineurs|terre|irreguliere|7-9|6-7|Lit 1 2 m;Lit 1 2 m;Table 2 1 c;Feu 1 1 p;Tonneaux 1 1 m|
        *Forge|dalles||6-8|6-7|Enclume 1 1 p;Cheminée 2 1 m;Râtelier 2 1 m;Caisses 2 1 m|"""},
    "egouts": {"sol": "eau", "ambiance": "inondé", "etage": "niveau {n}", "escalier": "Échelle descendante", "retour": "Échelle montante",
               "entree": "Regard d'accès|beton||6-7|6-7|Échelle 1 1 m;Tuyaux 3 1 m;Lanterne 1 1 m|Flaque 2 1 p", "salles": """
        Collecteur|eau||9-12|6-7|Tuyaux 4 1 m;Vanne 1 1 m|Passerelle 7 1 c
        *Salle des pompes|metal||7-9|6-7|Turbine 2 2 c;Tuyaux 4 1 m;Vanne 1 1 m;Tableau électrique 2 1 m|
        Bassin|eau||8-10|7-8|Colonne 1 1 p;Colonne 1 1 p;Tuyaux 3 1 m|
        Dépôt d'ordures|boue|irreguliere|7-9|6-7|Gravats 2 1 p;Caisses 2 1 m;Poubelle 1 1 m|Squelette 1 1 p
        *Refuge|beton||6-8|6-7|Lit 1 2 m;Lit 1 2 m;Feu 1 1 c;Caisses 2 1 m|Flaque 1 1 p
        *Atelier d'entretien|beton||6-8|5-6|Établi 3 1 m;Casiers 3 1 m;Étagère 2 1 m|
        Carrefour voûté|dalles|pans|7-8|7-8|Colonne 1 1 p;Colonne 1 1 p|Flaque 2 2 p
        Nid de rats|terre|irreguliere|6-8|5-7|Nid 2 2 p;Gravats 2 1 m|Squelette 1 1 p"""},
    "chateau": {"sol": "dalles", "etage": "étage {k}", "escalier": "Escalier montant", "retour": "Escalier descendant",
                "entree": "Salle d'armes|dalles||9-10|7-8|Armure 1 1 m;Armure 1 1 m;Râtelier d'armes 3 1 m;Bannière 2 1 m;Torche 1 1 m|Tapis 2 4 c", "salles": """
        *Grande salle|dalles||11-13|9-10|Table 6 2 c;Trône 1 1 m;Cheminée 3 1 m;Bannière 2 1 m;Bannière 2 1 m;Brasero 1 1 m|
        *Chapelle|marbre||7-8|9-10|Autel 3 1 m;Banc 3 1 p;Banc 3 1 p;Statue 1 1 m;Statue 1 1 m|
        *Cuisines|dalles||8-9|7-8|Cheminée 3 1 m;Table 3 1 c;Chaudron 1 1 p;Tonneaux 2 1 m;Étagère 3 1 m|
        Chambre|parquet||6-8|6-7|Lit double 2 3 m;Coffre 2 1 m;Cheminée 2 1 m;Armoire 2 1 m|Tapis 2 2 p
        *Cabinet|parquet||6-7|6-7|Bureau 3 1 c;Étagère 4 1 m;Fauteuil 1 1 p;Coffre 1 1 m|Tapis 3 3 c
        *Bibliothèque|parquet||8-9|7-8|Étagère 4 1 m;Étagère 4 1 m;Étagère 4 1 m;Table 2 1 c;Lanterne 1 1 p|
        Tour|dalles|rond|6-7|6-7|Coffre 1 1 m;Torche 1 1 c|
        Corps de garde|dalles||7-8|6-7|Lit 1 2 m;Lit 1 2 m;Table ronde 2 2 c;Râtelier d'armes 3 1 m|
        *Cour intérieure|paves||10-12|9-10|Puits 2 2 c;Arbre 2 2 p;Charrette 2 1 m;Foin 2 1 m|Fleurs 2 1 p
        Garde-manger|dalles||5-6|5-6|Tonneaux 2 2 m;Sacs 2 1 m;Jarres 1 1 m|"""},
    "bunker": {"sol": "beton", "etage": "niveau -{n}", "escalier": "Escalier descendant", "retour": "Escalier montant",
               "entree": "Sas blindé|metal|pans|7-8|6-7|Casiers 3 1 m;Portique 2 1 p;Écran 1 1 m|", "salles": """
        *Salle de commandement|metal|pans|9-11|8-9|Consoles 4 1 m;Consoles 3 1 m;Hologramme 2 2 c;Fauteuil 1 1 p|
        Dortoir|beton||8-10|6-7|Lit 1 2 m;Lit 1 2 m;Lit 1 2 m;Lit 1 2 m;Casiers 3 1 m|
        *Armurerie|beton||6-8|5-7|Râtelier d'armes 4 1 m;Casiers 3 1 m;Caisses 2 2 m;Table 2 1 c|
        *Laboratoire|carrelage|pans|8-10|7-8|Table de laboratoire 3 1 p;Table de laboratoire 3 1 m;Réfrigérateur 1 1 m;Ordinateur 1 1 m;Cuve 2 2 p|
        *Salle des machines|metal||8-10|7-8|Générateur 3 2 c;Tuyaux 4 1 m;Tableau électrique 2 1 m;Extincteur 1 1 m|
        *Réfectoire|carrelage||8-10|7-8|Table 4 1 p;Table 4 1 p;Cuisinière 2 1 m;Évier 1 1 m;Distributeur 1 1 m|
        *Infirmerie|carrelage||7-8|6-7|Lit 1 2 m;Lit 1 2 m;Brancard 2 1 p;Armoire 2 1 m;Lavabo 1 1 m|
        *Salle des serveurs|metal||7-9|6-7|Serveurs 1 3 p;Serveurs 1 3 p;Serveurs 1 3 p;Console 1 1 m|
        Cellule|beton||5-5|5-5|Lit 1 2 m;Toilettes 1 1 m|
        Entrepôt|beton||8-10|7-8|Caisses 2 2 p;Caisses 2 2 m;Conteneur 3 2 p;Tonneaux 2 1 m|"""},
    "manoir": {"couloir": "tapis", "etage": "étage {k}", "escalier": "Escalier montant", "retour": "Escalier descendant",
               "entree": "Grand hall|marbre||11-11|8-8|Statue 1 1 m;Statue 1 1 m;Plante 1 1 m;Plante 1 1 m;Commode 2 1 m;Lampe 1 1 m|Tapis 3 5 c", "palier": "Palier", "salles": """
        *Salon|parquet||9-11||Cheminée 3 1 m;Canapé 3 1 p;Fauteuil 1 1 p;Fauteuil 1 1 p;Piano 2 2 m;Plante 1 1 m|Tapis 4 3 c
        *Salle à manger|parquet||9-10||Table 5 2 c;Buffet 3 1 m;Cheminée 2 1 m;Lampe 1 1 m|
        *Cuisine|carrelage||7-8||Cuisinière 2 1 m;Évier 2 1 m;Table 3 1 c;Réfrigérateur 1 1 m;Étagère 3 1 m|
        *Bibliothèque|parquet||8-10||Étagère 4 1 m;Étagère 4 1 m;Étagère 4 1 m;Bureau 2 1 c;Fauteuil 1 1 p;Lampe 1 1 m|
        *Salle de billard|parquet||8-9||Billard 4 2 c;Comptoir 3 1 m;Fauteuil 1 1 m;Lampe 1 1 m|
        *Jardin d'hiver|dalles||7-9||Fontaine 2 2 c;Plantes 3 1 m;Plantes 2 1 m;Palmier 2 2 p;Banc 2 1 m|Fleurs 2 1 p
        *Fumoir|parquet||6-7||Fauteuil 1 1 p;Fauteuil 1 1 p;Table ronde 2 2 c;Cheminée 2 1 m|Tapis 3 3 c
        *Office|carrelage||5-6||Étagère 3 1 m;Table 2 1 c;Évier 1 1 m|
        Petit salon|parquet||6-8||Canapé 3 1 m;Table ronde 2 2 c;Lampe 1 1 m;Commode 2 1 m|Tapis 3 3 c
        Débarras|parquet||5-6||Caisses 2 2 m;Armoire 2 1 m;Malle 2 1 m|Toile d'araignée 1 1 p""", "haut": """
        Chambre|parquet||7-9||Lit double 2 3 m;Table de nuit 1 1 m;Commode 2 1 m;Armoire 2 1 m;Lampe 1 1 m;Fauteuil 1 1 p|Tapis 2 2 p
        Chambre|moquette||6-8||Lit double 2 3 m;Table de nuit 1 1 m;Armoire 2 1 m;Miroir 2 1 m|
        Salle de bains|carrelage||5-6||Baignoire 1 3 m;Toilettes 1 1 m;Lavabo 2 1 m;Douche 1 1 m|
        *Bureau|parquet||6-8||Bureau 3 1 c;Étagère 4 1 m;Fauteuil 1 1 p;Coffre-fort 1 1 m;Lampe 1 1 m|Tapis 3 3 c
        *Nursery|moquette||6-7||Lit 1 2 m;Lit 1 2 m;Coffre 2 1 m;Table ronde 2 2 c|
        *Atelier|parquet||7-8||Table 3 1 c;Étagère 3 1 m;Mannequin 1 1 p;Miroir 2 1 m|
        *Lingerie|carrelage||5-6||Étagère 3 1 m;Table 2 1 c;Sac 1 1 m|"""},
    "hotel": {"couloir": "moquette", "etage": "étage {k}", "escalier": "Escalier montant", "retour": "Escalier descendant",
              "entree": "Réception|marbre||11-12|8-8|Comptoir 4 1 m;Ascenseur 2 2 m;Canapé 3 1 p;Plante 1 1 m;Plante 1 1 m;Valises 1 1 p|Tapis 4 2 p", "palier": "Palier", "salles": """
        *Bar|parquet||8-10||Comptoir 4 1 m;Table ronde 2 2 p;Table ronde 2 2 p;Juke-box 1 1 m;Étagère 3 1 m|
        *Restaurant|parquet||10-12||Table 2 2 p;Table 2 2 p;Table 2 2 p;Table 2 2 p;Buffet 3 1 m;Plante 1 1 m|
        *Cuisine|carrelage||7-9||Cuisinière 3 1 m;Évier 2 1 m;Table 3 1 c;Réfrigérateur 1 1 m;Réfrigérateur 1 1 m|
        *Salle de conférence|moquette||8-10||Table 5 2 c;Écran 2 1 m;Plante 1 1 m|
        *Laverie|carrelage||5-7||Machine à laver 1 1 m;Machine à laver 1 1 m;Étagère 3 1 m;Table 2 1 c|
        *Bureau du directeur|moquette||6-7||Bureau 3 1 c;Coffre-fort 1 1 m;Étagère 3 1 m;Fauteuil 1 1 p|
        *Piscine|carrelage||10-12||Piscine 6 4 c;Transat 1 2 m;Transat 1 2 m;Plante 1 1 m|
        *Salle de sport|moquette||7-9||Haltères 2 1 m;Banc 2 1 p;Miroir 3 1 m;Distributeur 1 1 m|
        Bagagerie|moquette||5-6||Valises 2 1 m;Étagère 3 1 m;Valise 1 1 p|""", "haut": """
        Chambre|moquette||6-7||Lit double 2 3 m;Table de nuit 1 1 m;Télévision 2 1 m;Armoire 2 1 m;Fauteuil 1 1 p|
        Chambre|moquette||5-6||Lit 1 2 m;Table de nuit 1 1 m;Bureau 2 1 m;Douche 1 1 m;Toilettes 1 1 m|
        Chambre|parquet||6-7||Lit double 2 3 m;Table de nuit 1 1 m;Commode 2 1 m;Miroir 1 1 m;Valise 1 1 p|Tapis 2 2 p
        *Suite|parquet||10-12||Lit double 2 3 m;Canapé 3 1 p;Télévision 2 1 m;Baignoire 1 3 m;Armoire 2 1 m;Plante 1 1 m|Tapis 3 3 p
        *Lingerie|carrelage||5-6||Étagère 3 1 m;Étagère 2 1 m;Sac 1 1 p|"""},
    "bureaux": {"couloir": "moquette", "etage": "étage {k}", "escalier": "Escalier montant", "retour": "Escalier descendant",
                "entree": "Accueil|marbre||10-12|8-8|Comptoir 3 1 m;Portique 2 1 p;Ascenseur 2 2 m;Canapé 3 1 m;Plante 1 1 m|", "palier": "Palier", "salles": """
        Plateau|moquette||10-12||Bureau 2 1 p;Bureau 2 1 p;Bureau 2 1 p;Bureau 2 1 p;Ordinateur 1 1 m;Ordinateur 1 1 m;Plante 1 1 m|
        Bureau|moquette||5-7||Bureau 2 1 c;Étagère 3 1 m;Ordinateur 1 1 m;Plante 1 1 m|
        Salle de réunion|moquette||8-9||Table 4 2 c;Écran 2 1 m;Plante 1 1 m|
        *Direction|parquet||8-10||Bureau 3 1 c;Canapé 3 1 m;Coffre-fort 1 1 m;Étagère 3 1 m;Statue 1 1 m|Tapis 4 3 c
        *Salle des serveurs|metal||7-8||Serveurs 1 3 p;Serveurs 1 3 p;Serveurs 1 3 p;Tableau électrique 2 1 m|
        *Archives|beton||7-9||Étagère 4 1 p;Étagère 4 1 p;Étagère 4 1 m;Casiers 3 1 m|
        *Cafétéria|carrelage||8-10||Table ronde 2 2 p;Table ronde 2 2 p;Distributeur 1 1 m;Évier 1 1 m;Réfrigérateur 1 1 m|
        *Poste de sécurité|beton||6-7||Consoles 3 1 m;Casiers 2 1 m;Table 2 1 c;Écran 2 1 m|
        Toilettes|carrelage||5-5||Toilettes 1 1 m;Toilettes 1 1 m;Lavabo 2 1 m|"""},
    "hopital": {"couloir": "carrelage", "etage": "étage {k}", "escalier": "Escalier montant", "retour": "Escalier descendant",
                "entree": "Accueil|carrelage||11-12|8-8|Comptoir 4 1 m;Ascenseur 2 2 m;Bancs 3 1 p;Distributeur 1 1 m;Plante 1 1 m|", "palier": "Palier", "salles": """
        *Urgences|carrelage||10-12||Brancard 2 1 p;Brancard 2 1 p;Rideau 2 1 m;Rideau 2 1 m;Armoire 2 1 m;Lavabo 1 1 m|Sang 1 1 p
        *Bloc opératoire|carrelage||8-9||Table d'opération 2 1 c;Scanner 2 2 m;Armoire 2 1 m;Lampe 1 1 m;Lavabo 2 1 m|
        Chambre|carrelage||6-7||Lit 1 2 m;Lit 1 2 m;Table de nuit 1 1 m;Fauteuil 1 1 p;Lavabo 1 1 m|
        Chambre|carrelage||5-6||Lit 1 2 m;Télévision 1 1 m;Table de nuit 1 1 m;Fauteuil 1 1 p|
        *Imagerie|carrelage||7-9||Scanner 3 2 c;Console 2 1 m;Armoire 2 1 m|
        *Pharmacie|carrelage||6-7||Étagère 4 1 m;Étagère 3 1 m;Réfrigérateur 1 1 m;Comptoir 3 1 p|
        *Morgue|carrelage||7-8||Casiers 4 1 m;Brancard 2 1 p;Brancard 2 1 p;Lavabo 1 1 m|
        *Laboratoire|carrelage||7-8||Table de laboratoire 3 1 p;Table de laboratoire 3 1 m;Ordinateur 1 1 m;Réfrigérateur 1 1 m|
        Consultation|carrelage||5-6||Bureau 2 1 c;Brancard 2 1 m;Armoire 2 1 m|
        *Salle d'attente|moquette||6-8||Bancs 3 1 m;Bancs 3 1 m;Plante 1 1 m;Distributeur 1 1 m|"""},
    "prison": {"couloir": "beton", "etage": "étage {k}", "escalier": "Escalier montant", "retour": "Escalier descendant",
               "entree": "Greffe|beton||9-11|8-8|Comptoir 3 1 m;Portique 2 1 p;Casiers 3 1 m;Banc 2 1 m|", "palier": "Poste d'étage", "salles": """
        Cellule|beton||5-5||Lit 1 2 m;Toilettes 1 1 m;Table 1 1 m|
        Cellule|beton||5-6||Lit 1 2 m;Lit 1 2 m;Toilettes 1 1 m;Lavabo 1 1 m|
        Cellule|beton||5-5||Lit 1 2 m;Toilettes 1 1 m;Chaise 1 1 p|Sang 1 1 p
        *Réfectoire|carrelage||10-12||Table 4 1 p;Table 4 1 p;Comptoir 3 1 m|
        *Parloir|beton||7-8||Table 1 2 p;Table 1 2 p;Chaise 1 1 m;Chaise 1 1 m|
        *Salle des gardiens|beton||7-8||Table ronde 2 2 c;Râtelier d'armes 3 1 m;Casiers 3 1 m;Écran 2 1 m|
        *Douches|carrelage||6-7||Douche 1 1 m;Douche 1 1 m;Douche 1 1 m;Banc 2 1 p|Flaque 2 1 p
        *Atelier|beton||8-9||Établi 3 1 p;Établi 3 1 m;Caisses 2 1 m;Étagère 3 1 m|
        *Mitard|beton||5-5||Barreaux 2 1 m;Toilettes 1 1 m|"""},
    "vaisseau": {"couloir": "metal", "largeur": 3, "ambiance": "dans l'espace", "etage": "pont {n}", "escalier": "Échelle de coupée", "retour": "Échelle de coupée",
                 "proue": "Passerelle|metal|proue-est|12-12||Cockpit 4 3 c;Siège 1 1 p;Siège 1 1 p;Consoles 2 1 m|", "palier": "Sas intérieur",
                 "entree": "Sas principal|grille|pans|9-9|7-7|Scaphandres 2 1 m;Casiers 3 1 m;Extincteur 1 1 m;Portique 2 1 p|", "salles": """
        Soute|grille|pans|10-12||Conteneur 3 2 p;Conteneur 3 2 p;Cargaison 2 2 m;Caisses 2 2 m|
        *Salle des machines|metal|pans|9-11||Réacteur à fusion 4 4 c;Tuyaux 4 1 m;Tableau électrique 2 1 m|
        *Infirmerie|carrelage|pans|7-8||Cuve médicale 2 2 m;Brancard 2 1 p;Brancard 2 1 p;Casiers 3 1 m|
        *Serre|grille|pans|7-9||Serre hydroponique 4 1 p;Serre hydroponique 4 1 p;Serre hydroponique 4 1 p|
        *Armurerie|metal|pans|6-8||Râtelier d'armes 4 1 m;Casiers 3 1 m;Table 2 1 c|
        *Atelier|grille|pans|7-8||Établi 3 1 m;Robot 1 1 p;Caisses 2 1 m;Consoles 2 1 m|
        *Carré|parquet|pans|8-10||Table 4 2 c;Sièges 3 1 p;Distributeur 1 1 m;Canapé 3 1 m;Hublot 2 1 m|
        *Baie des capsules|metal|pans|7-8||Capsule 1 2 m;Capsule 1 2 m;Capsule 1 2 m;Console 1 1 m|
        Cabine|moquette|pans|5-6||Couchette 1 2 m;Casiers 2 1 m;Console 1 1 m|""", "haut": """
        Cabine|moquette|pans|5-6||Couchette 1 2 m;Casiers 2 1 m;Console 1 1 m|
        Dortoir|moquette|pans|8-9||Couchette 1 2 m;Couchette 1 2 m;Couchette 1 2 m;Couchette 1 2 m;Casiers 3 1 m|
        *Salle de réunion|metal|pans|8-9||Hologramme 2 2 c;Siège 1 1 p;Siège 1 1 p;Consoles 3 1 m|
        *Cryogénie|grille|pans|7-9||Capsule 1 2 p;Capsule 1 2 p;Capsule 1 2 p;Capsule 1 2 p;Console 2 1 m|
        *Salle des serveurs|metal|pans|7-8||Serveurs 1 3 p;Serveurs 1 3 p;Console 2 1 m|
        *Salon d'observation|moquette|pans|9-10||Hublot 3 1 m;Hublot 3 1 m;Canapé 3 1 p;Plante 1 1 m|
        Réserve|grille|pans|6-7||Caisses 2 2 m;Caisses 2 1 m;Casiers 3 1 m|"""},
    "navire": {"couloir": "pont", "ambiance": "en mer", "etage": "pont {n}", "escalier": "Échelle descendante", "retour": "Échelle montante",
               "proue": "Gaillard d'avant|pont|proue-est|12-12||Ancre 1 1 p;Cordages 2 1 m;Treuil 2 2 c|", "palier": "Écoutille",
               "entree": "Pont principal|pont||11-11|8-8|Mât 1 1 c;Cordages 2 1 m;Tonneaux 2 1 m;Gouvernail 1 1 m|", "salles": """
        *Cabine du capitaine|parquet||8-9||Lit double 2 3 m;Bureau 3 1 c;Coffre 1 1 m;Étagère 3 1 m|Tapis 3 2 p
        *Carré|parquet||8-9||Table 4 2 c;Banc 3 1 m;Buffet 2 1 m;Lanterne 1 1 m|
        *Cambuse|parquet||7-8||Cuisinière 2 1 m;Tonneaux 2 1 m;Table 3 1 c;Étagère 2 1 m|
        Cabine|parquet||5-6||Couchette 1 2 m;Malle 2 1 m;Lanterne 1 1 m|
        *Sainte-barbe|parquet||6-7||Tonneaux 2 2 m;Râtelier d'armes 3 1 m;Caisses 2 1 m|
        *Infirmerie|parquet||6-7||Lit 1 2 m;Lit 1 2 m;Armoire 2 1 m;Table 2 1 c|""", "haut": """
        Cale|pont||9-11||Caisses 2 2 p;Tonneaux 2 2 m;Sacs 2 1 m;Cordages 2 1 m|Flaque 2 1 p
        Poste d'équipage|parquet||8-10||Couchette 1 2 m;Couchette 1 2 m;Couchette 1 2 m;Couchette 1 2 m;Malle 2 1 m|
        *Soute à voiles|parquet||6-7||Cordages 2 1 m;Sacs 2 1 m;Caisses 2 1 m|
        *Cachot|parquet||5-6||Cage 2 2 m;Cage 2 2 m|
        *Cale à eau|pont||6-7||Tonneaux 2 2 m;Tonneaux 2 2 m|Flaque 2 2 p
        Réserve|parquet||6-7||Tonneaux 2 1 m;Caisses 2 2 m;Jarres 1 1 m|"""}}
ETAGES_MAX, SALLES_MAX, COULOIR_MAX = 6, 40, 20
PROFONDEUR = 8    # des salles le long d'un couloir


def objets(texte):
    """« Lit 1 2 m;Coffre 1 1 m » : [(texte, l, h, place)]."""
    sortie = []
    for o in filter(None, (x.strip() for x in texte.split(";"))):
        nom, l, h, place = o.rsplit(" ", 3)
        sortie.append((nom, int(l), int(h), place))
    return sortie


def lire_salle(ligne):
    nom, sol, forme, l, h, meubles, decors = (x.strip() for x in ligne.split("|"))
    bornes = lambda t: tuple(map(int, t.split("-"))) if t else (PROFONDEUR, PROFONDEUR)
    return {"nom": nom.lstrip("*"), "unique": nom.startswith("*"), "sol": sol, "forme": forme, "l": bornes(l), "h": bornes(h),
            "meubles": objets(meubles), "decors": objets(decors)}


def lire_salles(texte):
    return [lire_salle(x) for x in texte.strip().splitlines()]


def cases(x, y, l, h):
    return {(i, j) for i in range(x, x + l) for j in range(y, y + h)}


def seuils(pieces, portes):
    """{pièce: cases devant ses portes}, à laisser libres."""
    devant = {}
    for p in portes:
        d = placer_porte(p, pieces)
        for i in p.get("entre") or [p["piece"]]:
            q, demi = pieces[i], d.get("long", 1) / 2
            for x, y in cases(*(int(q[k]) for k in "xylh")):
                u, v = (x + .5 - d["x"], y + .5 - d["y"]) if d["sens"] == "v" else (y + .5 - d["y"], x + .5 - d["x"])
                if abs(u) < 2 and abs(v) < demi + 1:
                    devant.setdefault(i, set()).add((x, y))
    return devant


def trouver_place(q, objet, pris, bloque, devant, r, decor=False):
    """(x, y, l, h) libre pour cet objet dans la pièce, sans la couper en deux, ou None."""
    _, l, h, place = objet
    x0, y0, x1, y1 = (int(v) for v in (q["x"], q["y"], q["x"] + q["l"], q["y"] + q["h"]))
    choix = []
    for a, b in sorted({(l, h), (h, l)}):
        for x in range(x0, x1 - a + 1):
            for y in range(y0, y1 - b + 1):
                mur = (x == x0 or x + a == x1) and b >= a or (y == y0 or y + b == y1) and a >= b
                centre = abs(x + a / 2 - (x0 + x1) / 2) + abs(y + b / 2 - (y0 + y1) / 2) <= 1
                if (mur if place == "m" else centre if place == "c" else x > x0 and y > y0 and x + a < x1 and y + b < y1):
                    choix.append((x, y, a, b))
    r.shuffle(choix)
    for x, y, a, b in choix:
        k = cases(x, y, a, b)
        if k & (bloque if decor else pris) or (not decor and not reste_ouverte(q, bloque | k, devant)):
            continue
        return x, y, a, b


def reste_ouverte(q, bloque, devant):
    """Peut-on encore aller d'une porte à l'autre, et presque partout ?"""
    libres = cases(*(int(q[k]) for k in "xylh")) - bloque
    depart = sorted(devant & libres)
    if not depart:
        return True
    vues, file = {depart[0]}, [depart[0]]
    while file:
        i, j = file.pop()
        for k in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if k in libres and k not in vues:
                vues.add(k)
                file.append(k)
    return set(depart) <= vues and len(vues) > .85 * len(libres)


def coins(q):
    """Cases à laisser vides : les angles d'une pièce qui n'est pas carrée."""
    x0, y0, x1, y1 = (int(v) for v in (q["x"], q["y"], q["x"] + q["l"] - 1, q["y"] + q["h"] - 1))
    return {(x0, y0), (x1, y0), (x0, y1), (x1, y1)} if q.get("forme") or q.get("rond") else set()


def heurte(q, pieces):
    return any(q["x"] < r["x"] + r["l"] and r["x"] < q["x"] + q["l"] and q["y"] < r["y"] + r["h"] and r["y"] < q["y"] + q["h"] for r in pieces)


def identifiant(nom):
    plat = "".join(x for x in unicodedata.normalize("NFKD", nom.lower()) if not unicodedata.combining(x))
    return "-".join(m for m in "".join(x if x.isalnum() else " " for x in plat).split() if len(m) > 1 and m not in ("de", "du", "des", "la", "le", "les"))[:28].strip("-")


class Etage:
    def __init__(self, theme, r, n):
        self.t, self.r, self.n = theme, r, n
        self.pieces, self.portes, self.modeles, self.escaliers = [], [], {}, []
        self.salles = lire_salles(theme["haut"] if n and "haut" in theme else theme["salles"])
        self.entree = lire_salle(theme["entree"])
        if n:
            self.entree["nom"] = theme.get("palier", "Arrivée")

    # ---------- Pièces ----------
    def poser(self, modele, x, y, l, h):
        base = identifiant(modele["nom"]) or "passage"
        pris, ident, k = {q["id"] for q in self.pieces}, base, 2
        while ident in pris or ident == "tout":
            ident, k = f"{base}-{k}", k + 1
        q = {"id": ident, "nom": modele["nom"], "x": x, "y": y, "l": l, "h": h, "sol": modele["sol"]}
        if modele["forme"]:
            q |= {"rond": True} if modele["forme"] == "rond" else {"forme": modele["forme"]}
        self.pieces.append(q)
        self.modeles[ident] = modele
        return q

    def couloir(self, x, y, l, h):
        return self.poser({"nom": "", "sol": self.t.get("couloir") or self.t["sol"], "forme": self.t.get("forme", ""), "meubles": [], "decors": []}, x, y, l, h)

    def pioche(self):
        """Une salle après l'autre, sans répéter tant que toutes n'ont pas servi, ni jamais une salle unique."""
        sac = []
        while True:
            if not sac:
                deja = {q["nom"] for q in self.pieces}
                sac = [m for m in self.r.sample(self.salles, len(self.salles)) if not (m["unique"] and m["nom"] in deja)]
            yield sac.pop()

    def creuser(self, salles, origine):
        """Chaque salle s'accroche à une autre, directement ou par un couloir ; quelques portes de plus font des boucles."""
        r, m = self.r, self.entree
        self.poser(m, *origine, r.randint(*m["l"]), r.randint(*m["h"]))
        pioche, posees, m, rates = self.pioche(), 1, None, 0
        while posees < salles:
            rates += 1
            if rates > 20000:
                raise Erreur("Ce lieu ne tient pas : demander moins de salles, ou un autre --tirage.")
            m = m or next(pioche)
            a = r.choice([q for q in self.pieces if q["nom"]][-9:])
            l, h, cote, long = r.randint(*m["l"]), r.randint(*m["h"]), r.choice("nseeoo"), r.choice((0, 0, 2, 3, 4, 5))
            vert = cote in "ns"
            k = (a["x"] if vert else a["y"]) + r.randint(1, max(1, (a["l"] if vert else a["h"]) - 3))
            bord = {"n": a["y"], "s": a["y"] + a["h"], "e": a["x"] + a["l"], "o": a["x"]}[cote]
            sens = 1 if cote in "se" else -1

            def boite(distance, profondeur, largeur, decalage):
                u = bord + distance if sens > 0 else bord - distance - profondeur
                return dict(zip("xylh", (k - decalage, u, largeur, profondeur) if vert else (u, k - decalage, profondeur, largeur)))
            c = boite(0, long, 2, 0) if long else None
            profondeur, largeur = (h, l) if vert else (l, h)
            s = boite(long, profondeur, largeur, r.randint(1, largeur - 3))
            tous, large = [*self.pieces, s], 1 + rates / 4000     # à l'étroit : le lieu peut s'étendre
            etendue = [max(q[u] + q[v] for q in tous) - min(q[u] for q in tous) for u, v in ("xl", "yh")]
            if heurte(s, self.pieces) or (c and heurte(c, self.pieces)) or etendue[0] > (30 + salles * 1.4) * large or etendue[1] > (22 + salles * .7) * large:
                continue
            if c:
                c = self.couloir(*(c[i] for i in "xylh"))
                self.portes.append({"entre": [a["id"], c["id"]], "ouvert": True})
            s = self.poser(m, *(s[i] for i in "xylh"))
            self.portes.append({"entre": [(c or a)["id"], s["id"]]})
            m, posees, rates = None, posees + 1, 0
        pieces, liees = {q["id"]: q for q in self.pieces}, {frozenset(p["entre"]) for p in self.portes}
        voisins = [(a, b) for i, a in enumerate(self.pieces) for b in self.pieces[i + 1:] if a["nom"] and b["nom"] and frozenset((a["id"], b["id"])) not in liees]
        for a, b in r.sample(voisins, len(voisins)):
            commun = max(min(a[u] + a[v], b[u] + b[v]) - max(a[u], b[u]) for u, v in ("xl", "yh"))
            if r.random() < .5 and commun >= 3:
                try:
                    placer_porte({"entre": [a["id"], b["id"]]}, pieces)
                except Erreur:
                    continue   # elles ne se touchent pas
                self.portes.append({"entre": [a["id"], b["id"]]})

    def aligner(self, salles, longueur):
        """Un couloir, des salles de part et d'autre, l'entrée au milieu d'un côté. Rend sa longueur, la même à tous les étages."""
        r, pioche, m0 = self.r, self.pioche(), self.entree
        prises = set()

        def tirer():
            m = next(pioche)
            while m["unique"] and m["nom"] in prises:
                m = next(pioche)
            prises.add(m["nom"])
            return [m, r.randint(*m["l"])]
        haut, bas = [tirer() for _ in range(salles // 2)], [tirer() for _ in range(salles - salles // 2 - 1)]
        bas.insert(len(bas) // 2, [m0, r.randint(*m0["l"])])
        longueur = longueur or max(*(sum(l for _, l in rang) for rang in (haut, bas)), 5 * (len(bas) - 1) + m0["l"][1])
        for rang in (haut, bas):
            libres = [s for s in rang if s[0] is not m0]
            while reste := longueur - sum(l for _, l in rang):
                s = r.choice(libres)
                s[1] += 1 if reste > 0 else -1 if s[1] > 5 else 0
        large = self.t.get("largeur", 2)
        # Les pièces d'un plan commencent par celle où l'on arrive.
        x = sum(l for _, l in bas[:next(i for i, s in enumerate(bas) if s[0] is m0)])
        entree = self.poser(m0, x, PROFONDEUR + large, next(l for m, l in bas if m is m0), m0["h"][0])
        c = self.couloir(0, PROFONDEUR, longueur, large)
        self.portes.append({"entre": [c["id"], entree["id"]]})
        for rang, y in ((haut, 0), (bas, PROFONDEUR + large)):
            x = 0
            for m, l in rang:
                if m is not m0:
                    self.portes.append({"entre": [c["id"], self.poser(m, x, y, l, PROFONDEUR)["id"]]})
                x += l
        if self.t.get("proue") and not self.n:
            self.portes.append({"entre": [c["id"], self.poser(lire_salle(self.t["proue"]), longueur, 4, 12, PROFONDEUR + large)["id"]]})
        return longueur

    # ---------- Escaliers et objets ----------
    def escalier(self, q, vers, texte, cote):
        """`cote` alterne d'un étage à l'autre : un palier en porte deux, l'un pour monter, l'autre pour descendre."""
        x = q["x"] + q["l"] - 3 if cote else q["x"] + 1
        self.escaliers.append({"piece": q["id"], "x": x, "y": q["y"] + q["h"] - 3, "l": 2, "h": 2, "texte": texte, "vers": vers})

    def meubler(self):
        obstacles, decors, devant = [], [], seuils({q["id"]: q for q in self.pieces}, self.portes)
        for q in self.pieces:
            m, portes = self.modeles[q["id"]], devant.get(q["id"], set())
            pris, bloque = portes | coins(q), set()
            for e in self.escaliers:
                if e["piece"] == q["id"]:
                    pris |= cases(e["x"] - 1, e["y"] - 1, 4, 4)
            for liste, cible in ((m["decors"], decors), (m["meubles"], obstacles)):
                for o in liste:
                    place = trouver_place(q, o, pris, bloque, portes, self.r, decor=cible is decors)
                    if not place:
                        continue
                    x, y, l, h = place
                    cible.append({"piece": q["id"], "x": x, "y": y, "l": l, "h": h, "texte": o[0]})
                    if cible is obstacles:
                        bloque |= cases(x, y, l, h)
                        pris |= cases(x - 1, y - 1, l + 2, h + 2) if o[3] != "m" else cases(x, y, l, h)
        return obstacles, decors

    def plan(self, ambiance):
        """Le plan de l'étage, dont on vérifie que toutes les pièces s'atteignent à pied."""
        for _ in range(30):
            obstacles, decors = self.meubler()
            plan = {**({"ambiance": ambiance} if ambiance else {}), "pieces": self.pieces, "portes": self.portes,
                    "obstacles": obstacles, "decors": decors + self.escaliers, "reperes": []}
            g, entree = Grille(plan), self.pieces[0]["id"]
            depart = next(k for k, i in g.sol.items() if i == entree and g.libre(k))
            if {g.sol[k] for k in g.explorer(depart)} == {q["id"] for q in self.pieces}:
                return plan
        raise Erreur("Ce lieu a des salles coupées des autres : essayer un autre --tirage.")


def batir(theme, salles, etages=1, tirage=None, ambiance=None, noms=()):
    """[plan de chaque étage]. `noms` : l'identifiant du lieu de chaque étage, pour relier les escaliers."""
    if theme not in THEMES:
        raise Erreur(f"Thème inconnu : {theme}. Thèmes : {', '.join(THEMES)}.")
    t = THEMES[theme]
    en_couloir = "entree" in t and "sol" not in t
    maximum = COULOIR_MAX if en_couloir else SALLES_MAX
    if not 4 <= salles <= maximum or not 1 <= etages <= ETAGES_MAX:
        raise Erreur(f"{theme} : de 4 à {maximum} salles par étage, et de 1 à {ETAGES_MAX} étages.")
    r, plans, origine, longueur = random.Random(f"{theme}/{tirage}"), [], (0, 0), None
    for n in range(etages):
        e = Etage(t, r, n)
        if en_couloir:
            longueur = e.aligner(salles, longueur)
        else:
            e.creuser(salles, origine)
        arrivee = e.pieces[0]
        if n:
            e.escalier(arrivee, noms[n - 1], t["retour"], (n - 1) % 2)
        if n < etages - 1:
            # Dans un bâtiment, l'escalier est toujours au même endroit ; ailleurs, loin de l'entrée.
            solides = [q for q in e.pieces if q["nom"] and q["l"] > 5 and q["h"] > 5 and q["sol"] not in ("eau", "lave", "abime") and not q.get("rond")]
            loin = arrivee if en_couloir else max(solides, key=lambda q: abs(q["x"] - arrivee["x"]) + abs(q["y"] - arrivee["y"]))
            e.escalier(loin, noms[n + 1], t["escalier"], n % 2)
            origine = (loin["x"], loin["y"])
        plans.append(e.plan(ambiance or t.get("ambiance")))
    return plans


def nom_etage(theme, nom, n):
    """Nom du n-ième étage (à partir de 1) : « La crypte, niveau 2 », « Le manoir, étage 1 »."""
    return f"{nom}, {THEMES[theme]['etage'].format(n=n, k=n - 1)}"
