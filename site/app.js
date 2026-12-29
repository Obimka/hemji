"use strict";
// Tout le contenu passe par textContent : aucun texte des fichiers n'est interprété comme du HTML.
// La page ne connaît aucun jeu : fiches, jauges et couleurs viennent du manifeste (jeux/JEU/jeu.json).
const page = document.getElementById("page");
const alerte = document.getElementById("alerte");
const THEME = ["fond", "panneau", "trait", "texte", "discret", "accent", "perte", "succes", "echec"];
let camp = null;   // campagne affichée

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
function vueCampagnes(etat) {
  if (!etat.campagnes.length)
    return vide("Aucune campagne", "Parle à Hemji dans le panneau de droite (bouton « Hemji »), ou lance ",
    h("code", {}, "/jouer"), " dans Claude Code : il t'aidera à en commencer une.");
  const tri = [...etat.campagnes].sort((a, b) => (b.id === etat.active) - (a.id === etat.active));
  return h("div", {}, h("h1", {}, "Mes campagnes"), h("div", { class: "campagnes" }, tri.map(c => {
    const s = c.scenarios.find(x => x.etat === "en cours");
    return h("a", { href: lien(c.id) }, portrait(c.personnage || { nom: c.titre }),
      h("div", {}, h("h2", {}, c.titre),
        h("p", { class: "discret" }, enchainer(c.jeu, c.personnage?.nom, `${c.scenarios.length} scénario${c.scenarios.length > 1 ? "s" : ""}`)),
        c.resume && h("p", {}, c.resume),
        s && h("p", { class: "en-cours" }, `En cours : ${s.titre}`)));
  })));
}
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
    boutonSupprimer());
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
  const journal = [...(s.journal || [])].reverse();
  const jets = s.jets.filter(j => !Des.enAttente(camp.id, s.id, j.n));
  const ici = camp.lieux.find(l => l.id === s.lieu_id), visites = camp.lieux.filter(l => (l.scenarios || []).includes(s.id));
  const echeances = s.id === camp.scenario ? camp.temps?.echeances || [] : [];
  const rencontres = camp.pnj.filter(f => (f.scenarios || []).includes(s.id));
  const trouves = camp.documents.filter(d => d.scenario === s.id);
  return h("div", {}, h("a", { class: "retour", href: lien(camp.id) }, "Tous les scénarios"),
    ici?.image && h("a", { class: "bandeau", href: lien(camp.id, "lieux", ici.id) }, h("img", { class: "panorama", src: ici.image, alt: `Vue : ${ici.nom}` })),
    h("h1", {}, s.titre),
    h("p", { class: "identite" }, enchainer(s.etat !== "en cours" && s.etat, titreChapitre(s), s.lieu, s.date_univers)),
    s.scene && h("p", { class: "recit scene" }, s.scene),
    s.id === camp.scenario && enScene(s),
    s.combat && vueCombat(s.combat),
    h("div", { class: "aventure" },
      h("div", {},
        s.id === camp.scenario && s.precedemment && h("section", {}, h("h2", {}, "Précédemment"),
          h("p", { class: "recit" }, s.precedemment)),
        plein(s.objectifs) && h("section", {}, h("h2", {}, "Objectifs"),
          h("ul", { class: "objectifs" }, s.objectifs.map(o => {
            const fini = o.etat && o.etat !== "en cours";
            return h("li", {}, h("span", { class: fini && "fini" }, o.texte), h("span", { class: "discret" }, o.etat || "en cours"));
          }))),
        echeances.length > 0 && h("section", {}, h("h2", {}, "Le temps presse"), h("ul", { class: "objectifs" }, echeances.map(e =>
          h("li", {}, h("span", {}, e.texte), h("span", { class: "en-cours" }, e.reste))))),
        h("section", {}, h("h2", {}, "Journal"),
          journal.length ? h("ul", { class: "journal" }, journal.map(n =>
            h("li", {}, n.texte, h("div", { class: "discret" }, n.moment || quand(n.date)))))
            : h("p", { class: "discret" }, "Les événements marquants s'inscriront ici.")),
        trouves.length > 0 && h("section", {}, h("h2", {}, "Documents trouvés"), listeDocuments(trouves)),
        plein(s.chroniques) && h("section", {}, h("h2", {}, "Chroniques"), sommaire(s))),
      h("section", { class: "panneau" }, h("h2", {}, "Derniers jets"),
        jets.length ? h("ul", { class: "jets", tabindex: 0, "aria-label": "Derniers jets de dés" }, jets.map(j => {
          const revoir = j.animation && h("button", { type: "button" }, "Revoir");
          revoir?.addEventListener("click", () => Des.montrer(j));
          const ton = tonJet(j), [signe, issue] = SIGNES[ton] || [];
          const verdict = j.animation?.verdict;
          return h("li", { class: ton }, h("div", {},
            h("strong", {}, signe && h("span", { class: "signe", role: "img", "aria-label": issue, title: issue }, signe), titreJet(j)), revoir),
            verdict && h("p", { class: "issue" }, signe && j.animation.ton === "neutre" ? `${issue} : ${verdict}` : verdict), h("pre", {}, j.texte));
        })) : h("p", { class: "discret" }, "Aucun jet pour le moment."))),
    rencontres.length > 0 && h("section", { class: "partie" }, h("h2", {}, "Personnages rencontrés"), galerie(parImportance(rencontres))),
    visites.length > 0 && h("section", { class: "partie" }, h("h2", {}, "Lieux"), grilleLieux(visites)));
}
const SIGNES = { reussite: ["✓", "Réussite"], triomphe: ["★", "Réussite critique"], echec: ["✗", "Échec"], desastre: ["☠\uFE0E", "Échec critique"] };
const titreJet = j => [j.qui, j.raison].filter(Boolean).join(" : ") || "Jet";

/* ---------- Combat ---------- */
function vueCombat(k) {
  const fiche = id => id === "pj" ? camp.personnage : camp.pnj.find(f => f.id === id);
  const vitale = camp.jeu.jauges[camp.jeu.jauge_astre];
  return h("section", { class: "combat", "aria-label": "Combat en cours" },
    h("div", { class: "combat-tete" }, h("h2", {}, k.titre), h("strong", {}, k.round ? `Round ${k.round}` : "Le combat va commencer")),
    h("ol", {}, k.combattants.map(x => {
      const f = fiche(x.id), moi = x.id === "pj" && f;
      return h("li", { class: [x.id === k.tour && "tour", x.sorti && "sorti", x.camp === "ennemi" && "ennemi"].filter(Boolean).join(" "), "aria-current": x.id === k.tour && "step" },
        portrait(f || { nom: x.nom }),
        h("div", {}, h("h3", {}, x.nom),
          h("p", { class: "discret" }, moi ? `${vitale.nom} ${lire(f, vitale.valeur)} / ${lire(f, vitale.max)}` : enchainer(x.camp, x.etat)),
          moi && Object.entries(f.compteurs || {}).map(([n, c]) => h("p", { class: "discret" }, `${n} ${c.reste} / ${c.max}`)),
          x.effets.length > 0 && h("p", { class: "en-cours" }, enchainer(x.effets.map(e => e.texte + (e.rounds ? ` (${e.rounds} round${e.rounds > 1 ? "s" : ""})` : ""))))),
        x.id === k.tour && h("span", { class: "a-lui" }, x.id === "pj" ? "À toi" : "Agit"));
    })));
}

/* ---------- Lieux ---------- */
const SVG = "http://www.w3.org/2000/svg";
function trace(balise, attributs, ...enfants) {
  const e = document.createElementNS(SVG, balise);
  for (const [k, v] of Object.entries(attributs)) e.setAttribute(k, v);
  e.append(...enfants);
  return e;
}
function dessinerPlan(p, nom) {
  const x0 = Math.min(...p.pieces.map(q => q.x)), y0 = Math.min(...p.pieces.map(q => q.y));
  const L = Math.max(...p.pieces.map(q => q.x + q.l)) - x0, H = Math.max(...p.pieces.map(q => q.y + q.h)) - y0;
  // Tout est ramené à 1000 unités de large, pour des traits et des lettres de taille constante.
  const e = 1000 / Math.max(L, H), X = x => (x - x0) * e, Y = y => (y - y0) * e;
  const ecrire = (classe, x, y, texte, corps) => trace("text", { class: classe, x, y, "font-size": corps }, texte);
  return trace("svg", { class: "plan", viewBox: `-20 -20 ${L * e + 40} ${H * e + 40}`, role: "img", "aria-label": `Plan : ${nom}` },
    ...p.pieces.map(q => q.rond
      ? trace("ellipse", { class: "piece" + (q.id === p.ici ? " ici" : ""), cx: X(q.x + q.l / 2), cy: Y(q.y + q.h / 2), rx: q.l * e / 2, ry: q.h * e / 2 })
      : trace("rect", { class: "piece" + (q.id === p.ici ? " ici" : ""), x: X(q.x), y: Y(q.y), width: q.l * e, height: q.h * e })),
    ...p.portes.map(d => trace("line", { class: "porte", x1: X(d.x) - (d.sens === "h" ? 22 : 0), x2: X(d.x) + (d.sens === "h" ? 22 : 0), y1: Y(d.y) - (d.sens === "v" ? 22 : 0), y2: Y(d.y) + (d.sens === "v" ? 22 : 0) })),
    ...p.pieces.filter(q => q.nom).map(q => ecrire("nom", X(q.x + q.l / 2), Y(q.y) + Math.min(46, q.h * e * .3), q.nom, Math.min(30, q.l * e * .86 / (q.nom.length * .52)))),
    ...p.reperes.flatMap(r => [trace("circle", { class: "repere", cx: X(r.x), cy: Y(r.y), r: 7 }), ecrire("legende", X(r.x), Y(r.y) + 28, r.texte || "", 20)]));
}
const vignette = l => l.image ? h("img", { class: "paysage", src: l.image, alt: `Vue : ${l.nom}` }) : h("div", { class: "paysage sans-portrait" }, l.nom[0]);
const grilleLieux = liste => h("div", { class: "lieux" }, liste.map(l => h("a", { href: lien(camp.id, "lieux", l.id) }, vignette(l), h("h2", {}, l.nom))));
function vueLieux(id) {
  if (!id) return camp.lieux.length ? h("div", {}, h("h1", {}, "Lieux"), grilleLieux(camp.lieux))
    : vide("Aucun lieu", "Les endroits que tu découvriras apparaîtront ici, avec leur illustration et parfois leur plan.");
  const l = camp.lieux.find(x => x.id === id);
  if (!l) return vide("Lieu inconnu", "Tu n'as pas encore découvert cet endroit.");
  return h("div", {}, h("a", { class: "retour", href: lien(camp.id, "lieux") }, "Tous les lieux"),
    l.image && h("img", { class: "panorama", src: l.image, alt: `Vue : ${l.nom}` }),
    h("h1", {}, l.nom), h("p", { class: "recit scene" }, l.description),
    l.plan && h("section", { class: "partie" }, h("h2", {}, "Plan"), dessinerPlan(l.plan, l.nom)),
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
const VUES = { "": vueCampagne, scenarios: vueScenario, personnage: vuePersonnage, rencontres: vueRencontres, lieux: vueLieux, documents: vueDocuments, chroniques: vueChroniques, carte: vueCarte, notes: vueNotes };
const ONGLETS = [["", "Scénarios"], ["personnage", "Mon personnage"], ["rencontres", "Rencontres"], ["lieux", "Lieux"], ["documents", "Documents"], ["chroniques", "Chroniques"], ["carte", "Carte"], ["notes", "Mes notes"]];
const recus = {};   // dernière réponse par adresse : {brut, etat}
let vueActive = null;

function route() {
  let morceaux;
  try { morceaux = decodeURIComponent(location.hash.slice(1)).split("/"); } catch { morceaux = [""]; }
  const [id, vue = "", ...suite] = morceaux;
  return { id, vue: Object.hasOwn(VUES, vue) ? vue : "", suite, adresse: id ? `/api/campagnes/${encodeURIComponent(id)}` : "/api/etat" };
}
function habiller() {
  const racine = document.documentElement.style;
  for (const c of THEME) {
    const v = camp?.jeu.theme?.[c];
    v ? racine.setProperty("--" + c, v) : racine.removeProperty("--" + c);
  }
  // L'astre de l'en-tête pâlit avec la jauge vitale du personnage.
  const j = camp?.jeu.jauges?.[camp.jeu.jauge_astre], f = camp?.personnage;
  const max = j && f && lire(f, j.max);
  document.getElementById("astre").style.setProperty("--vie", max ? lire(f, j.valeur) / max : 1);
  document.getElementById("titre").textContent = document.title = camp?.titre || "Mes campagnes";
  document.getElementById("titre").href = camp ? lien(camp.id) : "#";
  document.getElementById("accueil").hidden = !camp;
}
function onglets(vue) {
  document.getElementById("onglets").replaceChildren(...(camp ? ONGLETS : []).filter(([k]) => (k !== "carte" || camp.jeu.carte)).map(([k, nom]) =>
    h("a", { href: k ? lien(camp.id, k) : lien(camp.id), "aria-current": (k === vue || (!k && vue === "scenarios")) && "page" }, nom)));
}
function afficher(forcer = false) {
  const { id, vue, suite, adresse } = route(), recu = recus[adresse];
  if (!recu) return;
  const memes = vue === "notes" && vueActive === "notes" && camp?.id === recu.etat.id;
  camp = id ? recu.etat : null;
  vueActive = id ? vue : null;
  habiller();
  onglets(vue);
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
addEventListener("hashchange", () => { afficher(); actualiser(); scrollTo(0, 0); page.focus({ preventScroll: true }); });
document.addEventListener("visibilitychange", () => {
  if (document.hidden) return toutEnregistrer();
  actualiser();
  if (vueActive === "notes") chargerNotes(carnet(camp.id));
});
setInterval(() => { if (!document.hidden) actualiser(); }, 1500);
actualiser();
