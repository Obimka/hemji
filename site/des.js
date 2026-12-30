/* Ton d'un jet, vu par celui qui le lance. Une opposition est réussie s'il la gagne. */
function tonJet(j) {
  const a = j.animation, gagnant = a?.gagnant;
  if (!a) return "neutre";
  if ((a.ton || "neutre") !== "neutre" || !gagnant) return a.ton || "neutre";
  const camps = (a.groupes || []).map(g => g.nom), qui = (j.qui || "").toLowerCase();
  // Si le personnage du joueur est en jeu, c'est de son côté qu'on regarde, quoi qu'ait écrit le MJ.
  const pj = (typeof camp === "undefined" ? "" : camp?.personnage?.nom || "").toLowerCase();
  const sien = pj && camps.find(n => n && (n.toLowerCase() === pj || ` ${pj} `.includes(` ${n.toLowerCase()} `)));
  if (sien) return gagnant === sien ? "reussite" : "echec";
  // « Ganji » et « Sire Ganji Saikin » désignent la même personne ; à défaut, le premier camp est celui qui agit.
  const lanceur = camps.find(n => n.toLowerCase() === qui)
    ?? camps.find(n => qui && n && (qui.includes(n.toLowerCase()) || n.toLowerCase().includes(qui))) ?? camps[0];
  return gagnant === lanceur ? "reussite" : "echec";
}

"use strict";
// Dés en 3D dessinés sur un canevas. La page reçoit le vrai résultat ; l'animation y mène, elle ne tire rien au sort.
const Des = (() => {
  const DUREE = 1300, PAUSE = 3200, TROP_VIEUX = 60000;
  const boite = document.getElementById("des");
  const calme = matchMedia("(prefers-reduced-motion: reduce)");

  /* ---------- Géométrie ---------- */
  const moins = (a, b) => a.map((x, i) => x - b[i]);
  const fois = (a, k) => a.map(x => x * k);
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const croix = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const unite = a => fois(a, 1 / Math.hypot(...a));
  const milieu = l => fois(l.reduce((s, p) => s.map((x, i) => x + p[i])), 1 / l.length);

  /** Faces d'un polyèdre convexe à faces triangulaires : les triplets qui laissent tous les sommets d'un côté. */
  function triangles(sommets) {
    const s = sommets.map(unite), faces = [];
    for (let i = 0; i < s.length; i++) for (let j = i + 1; j < s.length; j++) for (let k = j + 1; k < s.length; k++) {
      const n = croix(moins(s[j], s[i]), moins(s[k], s[i])), d = dot(n, s[i]);
      if (s.every(p => dot(n, p) <= d + 1e-9) || s.every(p => dot(n, p) >= d - 1e-9)) faces.push([s[i], s[j], s[k]]);
    }
    return faces;
  }
  /** Dual : une face par sommet (l'octaèdre donne le cube, l'icosaèdre le dodécaèdre). */
  function dual(sommets) {
    const faces = triangles(sommets);
    return sommets.map(unite).map(v => {
      const centres = faces.filter(f => f.includes(v) || f.some(p => Math.hypot(...moins(p, v)) < 1e-9)).map(f => unite(milieu(f)));
      const x = unite(moins(centres[0], fois(v, dot(centres[0], v)))), y = croix(v, x);
      return centres.sort((a, b) => Math.atan2(dot(a, y), dot(a, x)) - Math.atan2(dot(b, y), dot(b, x)));
    });
  }
  const OR = (1 + Math.sqrt(5)) / 2;
  const OCTA = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
  const ICOSA = [1, -1].flatMap(a => [OR, -OR].flatMap(b => [[0, a, b], [a, b, 0], [b, 0, a]]));
  const DECA = [[0, 0, 1], [0, 0, -1], ...Array.from({ length: 5 }, (_, i) => [Math.cos(i * 2 * Math.PI / 5), Math.sin(i * 2 * Math.PI / 5), 0])];
  const FORMES = {
    4: () => triangles([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]]), 6: () => dual(OCTA), 8: () => triangles(OCTA),
    10: () => triangles(DECA), 12: () => dual(ICOSA), 20: () => triangles(ICOSA)
  };
  const formes = {};
  /** Chaque face avec son repère : centre, droite, haut, normale. */
  function forme(faces) {
    const cle = FORMES[faces] ? faces : 10;   // dés inhabituels : silhouette du d10
    return formes[cle] ??= FORMES[cle]().map(points => {
      const c = milieu(points), n = unite(c);
      const haut = unite(moins(points.length === 4 ? milieu(points.slice(0, 2)) : points[0], c));
      return { points, c, n, haut, droite: croix(haut, n), rayon: Math.min(...points.map((p, i) => Math.hypot(...moins(milieu([p, points[(i + 1) % points.length]]), c)))) };
    });
  }
  const tourner = (m, p) => m.map(l => dot(l, p));
  const produit = (a, b) => a.map(l => [0, 1, 2].map(j => l[0] * b[0][j] + l[1] * b[1][j] + l[2] * b[2][j]));
  function rotation([x, y, z], a) {
    const c = Math.cos(a), s = Math.sin(a), t = 1 - c;
    return [[t * x * x + c, t * x * y - s * z, t * x * z + s * y], [t * x * y + s * z, t * y * y + c, t * y * z - s * x], [t * x * z - s * y, t * y * z + s * x, t * z * z + c]];
  }

  /* ---------- Dessin ---------- */
  const couleur = nom => getComputedStyle(document.documentElement).getPropertyValue("--" + nom).trim();
  const melange = (a, b, p) => `color-mix(in srgb, ${a} ${Math.round(p * 100)}%, ${b})`;

  /** Un d100 se lance avec deux d10 : les dizaines (00 à 90), puis les unités (0 à 9). « 00 » et « 0 » font 100. */
  const DIZAINES = Array.from({ length: 10 }, (_, i) => `${i}0`), UNITES = Array.from({ length: 10 }, (_, i) => String(i));
  const deuxDes = d => [{ ...d, v: DIZAINES[Math.floor(d.v / 10) % 10], valeurs: DIZAINES }, { ...d, v: UNITES[d.v % 10], valeurs: UNITES }];

  function preparer(de, faces, taille, seul) {
    const f = forme(faces), cible = Math.floor(Math.random() * f.length);
    // Les autres faces portent des nombres quelconques, jamais celui du résultat.
    const autres = (de.valeurs || Array.from({ length: faces }, (_, i) => i + 1)).filter(x => x !== de.v).sort(() => Math.random() - .5);
    return { ...de, f, taille, seul, numeros: f.map((_, i) => i === cible ? de.v : autres[i % autres.length] ?? de.v),
      pose: produit(rotation(unite([1, .6, 0]), .16), [f[cible].droite, f[cible].haut, f[cible].n]),
      axe: unite([Math.random() - .5, Math.random() + .4, Math.random() - .5]), tours: 9 + Math.random() * 6, retard: Math.random() * 180 };
  }
  function dessiner(ctx, d, x, y, t, teintes) {
    const p = Math.min(1, Math.max(0, t)), reste = (1 - p) ** 2.2, r = d.taille * .46;
    const m = produit(d.pose, rotation(d.axe, d.tours * reste));
    // Trois rebonds qui s'amortissent.
    const saut = Math.abs(Math.cos(p * Math.PI * 3)) * (1 - p) ** 1.6 * d.taille * .75;
    const cx = x - reste * d.taille * 1.6, cy = y - saut, pose = p === 1;
    // Couleur seulement une fois le dé posé. Dans une poignée de dés, les ratés s'effacent au lieu de tout rougir.
    const eteint = pose && d.ok === false && !d.seul;
    const teinte = pose && d.ok ? teintes.succes : pose && d.ok === false ? teintes.echec : teintes.accent;
    ctx.save();
    ctx.globalAlpha = .35 * (1 - saut / d.taille);
    ctx.fillStyle = "#000";
    ctx.beginPath();
    ctx.ellipse(cx, y + r * .98, r * .8, r * .16, 0, 0, 7);
    ctx.fill();
    ctx.restore();
    const halo = pose && d.ok != null && !eteint;
    if (halo) { ctx.save(); ctx.shadowColor = teinte; ctx.shadowBlur = d.taille * .22; }
    d.f.forEach((face, i) => {
      const n = tourner(m, face.n);
      if (n[2] <= .02) return;
      const lumiere = Math.max(0, dot(n, [-.42, .57, .71]));
      ctx.beginPath();
      face.points.forEach(q => { const [a, b] = tourner(m, q); ctx.lineTo(cx + a * r, cy - b * r); });
      ctx.closePath();
      ctx.fillStyle = melange(eteint ? teintes.trait : teinte, teintes.fond, eteint ? .35 + .5 * lumiere : .25 + .7 * lumiere);
      ctx.fill();
      ctx.lineWidth = Math.max(1, d.taille / 70);
      ctx.strokeStyle = teintes.fond;
      ctx.stroke();
      const c = tourner(m, face.c), dr = tourner(m, face.droite), h = tourner(m, face.haut), s = String(d.numeros[i]);
      ctx.save();
      ctx.shadowBlur = 0;
      ctx.shadowColor = "transparent";
      ctx.transform(dr[0], -dr[1], -h[0], h[1], cx + c[0] * r, cy - c[1] * r);
      ctx.fillStyle = eteint ? teintes.discret : teintes.texte;
      ctx.font = `700 ${face.rayon * r * (s.length > 2 ? .8 : d.f.length > 6 ? 1.35 : 1.12)}px Georgia, serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(s, 0, face.rayon * r * .06);
      // Un trait distingue 6 et 9, comme sur les vrais dés.
      if (d.f.length > 6 && (s === "6" || s === "9")) ctx.fillRect(-face.rayon * r * .25, face.rayon * r * .52, face.rayon * r * .5, Math.max(1, r * .03));
      ctx.restore();
    });
    if (halo) ctx.restore();
  }

  /* ---------- Un jet ---------- */
  let passer = null, tour = 0;
  function rouler(groupe, conteneur, mienne) {
    const cent = groupe.faces === 100, lances = cent ? groupe.des.flatMap(deuxDes) : groupe.des, seul = groupe.des.length === 1;
    const large = Math.min(boite.clientWidth - 30, 580), n = lances.length;
    const taille = (n === 1 ? 128 : seul ? 104 : n <= 5 ? 74 : n <= 12 ? 60 : 46) * (large < 420 ? .7 : 1);
    let parLigne = Math.max(1, Math.min(n, Math.floor(large / (taille * 1.18))));
    if (cent) parLigne = Math.max(2, parLigne - parLigne % 2);   // dizaines et unités restent côte à côte
    const pas = taille * 1.18;
    // Les marges laissent la place aux dés qui arrivent par la gauche, sans élargir la mise en page.
    const marge = taille * 1.4, L = parLigne * pas + 8 + 2 * marge, H = Math.ceil(n / parLigne) * taille * 1.12 + taille * .35, dpr = devicePixelRatio || 1;
    const toile = document.createElement("canvas"), texte = document.createElement("p"), bloc = document.createElement("div");
    toile.width = L * dpr; toile.height = H * dpr;
    toile.style.width = L + "px"; toile.style.height = H + "px";
    toile.style.margin = `0 ${-marge}px`;
    toile.setAttribute("aria-hidden", "true");
    texte.textContent = groupe.nom || "";
    bloc.append(toile, texte);
    conteneur.append(bloc);
    boite.scrollTop = boite.scrollHeight;   // petit écran : suivre les derniers dés
    const ctx = toile.getContext("2d"), des = lances.map(d => preparer(d, cent ? 10 : groupe.faces, taille, seul));
    const teintes = Object.fromEntries(["accent", "succes", "echec", "fond", "texte", "trait", "discret"].map(c => [c, couleur(c)]));
    return new Promise(fin => {
      const debut = performance.now();
      const image = () => {
        if (mienne !== tour) return fin();
        const ecoule = calme.matches || passer?.fait ? Infinity : performance.now() - debut;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, L, H);
        des.forEach((d, i) => {
          const ligne = Math.floor(i / parLigne), dansLigne = Math.min(parLigne, n - ligne * parLigne);
          const x = L / 2 + (i % parLigne - (dansLigne - 1) / 2) * pas;
          dessiner(ctx, d, x, taille * .85 + ligne * taille * 1.12, (ecoule - d.retard) / DUREE, teintes);
        });
        if (ecoule < DUREE + 200) return requestAnimationFrame(image);
        // Deux dés à lire ensemble : le nombre obtenu est écrit, avant le seuil.
        const lu = cent ? groupe.des.map(d => String(d.v).padStart(2, "0")).join(", ") + (groupe.texte ? ` (${groupe.texte})` : "") : groupe.texte;
        texte.textContent = [groupe.nom, lu].filter(Boolean).join(" : ");
        fin();
      };
      image();
    });
  }
  const attendre = ms => new Promise(fin => {
    const m = setTimeout(fin, ms);
    passer.stop = () => { clearTimeout(m); fin(); };
  });
  async function montrer(jet) {
    const a = jet.animation, mienne = ++tour;
    if (!a?.groupes?.length) return;
    passer?.stop?.();
    passer = { fait: false };
    const titre = document.createElement("h2"), groupes = document.createElement("div"), verdict = document.createElement("p"), bouton = document.createElement("button");
    titre.textContent = [jet.qui, jet.raison].filter(Boolean).join(" : ") || "Lancer de dés";
    groupes.className = "groupes";
    verdict.className = "verdict";
    bouton.type = "button";
    bouton.textContent = "Passer";
    // Premier clic : montrer le résultat. Second clic : fermer.
    bouton.addEventListener("click", () => { passer.fait = true; passer.stop?.(); });
    boite.replaceChildren(titre, bouton, groupes, verdict);
    const ton = tonJet(jet);
    boite.className = `visible ${ton}`;
    for (const g of a.groupes) {
      await rouler(g, groupes, mienne);
      if (mienne !== tour) return;
    }
    verdict.textContent = a.verdict || "";
    boite.classList.add("fini");
    boite.scrollTop = boite.scrollHeight;
    bouton.textContent = "Fermer";
    passer.fait = false;
    await attendre(ton === "triomphe" || ton === "desastre" ? PAUSE * 1.6 : PAUSE);
    if (mienne === tour) boite.className = "";
  }

  /* ---------- Jets reçus en direct ---------- */
  const vus = {}, file = [];
  let enCours = false;
  const cle = (c, s) => `${c}/${s}`;
  /** Un jet reste hors de la liste tant que ses dés roulent, pour ne pas dévoiler le résultat. */
  const enAttente = (c, s, n) => file.some(x => x.cle === cle(c, s) && x.jet.n === n);
  function arrivee(campagne) {
    for (const s of campagne.scenarios) {
      const k = cle(campagne.id, s.id), dernier = Math.max(0, ...s.jets.map(j => j.n));
      const connu = vus[k];
      vus[k] = dernier;
      if (connu === undefined) continue;   // première lecture : ces jets sont déjà passés
      for (const jet of [...s.jets].reverse())
        if (jet.n > connu && jet.animation && Date.now() - new Date(jet.date) < TROP_VIEUX) file.push({ cle: k, jet });
    }
    if (!enCours) vider();
  }
  async function vider() {
    enCours = true;
    while (file.length) {
      try { await montrer(file[0].jet); } catch (e) { console.error(e); boite.className = ""; }
      file.shift();
      api.fini();
    }
    enCours = false;
  }
  const api = { montrer, arrivee, enAttente, fini() {} };
  return api;
})();
