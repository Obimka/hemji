"use strict";
// Tout le contenu passe par textContent : aucun texte des fichiers n'est interprété comme du HTML.
// La page ne connaît aucun jeu : fiches, jauges et couleurs viennent du manifeste (jeux/JEU/jeu.json).
const page = document.getElementById("page");
const alerte = document.getElementById("alerte");
const THEME = ["fond", "panneau", "trait", "texte", "discret", "accent", "perte", "succes", "echec"];
let camp = null;   // campagne affichée
// Un administrateur regarde les parties d'un autre compte (/joueurs/ID/) : le serveur refuse toute écriture,
// la page n'en propose aucune. Sinon, null.
const JOUEUR = document.body.dataset.joueur || null;
const API = JOUEUR ? `/api/comptes/${encodeURIComponent(JOUEUR)}` : "/api";

function h(balise, attributs, ...enfants) {
  const e = document.createElement(balise);
  for (const [k, v] of Object.entries(attributs || {})) if (v != null && v !== false) e.setAttribute(k, v);
  e.append(...enfants.flat().filter(x => x != null && x !== false && x !== ""));
  return e;
}
const plein = o => Boolean(o) && (Array.isArray(o) ? o : Object.keys(o)).length > 0;
const lien = (...morceaux) => "#" + morceaux.map(encodeURIComponent).join("/");
const nommer = k => camp.jeu.noms?.[k] || k;
const lire = (o, chemin) => chemin.split(".").reduce((x, k) => x?.[k], o);
/** "{age} ans" -> "19 ans", ou "" si une valeur manque. */
function remplir(modele, o) {
  let manque = false;
  const texte = modele.replace(/\{([\w.]+)\}/g, (_, c) => {
    const v = lire(o, c);
    if (v == null || v === "") manque = true;
    return v;
  });
  return manque ? "" : texte;
}
const enchainer = (...t) => t.flat().filter(Boolean).join(", ");

function quand(iso) {
  const d = new Date(iso);
  return isNaN(d) ? "" : d.toLocaleString("fr-FR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}
function vide(titre, ...texte) {
  return h("div", { class: "vide" }, h("h1", {}, titre), h("p", { class: "recit" }, ...texte));
}
function portrait(f) {
  return f.portrait
    ? h("img", { class: "portrait", src: f.portrait, alt: `Portrait de ${f.nom}`, width: 1024, height: 1024 })
    : h("div", { class: "portrait sans-portrait", role: "img", "aria-label": "Portrait à venir" }, (f.nom || "?")[0]);
}

/* Les PNJ dans la scène en cours, choisis par Hemji. */
function enScene(s) {
  const ici = (s.presents || []).map(id => camp.pnj.find(f => f.id === id)).filter(Boolean);
  return ici.length > 0 && h("div", { class: "presents", "aria-label": "En scène" },
    ici.map(f => h("a", { href: lien(camp.id, "rencontres", f.id), title: enchainer(f.relation, f.statut) }, portrait(f), h("span", {}, f.nom))));
}

/* ---------- Campagnes ---------- */
function teindre(element, theme) {
  for (const c of THEME) {
    const v = theme?.[c];
    v ? element.style.setProperty("--" + c, v) : element.style.removeProperty("--" + c);
  }
  element.style.setProperty("--images", theme?.noir_et_blanc ? "grayscale(1)" : "none");
  return element;
}
function vueCampagnes(etat) {
  if (JOUEUR && !etat.campagnes.length) return h("div", {}, vide(`Aucune campagne de ${JOUEUR} sur ce serveur`), horsServeur());
  if (!etat.campagnes.length)
    return vide("Aucune campagne", "Parle à Hemji dans le panneau de droite (bouton « Hemji »), ou lance ",
    h("code", {}, "/jouer"), " dans Claude Code : il t'aidera à en commencer une.");
  const tri = [...etat.campagnes].sort((a, b) => (b.id === etat.active) - (a.id === etat.active));
  return h("div", {}, h("h1", {}, TITRE), h("div", { class: "campagnes" }, tri.map(c => {
    const s = c.scenarios.find(x => x.etat === "en cours");
    // Les couleurs du jeu ne valent que dans ce cadre (compte.js).
    return teindreCadre(h("a", { href: lien(c.id) }, portrait(c.personnage || { nom: c.titre }),
      h("div", {}, h("h2", {}, c.titre),
        h("p", { class: "discret" }, enchainer(c.jeu, c.personnage?.nom, `${c.scenarios.length} scénario${c.scenarios.length > 1 ? "s" : ""}`)),
        c.resume && h("p", {}, c.resume),
        s && h("p", { class: "en-cours" }, `En cours : ${s.titre}`))), c.theme);
  })), JOUEUR && horsServeur());
}
const TITRE = JOUEUR ? `Campagnes de ${JOUEUR}` : "Mes campagnes";
const horsServeur = () => h("p", { class: "discret hors-serveur" }, "Les parties gardées dans le navigateur ou le Nextcloud de ce joueur ne sont pas sur ce serveur : elles n'apparaissent pas ici.");
function vueCampagne() {
  const actif = camp.scenarios.find(s => s.id === camp.scenario);
  return h("div", {}, h("h1", {}, camp.titre), h("p", { class: "identite" }, camp.jeu.nom),
    camp.resume && h("p", { class: "recit scene" }, camp.resume),
    actif && h("section", { class: "panneau apercu" }, h("h2", {}, `En cours : ${actif.titre}`),
      h("p", { class: "discret" }, enchainer(titreChapitre(actif), actif.lieu, actif.date_univers)),
      actif.combat && h("p", { class: "en-cours" }, `Combat : ${actif.combat.titre}`),
      actif.precedemment && h("p", { class: "recit precedemment" }, h("strong", {}, "Précédemment : "), actif.precedemment),
      actif.scene && h("p", { class: "recit" }, actif.scene),
      enScene(actif),
      h("a", { class: "lien", href: lien(camp.id, "scenarios", actif.id) }, "Ouvrir le scénario")),
    h("section", { class: "partie" }, h("h2", {}, "Scénarios"),
      camp.scenarios.length ? h("ol", { class: "scenarios" }, camp.scenarios.map(s =>
        h("li", { class: s.id === camp.scenario && "actif" }, h("a", { href: lien(camp.id, "scenarios", s.id) },
          h("span", { class: "rang" }, String(s.numero)),
          h("div", {}, h("h3", {}, s.titre), s.resume && h("p", { class: "discret" }, s.resume)),
          h("span", { class: "discret" }, s.etat)))))
        : h("p", { class: "discret" }, "Le premier scénario apparaîtra ici dès que Hemji l'aura commencé.")),
    !JOUEUR && boutonSupprimer());
}

/* ---------- Suppression d'une campagne : à la corbeille, après avoir recopié son titre ---------- */
function boutonSupprimer() {
  const b = h("button", { type: "button", class: "supprimer" }, "Supprimer cette campagne…");
  b.addEventListener("click", () => confirmerSuppression(camp));
  return h("section", { class: "zone-suppression" }, b);
}
function confirmerSuppression(c) {
  const saisie = h("input", { autocomplete: "off", spellcheck: "false", "aria-label": "Titre de la campagne" });
  const valider = h("button", { type: "submit", class: "danger", disabled: "" }, "Supprimer");
  const annuler = h("button", { type: "button" }, "Annuler");
  const erreur = h("p", { class: "erreur", role: "alert", hidden: "" });
  const fenetre = h("dialog", { class: "confirmation", "aria-label": "Supprimer la campagne" },
    h("form", { method: "dialog" },
      h("h2", {}, "Supprimer la campagne ?"),
      h("p", {}, "« ", h("strong", {}, c.titre), " » disparaîtra du site, avec ses scénarios, son personnage, ses notes et ce que Hemji garde secret."),
      h("p", { class: "discret" }, "Elle part à la corbeille du serveur (dossier .corbeille) : on peut encore la récupérer à la main, pas depuis le site."),
      h("label", {}, "Pour confirmer, recopie son titre :", saisie),
      erreur, h("div", { class: "actions" }, annuler, valider)));
  saisie.addEventListener("input", () => { valider.disabled = saisie.value.trim() !== c.titre.trim(); });
  annuler.addEventListener("click", () => fenetre.close());
  fenetre.addEventListener("close", () => fenetre.remove());
  fenetre.querySelector("form").addEventListener("submit", async e => {
    e.preventDefault();
    valider.disabled = true;
    try {
      const r = await fetch(`/api/campagnes/${encodeURIComponent(c.id)}`, {
        method: "DELETE", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirmation: saisie.value }),
      });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).erreur || `Erreur ${r.status}.`);
      // Recharger : le meneur repart d'une partie sans cette campagne.
      location.hash = "";
      location.reload();
    } catch (x) {
      erreur.textContent = x.message;
      erreur.hidden = false;
      valider.disabled = false;
    }
  });
  document.body.append(fenetre);
  fenetre.showModal();
  saisie.focus();
}

/* ---------- Scénario ---------- */
function titreChapitre(s) {
  const c = s.chapitre || {};
  return c.numero && `Chapitre ${c.numero}${c.titre ? ` : ${c.titre}` : ""}`;
}
function vueScenario(id, chapitre) {
  const s = camp.scenarios.find(x => x.id === id);
  if (!s) return vide("Scénario inconnu", "Il n'existe pas dans cette campagne.");
  if (chapitre) return vueRecit(s, chapitre);
  // « En jeu » montre l'instant ; ici, le carnet de route : où j'en suis, ce qui s'est passé, qui et quoi.
  const actif = s === enCours(), ici = camp.lieux.find(l => l.id === s.lieu_id);
  const echeances = s.id === camp.scenario ? camp.temps?.echeances || [] : [];
  const rencontres = parImportance(camp.pnj.filter(f => (f.scenarios || []).includes(s.id)));
  const visites = camp.lieux.filter(l => (l.scenarios || []).includes(s.id));
  const trouves = camp.documents.filter(d => d.scenario === s.id);
  const etape = actif ? s.scene : s.resume || s.scene;
  return h("div", { class: "carnet" }, h("a", { class: "retour", href: lien(camp.id, "campagne") }, "Tous les scénarios"),
    h("div", { class: "carnet-tete" },
      h("div", {}, h("h1", {}, s.titre), h("p", { class: "identite" }, enchainer(s.etat !== "en cours" && s.etat, titreChapitre(s), s.lieu, s.date_univers))),
      actif && h("a", { class: "bouton", href: lien(camp.id) }, s.combat ? "Revenir au combat" : "Reprendre la partie")),
    h("div", { class: "carnet-corps" },
      h("div", {},
        h("section", { class: "panneau etape" + (ici?.image ? " avec-image" : "") },
          ici?.image && h("a", { href: lien(camp.id, "lieux", ici.id) }, h("img", { src: ici.image, alt: `Vue : ${ici.nom}` })),
          h("div", {}, h("h2", {}, actif ? "Où tu en es" : "En bref"),
            etape ? h("p", { class: "recit" }, etape) : h("p", { class: "discret" }, "L'histoire n'a pas encore commencé."),
            s.combat && h("p", { class: "en-cours" }, `Combat : ${s.combat.titre}`),
            s.precedemment && deplier(`${s.id}/avant`, "Précédemment", h("p", { class: "recit" }, s.precedemment)))),
        carnetObjectifs(s, echeances),
        ceQueTuSais(s),
        filHistoire(s)),
      h("aside", { "aria-label": "Repères" },
        repere("Personnages", rencontres.map(f => ["rencontres", f.id, portrait(f), f.nom, enchainer(f.relation?.replace(/\.$/, ""), !/^vivante?$/i.test(f.statut || "") && f.statut), absent(f)])),
        repere("Lieux", visites.map(l => ["lieux", l.id, l.image ? h("img", { src: l.image, alt: "" }) : h("div", { class: "portrait sans-portrait", "aria-hidden": "true" }, l.nom[0]), l.nom, l.id === s.lieu_id && actif && "tu es ici"])),
        repere("Documents", trouves.map(d => ["documents", d.id, null, d.titre, enchainer(d.type, d.provenance)])),
        !JOUEUR && h("a", { class: "lien", href: lien(camp.id, "notes") }, "Mes notes"))),
    s.jets.length > 0 && deplier(`${s.id}/jets`, `Jets de dés (${s.jets.length})`, derniersJets(s)));
}
const SIGNES = { reussite: ["✓", "Réussite"], triomphe: ["★", "Réussite critique"], echec: ["✗", "Échec"], desastre: ["☠\uFE0E", "Échec critique"] };
const titreJet = j => [j.qui, j.raison].filter(Boolean).join(" : ") || "Jet";

/** Bloc replié, qui garde son état quand la page se met à jour. */
const deplies = new Set();
function deplier(cle, titre, ...contenu) {
  const e = h("details", { open: deplies.has(`${camp.id}/${cle}`) && "" }, h("summary", {}, titre), contenu), id = `${camp.id}/${cle}`;
  e.addEventListener("toggle", () => e.open ? deplies.add(id) : deplies.delete(id));
  return e;
}
/** Une liste courte, image et nom, vers les fiches : [page, id, image, nom, précision, effacé]. */
const repere = (titre, lignes) => lignes.length > 0 && h("section", { class: "repere" }, h("h2", {}, titre),
  h("ul", {}, lignes.map(([vue, id, image, nom, precision, efface]) => h("li", { class: efface && "absent" },
    h("a", { href: lien(camp.id, vue, id) }, image, h("div", {}, h("strong", {}, nom), precision && h("span", { class: "discret" }, precision)))))));
/* D'abord ce qui reste à faire, avec les délais ; ce qui est réglé se replie. */
function carnetObjectifs(s, echeances) {
  const ouvert = o => !o.etat || o.etat === "en cours", tous = s.objectifs || [], regles = tous.filter(o => !ouvert(o));
  if (!tous.length && !echeances.length) return null;
  const ligne = (texte, etat, classe) => h("li", {}, h("span", { class: classe }, texte), etat && h("span", { class: classe === "fini" ? "discret" : "en-cours" }, etat));
  return h("section", {}, h("h2", {}, "À faire"),
    h("ul", { class: "objectifs a-faire" }, tous.filter(ouvert).map(o => ligne(o.texte)), echeances.map(e => ligne(e.texte, e.reste))),
    !tous.some(ouvert) && !echeances.length && h("p", { class: "discret" }, "Plus rien en attente."),
    regles.length > 0 && deplier(`${s.id}/regles`, `Réglé (${regles.length})`, h("ul", { class: "objectifs" }, regles.map(o => ligne(o.texte, o.etat, "fini")))));
}
/* Les faits que le personnage connaît, le plus récent en haut ; les plus anciens se replient. */
function ceQueTuSais(s) {
  const faits = (camp.faits || []).filter(f => (f.scenario || camp.scenario) === s.id).reverse(), visibles = 6;
  const liste = l => h("ul", { class: "savoir" }, l.map(f => h("li", { title: f.moment || quand(f.date) }, f.texte)));
  return faits.length > 0 && h("section", {}, h("h2", {}, "Ce que tu sais"), liste(faits.slice(0, visibles)),
    faits.length > visibles && deplier(`${s.id}/savoir`, `Plus ancien (${faits.length - visibles})`, liste(faits.slice(visibles))));
}
/* Le journal rangé par chapitre, le plus récent en haut, avec le récit de chaque chapitre écrit. */
function filHistoire(s) {
  const recits = new Map(s.chroniques.map(c => [parseInt(c.id.replace(/\D+/, ""), 10), c])), courant = s.chapitre?.numero || 1;
  const journal = [...(s.journal || [])].reverse(), de = n => journal.filter(x => (x.chapitre || 1) === n);
  const numeros = [...new Set([...journal.map(x => x.chapitre || 1), ...recits.keys()])].sort((a, b) => b - a);
  return h("section", { class: "fil" }, h("h2", {}, "Le fil de l'histoire"),
    !numeros.length && h("p", { class: "discret" }, "Les événements marquants s'inscriront ici."),
    numeros.map(n => {
      const c = recits.get(n), nom = (n === courant && s.chapitre?.titre) || (c && titreRecit(c));
      let moment = null;
      return h("section", {}, h("div", { class: "fil-tete" }, h("h3", {}, `Chapitre ${n}${nom ? ` : ${nom}` : ""}`),
        c && h("a", { href: lien(camp.id, "scenarios", s.id, c.id) }, "Lire le récit")),
        h("ul", { class: "journal" }, de(n).map(x => {
          // Le moment n'est écrit que lorsqu'il change.
          const quandJoue = x.moment || quand(x.date), nouveau = quandJoue !== moment;
          moment = quandJoue;
          return h("li", {}, nouveau && h("div", { class: "discret" }, quandJoue), x.texte);
        })));
    }));
}
const lesObjectifs = s => plein(s.objectifs) && h("section", {}, h("h2", {}, "Objectifs"),
  h("ul", { class: "objectifs" }, s.objectifs.map(o => {
    const fini = o.etat && o.etat !== "en cours";
    return h("li", {}, h("span", { class: fini && "fini" }, o.texte), h("span", { class: "discret" }, o.etat || "en cours"));
  })));
function leJournal(s) {
  const journal = [...(s.journal || [])].reverse();
  return h("section", {}, h("h2", {}, "Journal"),
    journal.length ? h("ul", { class: "journal" }, journal.map(n =>
      h("li", {}, n.texte, h("div", { class: "discret" }, n.moment || quand(n.date)))))
      : h("p", { class: "discret" }, "Les événements marquants s'inscriront ici."));
}
function derniersJets(s) {
  const jets = s.jets.filter(j => !Des.enAttente(camp.id, s.id, j.n));
  return h("section", { class: "panneau" }, h("h2", {}, "Derniers jets"),
    jets.length ? h("ul", { class: "jets", tabindex: 0, "aria-label": "Derniers jets de dés" }, jets.map(j => {
      const revoir = j.animation && h("button", { type: "button" }, "Revoir");
      revoir?.addEventListener("click", () => Des.montrer(j));
      const ton = tonJet(j), [signe, issue] = SIGNES[ton] || [];
      const verdict = j.animation?.verdict;
      return h("li", { class: ton }, h("div", {},
        h("strong", {}, signe && h("span", { class: "signe", role: "img", "aria-label": issue, title: issue }, signe), titreJet(j)), revoir),
        verdict && h("p", { class: "issue" }, signe && j.animation.ton === "neutre" ? `${issue} : ${verdict}` : verdict), h("pre", {}, j.texte));
    })) : h("p", { class: "discret" }, "Aucun jet pour le moment."));
}

/* ---------- En jeu ---------- */
// La page d'accueil d'une partie en cours : la situation, l'état du personnage, ce qu'il peut faire. Le reste est dans le menu.
const enCours = () => camp?.scenarios.find(s => s.id === camp.scenario && s.etat === "en cours");
function vueJeu() {
  const s = enCours();
  if (!s) return vueCampagne();
  return h("div", { class: "jeu" },
    h("h1", { class: "lecteur" }, s.titre),
    h("div", { class: "table" + (camp.personnage ? "" : " seule") },
      s.combat ? vueCombat(s.combat, true) : vueCalme(s),
      camp.personnage && vueEssentiel(camp.personnage, Boolean(s.combat)),
      derniersJets(s)),
    h("div", { class: "suivi" }, leJournal(s), lesObjectifs(s)),
    h("a", { class: "lien", href: lien(camp.id, "scenarios", s.id) }, "Carnet du scénario"));
}
function vueCalme(s) {
  const ici = camp.lieux.find(l => l.id === s.lieu_id), presents = enScene(s), echeances = camp.temps?.echeances || [];
  return h("section", { class: "calme" + (vuesDuLieu(ici).length ? " avec-carte" : ""), "aria-label": "La scène" },
    ici?.image && h("a", { href: lien(camp.id, "lieux", ici.id) }, h("img", { class: "panorama", src: ici.image, alt: `Vue : ${ici.nom}` })),
    s.scene ? h("p", { class: "recit" }, s.scene) : s.precedemment && h("p", { class: "recit" }, s.precedemment),
    carteScene(s, ici),
    presents && [h("h2", {}, "Avec toi"), presents],
    echeances.length > 0 && [h("h2", {}, "Le temps presse"), h("ul", { class: "objectifs" }, echeances.map(e =>
      h("li", {}, h("span", {}, e.texte), h("span", { class: "en-cours" }, e.reste))))]);
}
/* Autour du lieu de la scène : ses autres étages connus, et la ville où il est. Le joueur passe de l'un à l'autre. */
const villeDe = l => l && camp.lieux.find(v => v.ville && (v.id === l.id || v.ville.quartiers.some(q => q.lieux?.some(x => x.id === (l.etage_de || l.id)))));
function etagesDe(l) {
  const base = l.etage_de || l.id, rang = x => x.id === base ? 1 : Number(x.id.slice(base.length + 1)) || 99;
  return camp.lieux.filter(x => x.plan && (x.id === base || x.etage_de === base)).sort((a, b) => rang(a) - rang(b));
}
function vuesDuLieu(l) {
  if (!l) return [];
  const etages = etagesDe(l), cite = villeDe(l);
  return [...etages.map(x => [x.id, x.nom, x]), ...(cite && !etages.includes(cite) ? [[cite.id, cite.nom, cite]] : [])];
}
let vueChoisie = null;   // {ici, voir} : ce que le joueur regarde, tant que son personnage ne change pas de lieu
function carteScene(s, ici) {
  const vues = vuesDuLieu(ici);
  if (!vues.length) return null;
  if (vueChoisie?.ici !== ici.id) vueChoisie = { ici: ici.id, voir: ici.id };
  const [voir, nom, l] = vues.find(([id]) => id === vueChoisie.voir) || vues[0];
  const onglets = vues.length > 1 && h("div", { class: "vues-lieu", role: "group", "aria-label": "Plans" }, vues.map(([id, titre]) => {
    const b = h("button", { type: "button", "aria-pressed": String(id === voir) }, titre);
    b.addEventListener("click", () => { vueChoisie.voir = id; afficher(); });
    return b;
  }));
  return h("div", {}, onglets, voir === ici.id && l.plan ? planScene(s, l) : h("div", { class: "plan-combat" }, l.plan ? dessinerPlan(l.plan, nom) : dessinerVille(l)));
}
/** Ce que le joueur touche sur un plan devient une phrase dans sa saisie, qu'il reste libre de changer. */
const proposer = phrase => window.Meneur?.proposer(phrase);   // sans conversation (.sans-ia), style.css cache ces boutons
/* Une porte vers une pièce inconnue : « ? », à toucher pour dire à Hemji qu'on y va. */
function passages(p, X, Y, e) {
  return p.portes.filter(d => d.inconnu).map(d => {
    const pres = q => d.sens === "v" ? (d.x === q.x || d.x === q.x + q.l) && d.y > q.y && d.y < q.y + q.h : (d.y === q.y || d.y === q.y + q.h) && d.x > q.x && d.x < q.x + q.l;
    const q = p.pieces.find(x => x.id === p.ici && pres(x)) || p.pieces.find(pres);
    if (!q) return null;
    const cote = d.sens === "v" ? (d.x === q.x ? "ouest" : "est") : d.y === q.y ? "nord" : "sud", r = Math.max(13, Math.min(24, e * .5));
    const phrase = `Je prends le passage côté ${cote}${q.id === p.ici || !q.nom ? "" : ` (${q.nom})`}.`;
    const g = trace("g", { class: "passage", role: "button", tabindex: 0, "aria-label": phrase }, trace("title", {}, "Passage inexploré"),
      trace("circle", { cx: X(d.x), cy: Y(d.y), r }), trace("text", { x: X(d.x), y: Y(d.y) + r * .36, "font-size": r * 1.3 }, "?"));
    g.addEventListener("click", () => proposer(phrase));
    g.addEventListener("keydown", v => { if (v.key === "Enter" || v.key === " ") { v.preventDefault(); proposer(phrase); } });
    return g;
  }).filter(Boolean);
}
/* La ville, par quartiers. Toucher un quartier ou une épingle dit ce que c'est, et propose d'y aller. */
let choixVille = null;   // {ville, quartier, lieu}
function dessinerVille(l) {
  const choix = choixVille?.ville === l.id ? choixVille : null;
  const svg = VillePlan.dessiner(l.ville, choix, (q, x) => {
    choixVille = { ville: l.id, quartier: q.connu === false ? null : q.id, lieu: x?.id, inconnu: q.connu === false };
    afficher();
  });
  svg.classList.add("plan");
  svg.setAttribute("aria-label", `Carte : ${l.nom}`);
  const q = choix && l.ville.quartiers.find(x => x.id && x.id === choix.quartier), x = q?.lieux.find(y => y.id === choix.lieu);
  const ici = l.ville.ici || {}, dedans = l.ville.quartiers.find(y => y.id && y.id === ici.quartier);
  const aller = phrase => {
    const b = h("button", { type: "button", class: "y-aller" }, "Y aller");
    b.addEventListener("click", () => proposer(phrase));
    return Boolean(enCours()) && b;
  };
  const village = l.ville.style === "village";
  return h("div", {}, zoomer(svg, ["ville", l.nom]), h("div", { class: "commandes-carte", role: "status" },
    x ? [h("p", {}, h("strong", {}, x.nom), !village && `, ${q.nom}`), ici.lieu !== x.id && aller(`Je vais à cet endroit : ${x.nom}.`),
      camp.lieux.some(y => y.id === x.id) && h("a", { class: "lien", href: lien(camp.id, "lieux", x.id) }, "Voir le lieu")]
      : q && !village ? [h("p", {}, h("strong", {}, q.nom), q.lieux.length > 0 && ` : ${q.lieux.map(y => y.nom).join(", ")}`), ici.quartier !== q.id && aller(`Je vais dans ce quartier : ${q.nom}.`)]
      : choix?.inconnu ? [h("p", {}, "Un quartier que tu ne connais pas encore."), aller("J'explore un quartier que je ne connais pas encore.")]
      : h("p", { class: "discret" }, dedans && !village ? `Tu es ici : ${dedans.nom}.` : "Touche un endroit de la carte.")));
}
/** Hors combat : le plan du lieu, avec le personnage et ceux qui sont dans la scène, sans cases ni déplacement. */
const CAMP_DU_CERCLE = { proche: "allié", allie: "allié", adversaire: "ennemi" };
function planScene(s, ici) {
  const p = { ...ici.plan, mode: "zones", nom: ici.nom }, position = { piece: p.ici };
  const fiches = new Map((s.presents || []).map(id => [id, camp.pnj.find(f => f.id === id)]).filter(([, f]) => f));
  if (camp.personnage) fiches.set("pj", camp.personnage);
  const combattants = !p.ici ? [] : [...fiches].map(([id, f]) => ({ id, nom: f.nom, camp: CAMP_DU_CERCLE[f.cercle] || "neutre", effets: [], position }));
  return planCombat({ plan: p, combattants }, id => fiches.get(id), true);
}
/* Le personnage en bref : jauges, puis ce que le jeu déclare dans « essentiel » (jeu.json). */
function vueEssentiel(f, combat) {
  const { etat = [], listes = [] } = camp.jeu.essentiel || {};
  const jauges = Object.values(camp.jeu.jauges || {}).filter(j => j.max && lire(f, j.max) > 0 && lire(f, j.valeur) != null);
  const bref = [...etat.map(([k, v]) => [k, remplir(v, f)]).filter(([, v]) => v), ...Object.entries(f.compteurs || {}).map(([n, c]) => [n, `${c.reste} / ${c.max}`])];
  return h("section", { class: "essentiel panneau", "aria-label": "Ton personnage" },
    h("a", { class: "moi", href: lien(camp.id, "personnage") }, portrait(f), h("div", {}, h("h2", {}, f.nom),
      h("p", { class: "discret" }, enchainer((camp.jeu.fiche?.resume || []).map(m => remplir(m, f)))))),
    jauges.map(j => {
      const v = lire(f, j.valeur), max = lire(f, j.max);
      return h("div", { class: "jauge" + (j === camp.jeu.jauges[camp.jeu.jauge_astre] ? " vitale" : "") }, h("span", {}, j.nom), h("strong", {}, `${v} / ${max}`),
        h("progress", { value: Math.max(0, v), max, "aria-hidden": "true" }));
    }),
    f.presentation?.alerte && h("p", { class: "erreur" }, f.presentation.alerte),
    bref.length > 0 && paires(bref),
    listes.filter(l => combat || !l.combat).flatMap(l => {
      const lignes = lignesDe(f, l);
      return !lignes.length ? [] : [h("h3", {}, l.titre), h("ul", { class: "bref" }, lignes.map(([nom, valeur, note]) =>
        h("li", { title: note }, h("span", {}, nom), valeur && h("strong", {}, valeur))))];
    }),
    h("a", { class: "lien", href: lien(camp.id, "personnage") }, "Fiche complète"));
}
/** Une liste de « essentiel » : objets, textes ou scores (les meilleurs d'abord). */
function lignesDe(f, l) {
  const v = lire(f, l.champ);
  if (!plein(v)) return [];
  if (Array.isArray(v)) return v.map(o => typeof o === "object"
    ? [remplir(l.format || "{nom}", o), enchainer((l.details || []).map(m => remplir(m, o))), o.notes] : [String(o)]).slice(0, l.nombre);
  // « 7+ » vaut un peu plus que 7.
  const rang = x => (parseFloat(x) || 0) + (/\d\+$/.test(x) ? .5 : 0);
  return Object.entries(v).sort((a, b) => rang(b[1]) - rang(a[1])).slice(0, l.nombre)
    .map(([k, x]) => [nommer(k), l.signe && x >= 0 ? `+${x}` : String(x)]);
}
/** L'en-tête, en jeu : où l'on est, quand, et pourquoi. */
function situer(s) {
  const zone = document.getElementById("situation"), menu = document.getElementById("menu");
  document.body.classList.toggle("en-jeu", Boolean(s));
  zone.hidden = menu.hidden = !s;
  if (!s) return;
  const buts = (s.objectifs || []).filter(o => !o.etat || o.etat === "en cours").map(o => o.texte);
  zone.replaceChildren(h("strong", {}, s.lieu || s.titre), ...[s.date_univers && h("span", {}, s.date_univers),
    buts.length > 0 && h("span", { class: "but", title: buts.join("\n") }, `Objectif : ${buts[0]}${buts.length > 1 ? ` (+${buts.length - 1})` : ""}`)].filter(Boolean));
}
/* Sur téléphone (agent.css) : la conversation est la page « Jouer », le plan ou la scène s'y déplie, la navigation est en bas. */
const ICONES = { jouer: "M4 5h16v11H9l-5 4z", perso: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8M4 21c0-5 3-7 8-7s8 2 8 7", carnet: "M5 4h12a2 2 0 0 1 2 2v14H7a2 2 0 0 1-2-2zM9 9h6M9 13h6",
  plus: "M5 12h.01M12 12h.01M19 12h.01", campagnes: "M4 6h16M4 12h16M4 18h16" };
let parlerAccueil = false;   // sans campagne ouverte : la conversation au lieu de la liste
const carteOuverte = () => localStorage.getItem("hemji.carte") === "1";
function telephone(id, vue) {
  const s = id && enCours(), f = camp?.personnage;
  const compte = !id && vue === "compte";
  document.body.classList.toggle("parler", id ? Boolean(camp) && !vue : parlerAccueil && !compte);
  document.body.classList.toggle("carte-ouverte", Boolean(s) && carteOuverte());
  const bouton = (icone, nom, actif, href, action) => {
    const e = h(href ? "a" : "button", { ...(href ? { href } : { type: "button" }), "aria-current": actif && "page" }, trace("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" }, trace("path", { d: ICONES[icone] })), nom);
    if (action) e.addEventListener("click", action);
    return e;
  };
  const accueil = oui => () => { parlerAccueil = oui; if (oui) document.body.classList.remove("sans-ia"); if (compte) location.hash = ""; else telephone("", ""); };
  document.getElementById("bas").replaceChildren(...(camp ? [
    bouton("jouer", "Jouer", !vue, lien(camp.id)),
    f && bouton("perso", "Perso", vue === "personnage", lien(camp.id, "personnage")),
    bouton("carnet", "Carnet", vue === "scenarios" || vue === "campagne", s ? lien(camp.id, "scenarios", s.id) : lien(camp.id, "campagne")),
    bouton("plus", "Plus", !["", "personnage", "scenarios", "campagne"].includes(vue), null, () => ouvrirMenu(!document.body.classList.contains("menu-ouvert"))),
  ] : JOUEUR ? [bouton("campagnes", "Campagnes", true, "#")] : [bouton("campagnes", "Campagnes", !parlerAccueil && !compte, null, accueil(false)), bouton("jouer", "Hemji", parlerAccueil && !compte, null, accueil(true))]).filter(Boolean));
  const bande = document.getElementById("bande");
  bande.hidden = !s;
  if (!s) return;
  const j = camp.jeu.jauges?.[camp.jeu.jauge_astre], max = j && f && lire(f, j.max);
  const nom = !s.combat ? (camp.lieux.find(l => l.id === s.lieu_id && (l.plan || l.ville)) ? "Plan" : "Scène") : s.combat.plan ? "Plan" : "Combat";
  const carte = h("button", { type: "button", class: "deplier-carte", "aria-expanded": String(carteOuverte()), "aria-controls": "page" }, nom);
  carte.addEventListener("click", () => {
    localStorage.setItem("hemji.carte", carteOuverte() ? "" : "1");
    telephone(id, vue);
    page.scrollTo(0, 0);
  });
  bande.replaceChildren(...[h("strong", {}, f ? f.nom.split(" ")[0] : s.titre),
    max > 0 && h("progress", { value: Math.max(0, lire(f, j.valeur)), max, "aria-label": j.nom }),
    max > 0 && h("span", {}, `${lire(f, j.valeur)}/${max}`),
    s.combat?.tour === "pj" && h("span", { class: "a-lui" }, "À toi"), carte].filter(Boolean));
}
/* Les jets publics, pour que la conversation les montre à leur place (agent.js). */
function annoncerJets() {
  const jets = (camp?.scenarios || []).flatMap(s => s.jets.filter(j => !Des.enAttente(camp.id, s.id, j.n)).map(j => {
    const ton = tonJet(j), [signe, issue] = SIGNES[ton] || [], verdict = j.animation?.verdict;
    return { cle: `${camp.id}/${s.id}/${j.n}`, n: j.n, texte: j.texte, titre: titreJet(j), ton, signe, issue: verdict?.toLowerCase().startsWith(issue?.toLowerCase()) ? verdict : [issue, verdict].filter(Boolean).join(" : ") };
  }));
  window.jetsPublics = jets.sort((a, b) => a.n - b.n);   // gardés : la conversation peut se charger après
  dispatchEvent(new Event("hemji:jets"));
}
function ouvrirMenu(oui) {
  document.body.classList.toggle("menu-ouvert", oui);
  document.getElementById("menu").setAttribute("aria-expanded", String(oui));
}
document.addEventListener("click", e => { if (!e.target.closest("#sections, #menu, #bas")) ouvrirMenu(false); });
document.getElementById("menu").addEventListener("click", () => ouvrirMenu(!document.body.classList.contains("menu-ouvert")));

/* ---------- Combat ---------- */
function vueCombat(k, enJeu) {
  const fiche = id => id === "pj" ? camp.personnage : camp.pnj.find(f => f.id === id);
  const vitale = camp.jeu.jauges[camp.jeu.jauge_astre];
  return h("section", { class: "combat" + (k.plan ? " avec-plan" : ""), "aria-label": "Combat en cours" },
    h("div", { class: "combat-tete" }, h("h2", {}, k.titre), h("strong", {}, k.round ? `Round ${k.round}` : "Le combat va commencer")),
    h("div", { class: "combat-corps" }, k.plan && planCombat(k, fiche),
    h("ol", {}, k.combattants.map(x => {
      const f = fiche(x.id), moi = x.id === "pj" && f;
      return relier(x.id, h("li", { class: [x.id === k.tour && "tour", x.sorti && "sorti", campDe(x)].filter(Boolean).join(" "), "aria-current": x.id === k.tour && "step" },
        portrait(f || { nom: x.nom }),
        h("div", {}, h("h3", {}, x.nom),
          !(moi && enJeu) && h("p", { class: "discret" }, moi ? `${vitale.nom} ${lire(f, vitale.valeur)} / ${lire(f, vitale.max)}` : enchainer(x.camp, x.etat)),
          moi && !enJeu && Object.entries(f.compteurs || {}).map(([n, c]) => h("p", { class: "discret" }, `${n} ${c.reste} / ${c.max}`)),
          x.effets.length > 0 && h("p", { class: "en-cours" }, enchainer(x.effets.map(e => e.texte + (e.rounds === "tour" ? " (jusqu'à son prochain tour)" : e.rounds ? ` (${e.rounds} round${e.rounds > 1 ? "s" : ""})` : ""))))),
        x.id === k.tour && h("span", { class: "a-lui" }, x.id === "pj" ? "À toi" : "Agit")));
    }))));
}
/** Une ligne survolée montre son pion, et l'inverse. */
function relier(id, e) {
  const montrer = oui => document.querySelectorAll(`.combat [data-qui="${CSS.escape(id)}"]`).forEach(x => x.classList.toggle("montre", oui));
  e.setAttribute("data-qui", id);
  e.addEventListener("mouseenter", () => montrer(true));
  e.addEventListener("mouseleave", () => montrer(false));
  return e;
}

/* ---------- Lieux ---------- */
const contourPiece = (q, classe, X, Y, e, d) => q.forme ? d.forme(q, { class: classe }) : q.rond
  ? trace("ellipse", { class: classe, cx: X(q.x + q.l / 2), cy: Y(q.y + q.h / 2), rx: q.l * e / 2, ry: q.h * e / 2 })
  : trace("rect", { class: classe, x: X(q.x), y: Y(q.y), width: q.l * e, height: q.h * e });
function dessinerPlan(p, nom) {
  const x0 = Math.min(...p.pieces.map(q => q.x)), y0 = Math.min(...p.pieces.map(q => q.y));
  const L = Math.max(...p.pieces.map(q => q.x + q.l)) - x0, H = Math.max(...p.pieces.map(q => q.y + q.h)) - y0;
  // Tout est ramené à 1000 unités de large, pour des traits et des lettres de taille constante.
  const e = 1000 / Math.max(L, H), X = x => (x - x0) * e, Y = y => (y - y0) * e;
  const d = DecorPlan.decor(p, camp.jeu, { X, Y, e, cases: camp.jeu.plan?.mode === "cases" });
  return d.habiller(zoomer(trace("svg", { class: "plan", viewBox: d.cadre, role: "img", "aria-label": `Plan : ${nom}` },
    ...d.fond, ...p.pieces.filter(q => q.id === p.ici).map(q => contourPiece(q, "piece ici", X, Y, e, d)), ...d.dessus, ...d.noms), ["lieu", nom]));
}
/* Zoom et déplacement d'un plan : molette, pincement, glissement, ou boutons. La vue est gardée quand la page se redessine. */
const vuesPlans = new Map(), ZOOM_MAX = 6;
function zoomer(svg, cle) {
  const cadre = svg.getAttribute("viewBox"), [x0, y0, L, H] = cadre.split(" ").map(Number);
  // Une pièce découverte change le cadre, donc l'échelle : la vue repart de l'ensemble.
  const nom = JSON.stringify([camp.id, cle, cadre]), v = vuesPlans.get(nom) || { k: 1, x: x0, y: y0 };
  vuesPlans.set(nom, v);
  const poser = () => {
    const l = L / v.k, h = H / v.k;
    v.x = Math.min(x0 + L - l, Math.max(x0, v.x));
    v.y = Math.min(y0 + H - h, Math.max(y0, v.y));
    svg.setAttribute("viewBox", `${v.x} ${v.y} ${l} ${h}`);
    svg.classList.toggle("proche", v.k > 1);
  };
  const point = (x, y) => new DOMPoint(x, y).matrixTransform(svg.getScreenCTM().inverse());
  /** Le point `p` du plan reste où il est à l'écran. */
  const approcher = (facteur, p = { x: v.x + L / v.k / 2, y: v.y + H / v.k / 2 }) => {
    const k = Math.min(ZOOM_MAX, Math.max(1, v.k * facteur)), r = v.k / k;
    Object.assign(v, { k, x: p.x - (p.x - v.x) * r, y: p.y - (p.y - v.y) * r });
    poser();
  };
  const glisser = (de, a) => {
    const p = point(...de), q = point(...a);
    v.x -= q.x - p.x;
    v.y -= q.y - p.y;
    poser();
  };
  svg.addEventListener("wheel", e => {
    if (v.k === 1 && e.deltaY >= 0) return;   // déjà en entier : la page défile
    e.preventDefault();
    const pas = e.deltaY * (e.deltaMode ? 30 : 1);
    approcher(Math.exp(-Math.max(-120, Math.min(120, pas)) * (e.ctrlKey ? .01 : .002)), point(e.clientX, e.clientY));
  }, { passive: false });
  const doigts = new Map();
  let depart = null, glisse = false;
  svg.addEventListener("pointerdown", e => {
    if (e.button) return;
    if (!doigts.size) { depart = [e.clientX, e.clientY]; glisse = false; }
    doigts.set(e.pointerId, [e.clientX, e.clientY]);
  });
  svg.addEventListener("pointermove", e => {
    const avant = doigts.get(e.pointerId), ici = [e.clientX, e.clientY];
    if (!avant) return;
    if (e.pointerType === "mouse" && !e.buttons) return doigts.delete(e.pointerId);   // relâché hors du plan
    // Un toucher qui tremble reste un toucher : le pion doit pouvoir bouger.
    if (!glisse && doigts.size === 1 && (v.k === 1 || Math.hypot(ici[0] - depart[0], ici[1] - depart[1]) < 6)) return;
    if (!glisse) { glisse = true; for (const d of doigts.keys()) svg.setPointerCapture(d); }
    const autre = [...doigts].find(([d]) => d !== e.pointerId)?.[1];
    doigts.set(e.pointerId, ici);
    if (!autre) return glisser(avant, ici);
    const milieu = p => [(p[0] + autre[0]) / 2, (p[1] + autre[1]) / 2], ecart = p => Math.max(1, Math.hypot(p[0] - autre[0], p[1] - autre[1]));
    glisser(milieu(avant), milieu(ici));
    approcher(ecart(ici) / ecart(avant), point(...milieu(ici)));
  });
  for (const fin of ["pointerup", "pointercancel"]) svg.addEventListener(fin, e => doigts.delete(e.pointerId));
  // Deux doigts pincent le plan ; un seul fait défiler la page tant que le plan est vu en entier.
  svg.addEventListener("touchmove", e => { if (e.cancelable && (e.touches.length > 1 || v.k > 1)) e.preventDefault(); }, { passive: false });
  svg.addEventListener("dragstart", e => e.preventDefault());
  // La fin d'un glissement n'est pas un clic sur une case.
  svg.addEventListener("click", e => { if (glisse) { e.stopPropagation(); e.preventDefault(); glisse = false; } }, true);
  const bouton = (signe, nom, action) => {
    const b = h("button", { type: "button", "aria-label": nom, title: nom }, signe);
    b.addEventListener("click", action);
    return b;
  };
  poser();
  return h("div", { class: "vue-plan" }, svg, h("div", { class: "zoom" }, bouton("+", "Agrandir le plan", () => approcher(1.5)),
    bouton("−", "Réduire le plan", () => approcher(1 / 1.5)), bouton("⤢", "Voir tout le plan", () => approcher(0))));
}

/* Plan d'un combat : les pions sur les pièces découvertes. Positions, chemins et cases accessibles viennent du serveur. */
const CAMPS = { "allié": ["allie", "Alliés"], ennemi: ["ennemi", "Adversaires"], neutre: ["neutre", "Neutres"] };
const campDe = x => x.id === "pj" ? "pj" : (CAMPS[x.camp] || CAMPS.neutre)[0];
const initiales = nom => (nom[0] || "?").toUpperCase() + (nom.match(/\d+$/)?.[0] || "");
function planCombat(k, fiche, calme = false) {
  const p = k.plan, cases = p.mode === "cases";
  // Un fuyard quitte le plan ; un corps y reste.
  const poses = k.combattants.filter(x => x.position && x.etat !== "sorti du combat");
  const x0 = Math.min(...p.pieces.map(q => q.x)), y0 = Math.min(...p.pieces.map(q => q.y));
  const L = Math.max(...p.pieces.map(q => q.x + q.l)) - x0, H = Math.max(...p.pieces.map(q => q.y + q.h)) - y0;
  const e = 1000 / Math.max(L, H), X = x => (x - x0) * e, Y = y => (y - y0) * e;
  const { rayon, places } = cases
    ? { rayon: e * .42, places: new Map(poses.map(x => [x, [X(x.position.x + .5), Y(x.position.y + .5)]])) }
    : repartir(p, poses, X, Y, e);
  const accessibles = new Set((p.accessibles || []).map(String));
  const aMoi = Boolean(p.a_toi) && !JOUEUR, voisines = aMoi ? p.voisines || [] : [];
  // Un trajet proposé ne vaut que pour la situation où il a été demandé.
  const situation = JSON.stringify([camp.id, k.round, k.tour, k.combattants.map(x => x.position)]);
  if (visee && visee.situation !== situation) visee = null;
  const touchable = (e, vers, nom) => {
    e.setAttribute("role", "button");
    e.setAttribute("tabindex", "0");
    e.setAttribute("aria-label", nom);
    e.setAttribute("data-vers", vers);
    e.classList.add("touchable");
    if (visee?.vers === vers) e.classList.add("visee");
    e.addEventListener("click", () => viserCarte(vers, nom, situation));
    e.addEventListener("keydown", v => { if (v.key === "Enter" || v.key === " ") { v.preventDefault(); viserCarte(vers, nom, situation); } });
    return e;
  };
  const d = DecorPlan.decor(p, camp.jeu, { X, Y, e, cases: camp.jeu.plan?.mode === "cases", occupes: [...places.values()].map(([x, y]) => [x - rayon, y - rayon, 2 * rayon, 2 * rayon]) });
  const quadrillage = q => Array.from({ length: q.l * q.h }, (_, i) => [q.x + i % q.l, q.y + Math.floor(i / q.l)])
    .filter(([x, y]) => accessibles.has(`${x},${y}`) || DecorPlan.dedans(q, x + .5, y + .5))
    .map(([x, y]) => {
      const vers = `${x},${y}`, ouverte = accessibles.has(vers);
      const c = trace("rect", { class: "case" + (ouverte ? " accessible" : ""), x: X(x), y: Y(y), width: e, height: e });
      return ouverte && aMoi ? touchable(c, vers, `Aller en ${vers}`) : c;
    });
  const pion = x => {
    const [cx, cy] = places.get(x), f = fiche(x.id), r = rayon;
    return relier(x.id, trace("g", { class: ["pion", campDe(x), x.id === k.tour && "tour", x.sorti && "sorti"].filter(Boolean).join(" ") },
      trace("title", {}, enchainer(x.nom, x.id === "pj" ? "ton personnage" : x.camp, x.id !== "pj" && x.etat)),
      ...(x.id === k.tour ? [trace("circle", { class: "halo", cx, cy, r: r * 1.16 })] : []),
      trace("circle", { class: "ombre", cx: cx + r * .1, cy: cy + r * .17, r: r * 1.06 }),
      trace("circle", { class: "fond", cx, cy, r }),
      ...(f?.portrait
        ? [trace("image", { href: f.portrait, x: cx - r, y: cy - r, width: 2 * r, height: 2 * r, "clip-path": "url(#rond-pion)", preserveAspectRatio: "xMidYMin slice" })]
        : [trace("text", { x: cx, y: cy + r * .32, "font-size": r * .9 }, initiales(x.nom))]),
      trace("circle", { class: "anneau", cx, cy, r, "stroke-width": Math.max(3, r * .13) })));
  };
  const dessin = trace("svg", { class: `plan ${p.mode}`, viewBox: d.cadre, role: aMoi ? "group" : "img",
    "aria-label": `${calme ? "Plan" : "Plan du combat"}${p.nom ? ` : ${p.nom}` : ""}. ${poses.map(x => `${x.nom} : ${p.pieces.find(q => q.id === x.position.piece)?.nom || x.position.piece}`).join(", ")}` },
    trace("defs", {}, trace("clipPath", { id: "rond-pion", clipPathUnits: "objectBoundingBox" }, trace("circle", { cx: .5, cy: .5, r: .5 }))),
    ...d.fond,
    ...p.pieces.map(q => {
      const c = contourPiece(q, "piece" + (!cases && q.id === p.ici ? " ici" : ""), X, Y, e, d);
      return voisines.includes(q.id) ? touchable(c, q.id, `Aller : ${q.nom || q.id}`) : c;
    }),
    ...(cases ? p.pieces.flatMap(q => q.forme ? [trace("g", { "clip-path": d.decoupe(q) }, ...quadrillage(q))] : quadrillage(q)) : []),
    ...d.dessus,
    ...(visee?.chemin || p.chemin ? [trace("polyline", { class: "chemin", points: (visee?.chemin || p.chemin).map(([x, y]) => `${X(x + .5)},${Y(y + .5)}`).join(" ") })] : []),
    ...[...poses].sort((a, b) => b.sorti - a.sorti).map(pion),
    // Les noms par-dessus les pions, sans gêner le survol.
    ...d.noms, ...(calme ? passages(p, X, Y, e) : []));
  const camps = [["pj", "Toi"], ...Object.values(CAMPS)].filter(([c]) => poses.some(x => campDe(x) === c));
  const taille = h("button", { type: "button", class: "taille-plan", "aria-pressed": String(planGrand()) }, planGrand() ? "Réduire" : "Agrandir");
  taille.addEventListener("click", () => { localStorage.setItem("hemji.plan", planGrand() ? "" : "grand"); afficher(); });
  return d.habiller(h("div", { class: "plan-combat" + (planGrand() ? " grand" : "") }, zoomer(dessin, [calme ? "scene" : "combat", p.nom, calme && p.ici]),
    aMoi ? (accessibles.size > 0 || voisines.length > 0) && commandesCarte(cases, k.round)
      : accessibles.size > 0 && !JOUEUR && h("p", { class: "commandes-carte discret" }, "Tu pourras toucher la carte quand ce sera ton tour."),
    h("p", { class: "legende-plan discret" }, camps.map(([c, nom]) => h("span", { class: `camp ${c}` }, nom)),
      p.reste && h("span", { class: "camp portee" }, `Où tu peux aller (${p.reste})`), taille)));
}
const planGrand = () => localStorage.getItem("hemji.plan") === "grand";
/* Le joueur déplace son pion : il touche une case ou une pièce, voit le trajet, puis confirme : le bouton, ou la même case. */
let visee = null;   // {vers, nom, situation, pret, chemin, distance, erreur, envoi}
async function demanderCarte(vers, essai) {
  const r = await fetch(`/api/campagnes/${encodeURIComponent(camp.id)}/combat/deplacer`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ vers, essai }) });
  const corps = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(corps.erreur || `Erreur ${r.status}.`);
  return corps;
}
/** Redessine sans perdre la place du clavier sur la carte. */
function redessinerCarte(vers) {
  afficher();
  if (vers) document.querySelector(`.plan-combat [data-vers="${CSS.escape(vers)}"]`)?.focus({ preventScroll: true });
}
async function viserCarte(vers, nom, situation) {
  if (visee?.envoi) return;
  if (visee?.pret && visee.vers === vers) return allerCarte();
  const v = visee = { vers, nom, situation };
  redessinerCarte(vers);
  try {
    const r = await demanderCarte(vers, true);
    Object.assign(v, { pret: true, chemin: r.chemin, distance: r.distance });
  } catch (e) { v.erreur = e.message; }
  if (visee === v) redessinerCarte(vers);   // sinon, une autre case a été touchée entre-temps
}
async function allerCarte() {
  const v = visee;
  if (!v?.pret || v.envoi) return;
  // Hemji écrit peut-être le combat en ce moment même.
  if (window.Meneur?.occupe()) { v.erreur = "Attends que Hemji ait fini de répondre."; return redessinerCarte(); }
  Object.assign(v, { envoi: true, erreur: null });
  redessinerCarte();
  try {
    await demanderCarte(v.vers, false);
    window.Meneur?.carteTouchee();
    visee = null;
    await actualiser();
  } catch (e) {
    Object.assign(v, { envoi: false, erreur: e.message });
    redessinerCarte();
  }
}
function commandesCarte(cases, round) {
  const v = visee;
  const bouton = (nom, action, attributs) => {
    const b = h("button", { type: "button", ...attributs }, nom);
    b.addEventListener("click", action);
    return b;
  };
  return h("div", { class: "commandes-carte", role: "status" },
    v?.erreur && h("p", { class: "erreur" }, v.erreur),
    v?.pret ? [bouton(cases ? `Y aller (${v.distance})` : v.nom, allerCarte, { disabled: v.envoi && "disabled" }),
      bouton("Annuler", () => { visee = null; redessinerCarte(); }, { class: "annuler", disabled: v.envoi && "disabled" })]
      : !v && h("p", { class: "discret" }, `${round ? "À toi : touche" : "Touche"} une ${cases ? "case colorée" : "pièce voisine"} pour t'y déplacer. Pour une pièce encore inconnue, dis-le à Hemji.`));
}
/** Sans mesure : range les pions dans leur pièce, sans se chevaucher ni couvrir le nom ou les obstacles. */
function repartir(p, poses, X, Y, e) {
  const groupes = p.pieces.map(q => ({ q, pions: poses.filter(x => x.position.piece === q.id && x.position.x == null) }));
  const fixes = poses.filter(x => x.position.x != null).map(x => [x, [X(x.position.x), Y(x.position.y)]]);
  const rang = x => ["pj", "allie", "neutre", "ennemi"].indexOf(campDe(x));
  for (let r = 46; ; r -= 3) {
    const places = new Map(fixes), dernier = r <= 13;
    const tient = groupes.every(({ q, pions }) => {
      if (!pions.length) return true;
      const g = X(q.x), haut = Y(q.y) + (q.nom ? Math.min(50, q.h * e * .36) : 0), l = q.l * e, bas = Y(q.y) + q.h * e, pas = 2.35 * r;
      const nx = Math.max(1, Math.floor((l - 12) / pas)), ny = Math.max(1, Math.floor((bas - haut - 8) / pas));
      const mx = g + l / 2, my = (haut + bas) / 2, libres = [];
      for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
        const cx = mx + (i - (nx - 1) / 2) * pas, cy = my + (j - (ny - 1) / 2) * pas;
        const gene = (p.obstacles || []).some(o => cx + r > X(o.x) && cx - r < X(o.x + o.l) && cy + r > Y(o.y) && cy - r < Y(o.y + o.h))
          || p.reperes.some(o => Math.hypot(cx - X(o.x), cy - Y(o.y)) < r + 12)
          || fixes.some(([, [a, b]]) => Math.hypot(cx - a, cy - b) < 2 * r)
          || !DecorPlan.dedans(q, q.x + (cx - g) / e, q.y + (cy - Y(q.y)) / e)
          || (q.rond && Math.hypot((cx - mx) / (l / 2 - r), (cy - Y(q.y + q.h / 2)) / (q.h * e / 2 - r)) > 1);
        if (!gene || dernier) libres.push([cx, cy, Math.hypot(cx - mx, cy - my)]);
      }
      if (libres.length < pions.length && !dernier) return false;
      // Ton camp à gauche, les adversaires à droite.
      const choisies = libres.sort((a, b) => a[2] - b[2]).slice(0, pions.length).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
      [...pions].sort((a, b) => rang(a) - rang(b)).forEach((x, i) => places.set(x, choisies[i] || choisies[i % choisies.length]));
      return true;
    });
    if (tient) return { rayon: r, places };
  }
}
const vignette = l => l.image ? h("img", { class: "paysage", src: l.image, alt: `Vue : ${l.nom}` }) : h("div", { class: "paysage sans-portrait" }, l.nom[0]);
const grilleLieux = liste => h("div", { class: "lieux" }, liste.map(l => h("a", { href: lien(camp.id, "lieux", l.id) }, vignette(l), h("h2", {}, l.nom))));
function vueLieux(id) {
  if (!id) return camp.lieux.length ? h("div", {}, h("h1", {}, "Lieux"), grilleLieux(camp.lieux.filter(l => !l.etage_de || !camp.lieux.some(x => x.id === l.etage_de))))
    : vide("Aucun lieu", "Les endroits que tu découvriras apparaîtront ici, avec leur illustration et parfois leur plan.");
  const l = camp.lieux.find(x => x.id === id);
  if (!l) return vide("Lieu inconnu", "Tu n'as pas encore découvert cet endroit.");
  return h("div", {}, h("a", { class: "retour", href: lien(camp.id, "lieux") }, "Tous les lieux"),
    l.image && h("img", { class: "panorama", src: l.image, alt: `Vue : ${l.nom}` }),
    h("h1", {}, l.nom), h("p", { class: "recit scene" }, l.description),
    l.ville && h("section", { class: "partie" }, h("h2", {}, l.ville.style === "village" ? "Le village" : "La ville"), dessinerVille(l)),
    l.plan && h("section", { class: "partie" }, h("h2", {}, "Plan"),
      etagesDe(l).length > 1 && h("p", { class: "vues-lieu" }, etagesDe(l).map(x => h("a", { class: "lien", href: lien(camp.id, "lieux", x.id), "aria-current": x.id === l.id && "page" }, x.nom))),
      dessinerPlan(l.plan, l.nom)),
    l.carte && h("section", { class: "partie" }, h("h2", {}, "Vue de dessus"), h("img", { class: "plan", src: l.carte, alt: `Carte : ${l.nom}` })));
}

/* ---------- Fiches ---------- */
function piste(cle, jauge, f) {
  const valeur = lire(f, jauge.valeur), max = jauge.max && lire(f, jauge.max);
  if (valeur == null || !(max > 0 && max <= 60)) return null;
  const reperes = f.presentation?.reperes?.[cle] || {};
  return h("div", { class: jauge.points },
    h("div", { class: "piste-titre" }, h("strong", {}, jauge.nom), h("span", {}, `${valeur} / ${max}`)),
    h("ul", { class: "points", "aria-hidden": "true" }, Array.from({ length: max }, (_, i) => max - i).map(i =>
      h("li", { class: i <= valeur ? "plein" : "perdu" }, h("i"), reperes[i]))));
}
const paires = l => h("dl", { class: "scores" }, l.map(([k, v, marque]) =>
  h("div", {}, h("dt", {}, k, marque && h("small", {}, ` ${marque}`)), h("dd", {}, String(v)))));
const TYPES = {
  scores: (f, d, v) => paires(Object.entries(v).map(([k, x]) => [nommer(k), x, d.marques && (f[d.marques] || []).includes(k) && d.marque])),
  liste: (f, d, v) => h("ul", { class: "liste" }, v.map(x => h("li", {}, String(x)))),
  objets: (f, d, v) => h("ul", { class: "liste" }, v.map(o => h("li", {}, h("strong", {}, remplir(d.format, o)), " ",
    enchainer((d.details || []).map(m => remplir(m, o))), d.note && remplir(d.note, o) && h("div", { class: "discret" }, remplir(d.note, o))))),
  recit: (f, d, v) => h("p", { class: "recit" }, String(v)),
  texte: (f, d, v) => h("p", {}, String(v)),
  valeurs(f, d) {
    const l = d.lignes.map(([k, v]) => [remplir(k, f), remplir(v, f)]).filter(([k, v]) => k && v);
    return l.length && paires(l);
  }
};
/* Biens marquants du PJ (vaisseau, domaine…). La clé est l'identifiant du lieu, qui fournit nom, image et description. */
const vuePossessions = f => Object.entries(f.possessions || {}).filter(([, p]) => p).map(([id, p]) => {
  const l = camp.lieux.find(x => x.id === id), nom = l?.nom || p.nom || id;
  const bord = (p.equipage || []).map(q => camp.pnj.find(x => x.id === q)).filter(Boolean);
  return h("section", { class: "panneau possession" },
    l?.image && h("a", { href: lien(camp.id, "lieux", id) }, h("img", { src: l.image, alt: nom, loading: "lazy" })),
    h("div", {}, h("h2", {}, [p.type, nom].filter(Boolean).join(" : ")),
      (p.description || l?.description) && h("p", { class: "recit" }, p.description || l.description),
      paires([...Object.entries(p.jauges || {}).map(([n, j]) => [n, `${j.reste} / ${j.max}`]), ...Object.entries(p.details || {})]),
      bord.length > 0 && h("p", {}, h("span", { class: "discret" }, "À bord : "),
        bord.flatMap((q, i) => [i > 0 && ", ", h("a", { href: lien(camp.id, "rencontres", q.id) }, q.nom)]))));
});
function vueFiche(f) {
  const modele = camp.jeu.fiche || {}, pnj = f !== camp.personnage;
  const blocs = (modele.blocs || []).filter(b => !(b.pj && pnj)).map(b => {
    const contenu = b.contenu.flatMap(d => {
      const v = d.champ && lire(f, d.champ);
      if (d.champ && (v == null || v === "" || (typeof v === "object" && !plein(v)))) return [];
      const e = TYPES[d.type]?.(f, d, v);
      return e ? [d.titre && h("h3", {}, d.titre), e] : [];
    });
    return contenu.length > 0 && h("section", { class: "panneau" }, h("h2", {}, b.titre), contenu);
  });
  return h("div", {},
    h("div", { class: "fiche-tete" }, portrait(f),
      h("div", {}, h("h1", {}, f.nom),
        h("p", { class: "identite" }, enchainer((modele.identite || []).map(m => remplir(m, f)))),
        pnj && h("p", { class: "identite" }, enchainer(f.relation, f.statut, f.lieu)),
        f.citation && h("p", { class: "citation" }, `« ${f.citation} »`),
        f.description && h("p", { class: "recit" }, f.description),
        f.presentation?.alerte && h("p", {}, h("strong", {}, f.presentation.alerte)),
        h("div", { class: "pistes" }, Object.entries(camp.jeu.jauges || {}).filter(([, j]) => j.points).map(([k, j]) => piste(k, j, f))))),
    vuePossessions(f),
    h("div", { class: "blocs" }, plein(f.compteurs) && h("section", { class: "panneau" }, h("h2", {}, "Munitions et charges"),
      paires(Object.entries(f.compteurs).map(([n, c]) => [n, `${c.reste} / ${c.max}`]))), blocs));
}
function vuePersonnage() {
  return camp.personnage ? vueFiche(camp.personnage)
    : vide("Pas encore de personnage", "Hemji t'aidera à en créer un, ou à choisir un personnage prêt à jouer.");
}
/* Cercle du PNJ (ce que le joueur croit de lui), puis importance de 5 à 1. Sans cercle : connaissance. */
const CERCLES = [["proche", "Alliés proches"], ["allie", "Alliés"], ["connaissance", "Connaissances"], ["adversaire", "Adversaires"]];
const absent = f => /mort|disparu/i.test(f.statut || "");
const cercle = f => { const i = CERCLES.findIndex(([c]) => c === f.cercle); return i < 0 ? 2 : i; };
const parImportance = liste => [...liste].sort((a, b) => cercle(a) - cercle(b) || absent(a) - absent(b)
  || (b.importance || 1) - (a.importance || 1) || a.nom.localeCompare(b.nom, "fr"));
const galerie = liste => h("div", { class: "galerie" }, liste.map(f =>
  h("a", { href: lien(camp.id, "rencontres", f.id), class: absent(f) && "absent" }, portrait(f),
    h("h2", {}, f.nom), h("p", { class: "discret" }, enchainer((camp.jeu.fiche?.resume || []).map(m => remplir(m, f)), f.relation, f.statut)))));
function vueRencontres(id) {
  if (id) {
    const f = camp.pnj.find(x => x.id === id);
    return h("div", {}, h("a", { class: "retour", href: lien(camp.id, "rencontres") }, "Toutes les rencontres"),
      f ? vueFiche(f) : vide("Personnage inconnu", "Tu n'as pas encore rencontré cette personne."));
  }
  if (!camp.pnj.length) return vide("Aucune rencontre", "Les personnages que tu croiseras apparaîtront ici, avec leur portrait et leur fiche.");
  return h("div", {}, h("h1", {}, "Rencontres"), CERCLES.map(([, titre], i) => {
    const membres = parImportance(camp.pnj.filter(f => cercle(f) === i));
    return membres.length > 0 && h("section", { class: "partie" }, h("h2", {}, titre), galerie(membres));
  }));
}

/* ---------- Chroniques ---------- */
function enLigne(texte) {
  return texte.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/).filter(Boolean).map(m =>
    m.length > 4 && m.startsWith("**") && m.endsWith("**") ? h("strong", {}, m.slice(2, -2))
      : m.length > 2 && m.startsWith("*") && m.endsWith("*") ? h("em", {}, m.slice(1, -1)) : m);
}
function markdown(texte) {
  return texte.replace(/\r/g, "").replace(/^(#{1,3} .*|---+|\*\*\*)$/gm, "\n$1\n").split(/\n\s*\n/).map(p => p.trim()).filter(Boolean).map(p => {
    const t = p.match(/^(#{1,3}) (.*)$/);
    if (t) return h("h" + t[1].length, {}, enLigne(t[2]));
    if (/^(---+|\*\*\*)$/.test(p)) return h("hr");
    if (/^> ?/.test(p)) return h("blockquote", {}, enLigne(p.replace(/^> ?/gm, "")));
    if (p.split("\n").every(l => /^- /.test(l))) return h("ul", {}, p.split("\n").map(l => h("li", {}, enLigne(l.slice(2)))));
    // Deux répliques sur des lignes voisines restent sur deux lignes.
    return h("p", {}, p.split("\n").flatMap((l, i) => [i > 0 && (/^[—–]/.test(l) ? h("br") : " "), ...enLigne(l)]));
  });
}
const titreRecit = c => (c.texte.match(/^# (.*)$/m) || [, c.id])[1];
const sommaire = s => h("ol", { class: "sommaire" }, s.chroniques.map(c =>
  h("li", {}, h("a", { href: lien(camp.id, "scenarios", s.id, c.id) }, `Chapitre ${parseInt(c.id.replace(/\D+/, ""), 10)} : ${titreRecit(c)}`))));
function vueRecit(s, id) {
  // Le récit s'enchaîne d'un scénario à l'autre.
  const tous = camp.scenarios.flatMap(x => x.chroniques.map(c => ({ s: x, c })));
  const i = tous.findIndex(x => x.s === s && x.c.id === id);
  if (i < 0) return vide("Chapitre inconnu", "Ce récit n'est pas encore écrit.");
  const vers = (x, mot) => x ? h("a", { href: lien(camp.id, "scenarios", x.s.id, x.c.id) }, `${mot} : ${titreRecit(x.c)}`) : h("span");
  return h("article", { class: "recit" }, h("a", { class: "retour", href: lien(camp.id, "scenarios", s.id) }, s.titre),
    markdown(tous[i].c.texte), h("div", { class: "suite" }, vers(tous[i - 1], "Précédent"), vers(tous[i + 1], "Suivant")));
}
function vueChroniques() {
  const ecrits = camp.scenarios.filter(s => s.chroniques.length);
  if (!ecrits.length) return vide("Rien n'est encore écrit", "Le récit de tes aventures s'ajoutera ici à la fin de chaque chapitre.");
  return h("div", {}, h("h1", {}, "Chroniques"), ecrits.map(s => h("section", { class: "partie" }, h("h2", {}, s.titre), sommaire(s))));
}
function vueCarte() {
  const c = camp.jeu.carte;
  if (!c) return vide("Pas de carte", "Ce jeu n'en propose pas.");
  return h("div", {}, h("h1", {}, c.titre), h("a", { href: c.adresse, target: "_blank", "aria-label": "Ouvrir la carte en grand" },
    h("img", { class: "carte", src: c.adresse, alt: c.titre })));
}

/* ---------- Documents ---------- */
const listeDocuments = liste => h("ul", { class: "documents" }, liste.map(d => h("li", {},
  h("a", { href: lien(camp.id, "documents", d.id) }, d.titre), h("div", { class: "discret" }, enchainer(d.type, d.provenance)))));
function vueDocuments(id) {
  const tous = [...camp.documents].sort((a, b) => (b.date || "").localeCompare(a.date || ""));
  if (!id) return tous.length ? h("div", {}, h("h1", {}, "Documents"),
    h("p", { class: "identite" }, "Lettres, contrats, pages arrachées : tout ce que tu as trouvé d'écrit."), listeDocuments(tous))
    : vide("Aucun document", "Les lettres, contrats et pages que tu trouveras s'afficheront ici, pour être relus.");
  const d = camp.documents.find(x => x.id === id);
  if (!d) return vide("Document inconnu", "Tu n'as pas encore trouvé ce document.");
  const s = camp.scenarios.find(x => x.id === d.scenario);
  return h("div", {}, h("a", { class: "retour", href: lien(camp.id, "documents") }, "Tous les documents"),
    h("article", { class: "document" }, h("h1", {}, d.titre), markdown(d.texte)),
    h("p", { class: "discret" }, enchainer(d.type, d.provenance && `Provenance : ${d.provenance}`, d.moment, s && `scénario « ${s.titre} »`)));
}

/* ---------- Annonces ---------- */
// Ce qui vient de changer, signalé quelques secondes : le joueur n'a pas à guetter chaque onglet.
const annonces = document.getElementById("annonces");
function annoncer(texte, adresse) {
  const e = h("a", { href: adresse || "#", class: "annonce" }, texte);
  annonces.append(e);
  while (annonces.children.length > 6) annonces.firstChild.remove();
  setTimeout(() => { e.classList.add("part"); setTimeout(() => e.remove(), 600); }, 7000);
}
function comparer(avant, apres) {
  if (!avant || avant.id !== apres.id) return;
  const c = apres.id, par = (l, cle = "id") => new Map((l || []).map(x => [x[cle], x]));
  const pnj = par(avant.pnj), lieux = par(avant.lieux), docs = par(avant.documents);
  for (const f of apres.pnj) {
    const ancien = pnj.get(f.id);
    if (!ancien) annoncer(`Nouvelle rencontre : ${f.nom}`, lien(c, "rencontres", f.id));
    else if (f.statut && f.statut !== ancien.statut) annoncer(`${f.nom} : ${f.statut}`, lien(c, "rencontres", f.id));
  }
  for (const l of apres.lieux) if (!lieux.has(l.id)) annoncer(`Lieu découvert : ${l.nom}`, lien(c, "lieux", l.id));
  for (const d of apres.documents) if (!docs.has(d.id)) annoncer(`Document trouvé : ${d.titre}`, lien(c, "documents", d.id));
  const s = apres.scenarios.find(x => x.id === apres.scenario), t = avant.scenarios.find(x => x.id === apres.scenario);
  if (s && t) {
    const objectifs = par(t.objectifs, "texte");
    for (const o of s.objectifs || []) {
      const ancien = objectifs.get(o.texte), etat = o.etat || "en cours";
      if (!ancien) annoncer(`Nouvel objectif : ${o.texte}`, lien(c, "scenarios", s.id));
      else if (etat !== (ancien.etat || "en cours")) annoncer(`Objectif ${etat} : ${o.texte}`, lien(c, "scenarios", s.id));
    }
  }
  const echeances = new Set((avant.temps?.echeances || []).map(e => e.texte));
  for (const e of apres.temps?.echeances || []) if (!echeances.has(e.texte)) annoncer(`Le temps presse : ${e.texte} (${e.reste})`, lien(c, "scenarios", apres.scenario || ""));
  const a = avant.personnage, b = apres.personnage;
  if (a && b) for (const j of Object.values(apres.jeu.jauges || {})) {
    const x = lire(a, j.valeur), y = lire(b, j.valeur);
    if (typeof x === "number" && typeof y === "number" && x !== y)
      annoncer(`${j.nom} : ${x} → ${y}${j.max && lire(b, j.max) ? ` / ${lire(b, j.max)}` : ""}`, lien(c, "personnage"));
  }
}

/* ---------- Mes notes ---------- */
// Le brouillon vit hors de la page : changer d'onglet ou recevoir une mise à jour ne le perd pas.
const carnets = {};
const carnet = id => carnets[id] ??= { id, texte: "", version: null, modifie: false, message: "", conflit: null, envoi: false, minuterie: 0 };
const affiche = notes => vueActive === "notes" && camp?.id === notes.id;
const adresseNotes = notes => `/api/campagnes/${notes.id}/notes`;

function direNotes(notes, message) {
  notes.message = message;
  const e = affiche(notes) && document.getElementById("etat-notes");
  if (e) e.textContent = message;
}
async function chargerNotes(notes) {
  if (notes.modifie || notes.envoi) return;
  try {
    const r = await fetch(adresseNotes(notes));
    if (!r.ok) throw new Error(r.status);
    const n = await r.json();
    if (notes.modifie || notes.envoi) return;
    const premier = notes.version === null;
    if (n.version === notes.version) return;
    Object.assign(notes, n);
    const zone = affiche(notes) && document.getElementById("zone-notes");
    if (zone) { zone.value = n.texte; zone.disabled = false; }
    if (premier) direNotes(notes, "Enregistrement automatique.");
  } catch { direNotes(notes, "Notes inaccessibles : le site ne répond pas."); }
}
async function enregistrerNotes(notes, derniere = false) {
  clearTimeout(notes.minuterie);
  if (!notes.modifie || notes.conflit || (notes.envoi && !derniere)) return;
  notes.envoi = true;
  const texte = notes.texte;
  direNotes(notes, "Enregistrement…");
  let suite = 0;
  try {
    const r = await fetch(adresseNotes(notes), { method: "PUT", keepalive: derniere, headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ texte, version: notes.version }) });
    const n = await r.json();
    if (r.status === 409) {
      notes.conflit = n;
      direNotes(notes, "Non enregistré.");
      if (affiche(notes)) afficher(true);
    } else if (!r.ok) throw new Error(n.erreur);
    else {
      notes.version = n.version;
      notes.modifie = notes.texte !== texte;
      if (notes.modifie) suite = 300; else direNotes(notes, "Enregistré.");
    }
  } catch {
    direNotes(notes, "Non enregistré : nouvel essai dans quelques secondes. Garde cette page ouverte.");
    suite = 4000;
  } finally { notes.envoi = false; }
  if (suite) notes.minuterie = setTimeout(enregistrerNotes, suite, notes);
}
function resoudreConflit(notes, garder) {
  const autre = notes.conflit;
  notes.conflit = null;
  notes.version = autre.version;
  if (!garder) notes.texte = autre.texte;
  notes.modifie = garder;
  direNotes(notes, garder ? "" : "Enregistré.");
  afficher(true);
  enregistrerNotes(notes);
}
function vueNotes() {
  const notes = carnet(camp.id);
  const zone = h("textarea", { id: "zone-notes", "aria-describedby": "etat-notes", "aria-labelledby": "titre-notes",
    placeholder: "Indices, noms, soupçons, questions à poser…", disabled: notes.version === null });
  zone.value = notes.texte;
  zone.addEventListener("input", () => {
    notes.texte = zone.value;
    notes.modifie = true;
    clearTimeout(notes.minuterie);
    notes.minuterie = setTimeout(enregistrerNotes, 800, notes);
  });
  let conflit = null;
  if (notes.conflit) {
    const garder = h("button", { type: "button" }, "Garder mon texte");
    const prendre = h("button", { type: "button" }, "Prendre l'autre version");
    garder.addEventListener("click", () => resoudreConflit(notes, true));
    prendre.addEventListener("click", () => resoudreConflit(notes, false));
    conflit = h("section", { class: "panneau conflit" }, h("h2", {}, "Tes notes ont changé dans un autre onglet"),
      h("pre", {}, notes.conflit.texte || "(vide)"), garder, prendre);
  }
  return h("div", { class: "notes" }, h("h1", { id: "titre-notes" }, "Mes notes"),
    h("p", { class: "identite" }, "Hemji peut les lire pour en tenir compte, sans les modifier."),
    conflit, zone, h("p", { id: "etat-notes", class: "discret", role: "status" }, notes.message));
}

/* ---------- Navigation et mise à jour ---------- */
/* ---------- Conversations d'un joueur avec Hemji, pour un administrateur : à lire seulement ---------- */
const lues = {};   // adresse -> {etat, erreur, date, attente}
const RELIRE = 10000;
/** La réponse gardée, relue de temps en temps : la conversation avance pendant que le joueur joue. */
function relire(adresse) {
  const l = lues[adresse] ??= { date: 0 };
  if (l.attente || Date.now() - l.date < RELIRE) return l;
  l.attente = true;
  fetch(adresse).then(async r => {
    const brut = await r.text(), change = brut !== l.brut;
    if (change) Object.assign(l, r.ok ? { brut, etat: JSON.parse(brut), erreur: null } : { brut, erreur: JSON.parse(brut).erreur });
    return change;
  }).catch(() => { const change = !l.etat && !l.erreur; if (change) l.erreur = "Conversations inaccessibles : le site ne répond pas."; return change; })
    .then(change => { l.attente = false; l.date = Date.now(); if (change && vueActive === "conversations") afficher(); });
  return l;
}
const adresseConversations = session => `${API}/campagnes/${encodeURIComponent(camp.id)}/conversations${session ? `/${encodeURIComponent(session)}` : ""}`;
// Les actions proposées étaient des boutons, et « [Nom] » un portrait (agent.js) : ici, du texte simple.
const replique = t => t.replace(/(?:^|\n)[ \t>*_]*Suggestions?[*_]*[ \t\u00a0]*:[^\n]*(?:\n\s*(?:[-–—*•]|\d+[.)])[ \t]+[^\n]+)*\s*$/i, "")
  .replace(/^([ \t]*[—–][ \t]*)\**\[([^\]\n]{1,60})\]\**[ \t]*:?[ \t]*/gm, "$1**$2** : ");
function vueConversations(session) {
  const { etat, erreur } = relire(adresseConversations(session));
  const retour = session && h("a", { class: "retour", href: lien(camp.id, "conversations") }, "Toutes les conversations");
  if (erreur) return h("div", {}, retour, vide("Conversation illisible", erreur));
  if (!etat) return h("div", {}, retour, h("p", { class: "discret" }, "Chargement…"));
  if (session) return h("div", {}, retour, h("article", { class: "conversation" }, h("h1", {}, `Conversation du ${quand(etat.fin)}`),
    etat.messages.map(m => h("section", { class: m.de }, h("h2", {}, m.de === "joueur" ? JOUEUR : "Hemji"), markdown(replique(m.texte))))));
  const illisibles = etat.illisibles > 0 && h("p", { class: "discret" }, `Conversations illisibles : ${etat.illisibles}.`);
  if (!etat.conversations.length) return h("div", {}, vide("Aucune conversation", "Celles de cette campagne apparaîtront ici après une réponse de Hemji."), illisibles);
  return h("div", {}, h("h1", {}, "Conversations avec Hemji"),
    h("p", { class: "identite" }, "Ce que le joueur a écrit et ce que Hemji lui a répondu, sans les coulisses."),
    h("ul", { class: "documents" }, etat.conversations.map(c => h("li", {},
      h("a", { href: lien(camp.id, "conversations", c.id) }, quand(c.fin)),
      h("div", { class: "discret" }, enchainer(`${c.nombre} message${c.nombre > 1 ? "s" : ""}`, c.debut && `« ${c.debut} »`))))), illisibles);
}

const VUES = { "": vueJeu, campagne: vueCampagne, scenarios: vueScenario, personnage: vuePersonnage, rencontres: vueRencontres, lieux: vueLieux, documents: vueDocuments, chroniques: vueChroniques, carte: vueCarte, notes: vueNotes };
const ONGLETS = [["", "En jeu"], ["campagne", "Scénarios"], ["personnage", "Mon personnage"], ["rencontres", "Rencontres"], ["lieux", "Lieux"], ["documents", "Documents"], ["chroniques", "Chroniques"], ["carte", "Carte"], ["notes", "Mes notes"]]
  // Ses notes personnelles lui appartiennent : le serveur ne les donne pas non plus.
  .filter(([k]) => !JOUEUR || k !== "notes").map(([k, nom]) => [k, JOUEUR && k === "personnage" ? "Personnage" : nom]);
if (JOUEUR) {
  delete VUES.notes;
  VUES.conversations = vueConversations;
  ONGLETS.push(["conversations", "Conversations"]);
  document.querySelector("body > header").before(h("p", { id: "observation", role: "note" },
    h("span", {}, "Parties de ", h("strong", {}, JOUEUR), ", en lecture seule"), h("a", { href: "/" }, "Revenir à mes parties")));
}
const recus = {};   // dernière réponse par adresse : {brut, etat}
let vueActive = null;
let quittee = null;   // la campagne d'où l'on vient, pour y retourner depuis « Mon compte »

function route() {
  let morceaux;
  try { morceaux = decodeURIComponent(location.hash.slice(1)).split("/"); } catch { morceaux = [""]; }
  const [id, vue = "", ...suite] = morceaux;
  // « #/compte » : sans campagne, donc jamais confondu avec l'une d'elles.
  return { id, vue: Object.hasOwn(VUES, vue) || (!id && vue === "compte" && !JOUEUR) ? vue : "", suite, adresse: id ? `${API}/campagnes/${encodeURIComponent(id)}` : `${API}/etat` };
}
function habiller() {
  teindre(document.documentElement, camp?.jeu.theme);
  // L'astre de l'en-tête pâlit avec la jauge vitale du personnage.
  const j = camp?.jeu.jauges?.[camp.jeu.jauge_astre], f = camp?.personnage;
  const max = j && f && lire(f, j.max);
  document.getElementById("astre").style.setProperty("--vie", max ? lire(f, j.valeur) / max : 1);
  document.getElementById("titre").textContent = document.title = camp?.titre || TITRE;
  document.getElementById("titre").href = camp ? lien(camp.id) : "#";
  document.getElementById("accueil").hidden = !camp;
}
function onglets(vue) {
  document.getElementById("onglets").replaceChildren(...(camp ? ONGLETS : []).filter(([k]) => (k !== "carte" || camp.jeu.carte) && (k || enCours())).map(([k, nom]) =>
    h("a", { href: k ? lien(camp.id, k) : lien(camp.id), class: (!k || k === "personnage") && "en-bas", "aria-current": (k === vue || (k === "campagne" && (vue === "scenarios" || (!vue && !enCours())))) && "page" }, nom)));
}
function afficher(forcer = false) {
  const { id, vue, suite, adresse } = route(), recu = recus[adresse];
  if (!recu) return;
  const memes = vue === "notes" && vueActive === "notes" && camp?.id === recu.etat.id;
  const compte = !id && vue === "compte";
  if (camp && !id) quittee = compte ? { id: camp.id, titre: camp.titre } : null;
  camp = id ? recu.etat : null;
  vueActive = id ? vue : null;
  habiller();
  onglets(vue);
  situer(id && !vue && enCours());
  telephone(id, vue);
  annoncerJets();
  document.getElementById("ouvrir-compte")?.setAttribute("aria-current", compte ? "page" : "false");
  if (compte) {
    document.title = "Mon compte";
    // Déjà là : ne pas vider un formulaire que le joueur remplit.
    if (!page.querySelector("#compte")) page.replaceChildren(quittee ? h("a", { class: "retour", href: lien(quittee.id) }, `Retour à ${quittee.titre}`)
      : h("a", { class: "retour", href: "#" }, "Toutes les campagnes"), window.Compte.page());
    return;
  }
  // Ne pas remplacer la zone de texte pendant que le joueur écrit.
  if (forcer || !memes) page.replaceChildren(id ? VUES[vue](...suite) : vueCampagnes(recu.etat));
  if (vueActive === "notes" && !memes) chargerNotes(carnet(camp.id));
}
function prevenir(texte) {
  if (alerte.textContent !== texte) alerte.textContent = texte;
  alerte.hidden = !texte;
}
async function actualiser() {
  const { adresse } = route();
  try {
    const r = await fetch(adresse), brut = await r.text();
    if (route().adresse !== adresse) return;
    if (!r.ok) {
      delete recus[adresse];
      camp = vueActive = null;
      habiller();
      onglets("");
      situer(null);
      telephone(null, "");
      page.replaceChildren(h("a", { class: "retour", href: "#" }, "Toutes les campagnes"), vide("Page introuvable", JSON.parse(brut).erreur));
      return prevenir("");
    }
    if (recus[adresse]?.brut !== brut) {
      const etat = JSON.parse(brut);
      if (etat.scenarios) comparer(recus[adresse]?.etat, etat);
      recus[adresse] = { brut, etat };
      if (etat.scenarios) Des.arrivee(etat);
      afficher();
    }
    const { erreurs } = recus[adresse].etat;
    if (vueActive === "conversations") relire(adresseConversations(route().suite[0]));
    prevenir(erreurs.length ? "Fichier illisible : " + erreurs.join(" ; ") : "");
  } catch (e) {
    console.error(e);
    prevenir("Le site ne répond plus. Relance python3 site/serveur.py.");
  }
}
const toutEnregistrer = () => Object.values(carnets).forEach(n => enregistrerNotes(n, true));
Des.fini = () => afficher();
addEventListener("pagehide", toutEnregistrer);
addEventListener("beforeunload", e => {
  toutEnregistrer();
  if (Object.values(carnets).some(n => n.conflit)) e.preventDefault();
});
addEventListener("hashchange", () => { ouvrirMenu(false); afficher(); actualiser(); scrollTo(0, 0); page.scrollTo(0, 0); page.focus({ preventScroll: true }); });
document.addEventListener("visibilitychange", () => {
  if (document.hidden) return toutEnregistrer();
  actualiser();
  if (vueActive === "notes") chargerNotes(carnet(camp.id));
});
setInterval(() => { if (!document.hidden) actualiser(); }, 1500);
actualiser();
