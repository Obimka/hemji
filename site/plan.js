/* Décor des plans : sols, murs, portes et mobilier, dessinés d'après la seule description du lieu (outils/lieu.py plan).
   Rien ici ne dépend d'un jeu : ses couleurs et son sol par défaut viennent de jeu.json, « plan.style » (jeux/LISEZMOI.md).
   Les pions, les cases et les gestes du joueur restent dans app.js. */
"use strict";
const SVG = "http://www.w3.org/2000/svg";
function trace(balise, attributs, ...enfants) {
  const e = document.createElementNS(SVG, balise);
  for (const [k, v] of Object.entries(attributs)) e.setAttribute(k, v);
  e.append(...enfants);
  return e;
}
const DecorPlan = (() => {
  const STYLE = {
    sol: "dalles", papier: "#d9c7a0", hachure: "#7a6343", encre: "#3a2a1c", mur: "#8b7a62", joint: "#5b4a36", lisere: null,
    cartouche: "#ead9b4", texte: "#2f2115", case: "#c9741c", porte: "#8a5a30", montant: "#d8cfbd",
    bois: "#8a5a30", bois_clair: "#a9713f", pierre: "#d8cfbd", pierre_claire: "#efe8d8", tissu: "#7c2f35", metal: "#d6a84a",
    feuille: "#6f8a4a", feuille_claire: "#87a35c", eau: "#7fa3ad",
    // Trois teintes, puis celle des joints ou des détails.
    sols: {
      dalles: ["#b9ac93", "#c3b69d", "#ada088", "#8f836c"], parquet: ["#b48a58", "#a87e4e", "#bd9462", "#7d5a34"],
      carrelage: ["#cbbd9f", "#a99c80", "#cbbd9f", "#8f836c"], terre: ["#b79a6c", "#b79a6c", "#b79a6c", "#8a6f47"],
      herbe: ["#9aa66c", "#9aa66c", "#9aa66c", "#66753f"], eau: ["#8fb0b8", "#8fb0b8", "#8fb0b8", "#5c828c"],
      beton: ["#aaa59b", "#aaa59b", "#aaa59b", "#807b72"], tapis: ["#96584f", "#96584f", "#96584f", "#6f3a36"]
    }
  };
  const style = jeu => {
    const s = jeu?.plan?.style || {};
    return { ...STYLE, ...s, sols: { ...STYLE.sols, ...s.sols } };
  };
  // Toujours la même suite : le plan ne change pas d'aspect chaque fois qu'il est redessiné.
  const hasard = () => { let s = 42; return () => (s = s * 1664525 + 1013904223 >>> 0) / 2 ** 32; };
  const n = x => x.toFixed(1);
  let numero = 0;

  /* Un motif de six cases de côté, qui se répète sans raccord visible. */
  function motif(id, genre, S, u) {
    const c = S.sols[genre], r = hasard(), T = 6 * u, au = () => c[Math.floor(r() * 3)], g = [trace("rect", { width: T, height: T, fill: c[0] })];
    const rect = (x, y, l, h, fill) => g.push(trace("rect", { x: n(x), y: n(y), width: n(l), height: n(h), fill }));
    if (genre === "dalles" || genre === "parquet" || genre === "carrelage") g[0].setAttribute("fill", c[3]);
    if (genre === "dalles") for (let y = 0; y < 6; y++) {
      const premiere = au();
      for (let x = y % 2 ? -.5 : 0; x < 6; x++) {
        // La dalle coupée par le bord droit est la même que celle du bord gauche.
        const j = u * .02, teinte = y % 2 && (x < 0 || x > 5) ? premiere : au();
        rect(x * u + j, y * u + j, u - 2 * j, u - 2 * j, teinte);
        if (x >= 0 && x <= 5 && r() < .16) g.push(trace("path", { d: `M${n((x + .2) * u)} ${n((y + .2 + r() * .6) * u)}l${n(u * .2)} ${n(u * .12)}l${n(u * .1)} ${n(-u * .08)}l${n(u * .2)} ${n(u * .1)}`, stroke: c[3], fill: "none", "stroke-width": n(u * .023) }));
      }
    } else if (genre === "parquet") for (let i = 0; i < 24; i++) {
      const debut = r() * u, bouts = [debut];
      while (bouts.at(-1) + 1.3 * u < debut + T - u) bouts.push(bouts.at(-1) + u * (1.3 + r()));
      bouts.push(debut + T);
      for (let k = 1; k < bouts.length; k++) {
        const teinte = au(), a = bouts[k - 1], l = bouts[k] - a - u * .02;
        for (const x of [a, a - T]) if (x < T && x + l > 0) rect(x, i * u / 4 + u * .01, l, u * .23, teinte);
      }
    } else if (genre === "carrelage") {
      for (let y = 0; y < 12; y++) for (let x = 0; x < 12; x++) rect(x * u / 2 + .5, y * u / 2 + .5, u / 2 - 1, u / 2 - 1, c[(x + y) % 2]);
    } else {
      const traits = [], points = [], nombre = { terre: 110, herbe: 190, eau: 60, beton: 60, tapis: 0 }[genre] ?? 60;
      for (let i = 0; i < nombre; i++) {
        const x = (.2 + r() * 5.6) * u, y = (.2 + r() * 5.6) * u, k = u / 64;
        if (genre === "eau") traits.push(`M${n(x)} ${n(y)}q${n(5 * k)} ${n(-6 * k)} ${n(10 * k)} 0t${n(10 * k)} 0`);
        else if (genre === "herbe" || genre === "terre" && r() < .35) traits.push(`M${n(x)} ${n(y)}q${n(-2 * k)} ${n(-6 * k)} ${n(-5 * k)} ${n(-8 * k)}M${n(x)} ${n(y)}q0 ${n(-7 * k)} ${n(k)} ${n(-10 * k)}M${n(x)} ${n(y)}q${n(3 * k)} ${n(-5 * k)} ${n(6 * k)} ${n(-7 * k)}`);
        else points.push(trace("circle", { cx: n(x), cy: n(y), r: n((.8 + r() * 2) * k), fill: c[3], opacity: .55 }));
      }
      if (genre === "tapis") for (let i = 0; i < 24; i++) traits.push(`M0 ${n((i + .5) * u / 4)}H${T}`);
      g.push(...points, trace("path", { d: traits.join(""), stroke: c[3], "stroke-width": n(u * .024), "stroke-linecap": "round", fill: "none", opacity: genre === "tapis" ? .45 : 1 }));
    }
    return trace("pattern", { id, width: T, height: T, patternUnits: "userSpaceOnUse" }, ...g);
  }

  /* Mobilier, dessiné sur 64 unités de profondeur et à l'horizontale, reconnu d'après son nom. */
  const MEUBLES = [
    // Avant les autres : « console de bureau », « distributeur de caisses », « moteur de camion ».
    [/\bconsoles?\b|pupitre|terminal|terminaux|ordinateur|\becrans?\b|tableau de bord/, console], [/\bserveurs?\b|baie informatique/, serveurs],
    [/reacteur|\bmoteurs?\b|generateur|chaudiere|transformateur|\bmachines?\b/, machine], [/distributeur|\bautomates?\b/, distributeur],
    [/guichet/, guichet], [/\bplantes?\b|pot de fleurs|jardiniere|fougere/, plante], [/\btotems?\b/, totem], [/\bnids?\b/, nid],
    [/\bmotos?\b|scooter|\bvelos?\b/, moto], [/conteneur|container|\bbennes?\b/, conteneur], [/camion\b|camions\b|poids lourd|\bbus\b/, camion],
    [/\bautels?\b/, autel], [/sarcophage|\btomb|cercueil/, tombe], [/\bbancs?\b|banquette/, banc], [/coffre|\bmalles?\b/, coffre],
    [/tonneau|baril|\bfuts?\b|barrique/, tonneau], [/caisse|cageot|carton|palette/, caisse], [/comptoir|\bbar\b|\bzinc\b/, comptoir],
    [/arbre|buisson|bosquet|\bhaies?\b|chene|sapin/, arbre], [/\btables?\b|bureau|etabli/, table], [/chaise|tabouret|fauteuil|trone/, chaise],
    [/\blits?\b|couchette|paillasse/, lit], [/escalier|echelle|marches/, escalier], [/biblioth|etagere|armoire|rayon|placard|vaisselier/, etagere],
    [/canape|\bsofas?\b|divan/, canape], [/colonne|pilier/, colonne], [/statue|idole/, statue], [/puits|fontaine|bassin|\bmares?\b/, puits],
    [/rocher|eboul|gravat|decombre|\brocs?\b|pierres/, rochers], [/\bfeux?\b|foyer|chemin[ee]e|brasero|\batre\b|\bforge\b/, feu],
    [/voiture|camionnette|fourgon|\btaxi\b|vehicule/, voiture]
  ];
  const sansAccent = texte => texte.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  const reconnaitre = texte => MEUBLES.find(([mots]) => mots.test(sansAccent(texte || "")))?.[1];

  const outils = (S, w, h) => {
    const contour = { stroke: S.encre, "stroke-width": 2.2, "stroke-linejoin": "round" };
    return { S, w, h, m: 6,
      R: (x, y, l, k, fill, rx = 2, a = {}) => trace("rect", { x, y, width: Math.max(0, l), height: Math.max(0, k), rx, fill, ...contour, ...a }),
      C: (cx, cy, r, fill, a = {}) => trace("circle", { cx, cy, r, fill, ...contour, ...a }),
      O: (cx, cy, rx, ry, fill, a = {}) => trace("ellipse", { cx, cy, rx, ry, fill, ...contour, ...a }),
      T: (d, a = {}) => trace("path", { d, fill: "none", stroke: S.encre, "stroke-width": 1.5, "stroke-linecap": "round", "stroke-linejoin": "round", ...a }) };
  };
  const FIN = { "stroke-width": 1.4 }, SANS = { stroke: "none" };
  function autel({ S, w, h, m, R, C, T }) {
    const q = h * .2, x = w / 2, y = h / 2;
    return [R(m, m, w - 2 * m, h - 2 * m, S.pierre, 3), R(m + 5, m + 5, w - 2 * m - 10, h - 2 * m - 10, S.pierre_claire, 2, FIN),
      R(w * .36, m - 1, w * .28, h - 2 * m + 2, S.tissu, 0, FIN),
      T(`M${x} ${y - q}V${y + q}M${x - q} ${y}H${x + q}M${x - q * .7} ${y - q * .7}L${x + q * .7} ${y + q * .7}M${x + q * .7} ${y - q * .7}L${x - q * .7} ${y + q * .7}`, { stroke: S.metal, "stroke-width": 2.4 }),
      ...(w > 1.6 * h ? [.16, .84].flatMap(k => [C(w * k, y, 7, S.pierre_claire, FIN), C(w * k, y, 3, S.metal, SANS)]) : [])];
  }
  function tombe({ S, w, h, m, R, T }) {
    return [R(m, m + 4, w - 2 * m, h - 2 * m - 8, S.pierre, 4), R(m + 7, m + 11, w - 2 * m - 14, h - 2 * m - 22, S.pierre_claire, 3, FIN),
      T(`M${w * .3} ${h / 2}H${w * .7}M${w * .4} ${h * .36}V${h * .64}`, { "stroke-width": 3 })];
  }
  function banc({ S, w, h, m, R, T }) {
    return [R(m, h * .3, w - 2 * m, h * .42, S.bois_clair), T(`M${m + 6} ${h * .44}H${w - m - 8}M${m + 12} ${h * .55}H${w - m - 14}`, { opacity: .55 }),
      R(m, h * .66, w - 2 * m, h * .13, S.bois, 1), ...[m - 1, w - m - 5].map(x => R(x, h * .26, 6, h * .56, S.bois, 1))];
  }
  function coffre({ S, w, h, m, R, T }) {
    const l = Math.min(w - 2 * m, h * 1.55), x = (w - l) / 2;
    return [R(x, m + 4, l, h - 2 * m - 8, S.bois, 5), T(`M${x} ${h / 2}h${l}`, { "stroke-width": 2.2 }),
      ...[.2, .8].map(k => R(x + l * k - 4, m + 3, 8, h - 2 * m - 6, S.metal, 1, FIN)), R(w / 2 - 7, h * .42, 14, 14, S.metal, 2, FIN)];
  }
  function repeter({ w, h }, dessiner) {   // autant de tonneaux, de caisses… que la place le permet
    const nx = Math.max(1, Math.round(w / 64)), ny = Math.max(1, Math.round(h / 64)), q = Math.min(w / nx, h / ny);
    return Array.from({ length: nx * ny }, (_, i) => dessiner((i % nx + .5) * w / nx, (Math.floor(i / nx) + .5) * h / ny, q)).flat();
  }
  function tonneau(o) {
    const { S, C, T } = o;
    return repeter(o, (x, y, q) => [C(x, y, q * .38, S.bois), C(x, y, q * .29, S.bois_clair, FIN),
      T([-.16, -.05, .06, .17].map(k => `M${x + q * k} ${y - q * .23}v${q * .46}`).join(""), { opacity: .5 }), C(x + 4, y + q * .1, 3, S.encre, SANS)]);
  }
  function caisse(o) {
    const { S, R, T } = o;
    return repeter(o, (x, y, q) => { const a = q / 2 - 6, b = a - 7;
      return [R(x - a, y - a, 2 * a, 2 * a, S.bois_clair), R(x - b, y - b, 2 * b, 2 * b, S.bois, 0, FIN), T(`M${x - b} ${y - b}L${x + b} ${y + b}`, { "stroke-width": 2 })]; });
  }
  function comptoir({ S, w, h, m, R, C, T }) {
    return [R(m, m, w - 2 * m, h - 2 * m, S.bois, 5), R(m + 7, m + 7, w - 2 * m - 14, h - 2 * m - 14, S.bois_clair, 3, FIN),
      T(`M${m + 16} ${h * .42}H${w * .4}M${w * .52} ${h * .6}H${w - m - 20}`, { opacity: .5 }),
      ...[.18, .46, .74].map((k, i) => C(w * k, h / 2, 7, i === 1 ? S.tissu : S.pierre_claire, FIN))];
  }
  function arbre(o) {
    const { S, w, h, C, O, T } = o;
    if (w > 1.6 * h) return repeter(o, (x, y, q) => [C(x, y, q * .46, S.feuille), C(x - 4, y - 5, q * .2, S.feuille_claire, SANS)]);
    const f = Array.from({ length: 9 }, (_, i) => [w / 2 + Math.cos(i * .698) * w * .3, h / 2 + Math.sin(i * .698) * h * .3]);
    return [...f.map(([x, y], i) => O(x, y, w * (.14 + i % 3 * .02), h * (.14 + i % 3 * .02), S.feuille)), O(w / 2, h / 2, w * .32, h * .32, S.feuille, SANS),
      ...f.filter((_, i) => i % 2).map(([x, y]) => T(`M${(x + w / 2) / 2 - 7} ${(y + h / 2) / 2}q7-10 14 0`, { opacity: .7 })), O(w / 2 - 5, h / 2 - 6, w * .13, h * .13, S.feuille_claire, SANS)];
  }
  function table({ S, w, h, m, rond, R, C, O }) {
    const verres = [C(w / 2 - 9, h / 2 + 4, 6, S.pierre_claire, FIN), C(w / 2 + 11, h / 2 - 6, 5, S.tissu, FIN)];
    if (rond) return [...[0, 1, 2, 3].map(i => C(w / 2 + Math.cos(i * 1.571 + .785) * w * .37, h / 2 + Math.sin(i * 1.571 + .785) * h * .37, Math.min(w, h) * .09, S.bois_clair)),
      O(w / 2, h / 2, w * .31, h * .31, S.bois), O(w / 2, h / 2, w * .31 - 5, h * .31 - 5, S.bois_clair, FIN), ...verres];
    return [R(m, m + 4, w - 2 * m, h - 2 * m - 8, S.bois, 4), R(m + 5, m + 9, w - 2 * m - 10, h - 2 * m - 18, S.bois_clair, 2, FIN), ...verres];
  }
  function chaise(o) {
    const { S, R } = o;
    return repeter(o, (x, y, q) => [R(x - q * .26, y - q * .2, q * .52, q * .48, S.bois_clair, 5), R(x - q * .3, y - q * .32, q * .6, q * .15, S.bois, 4)]);
  }
  function lit({ S, w, h, m, R, T }) {
    return [R(m, m, w - 2 * m, h - 2 * m, S.bois, 4), R(m + 5, m + 4, w - 2 * m - 10, h - 2 * m - 8, S.pierre_claire, 3, FIN),
      R(w * .36, m + 4, w * .64 - m - 5, h - 2 * m - 8, S.tissu, 3, FIN), R(m + 9, h * .24, w * .17, h * .52, S.pierre_claire, 6, FIN), T(`M${w * .43} ${m + 6}V${h - m - 6}`, { opacity: .6 })];
  }
  function escalier({ S, w, h, m, R, T }) {
    const marches = Math.max(4, Math.round(w / 15)), l = (w - 2 * m) / marches;
    return [...Array.from({ length: marches }, (_, i) => R(m + i * l, m, l, h - 2 * m, i % 2 ? S.pierre : S.pierre_claire, 0, FIN)),
      R(m, m, w - 2 * m, h - 2 * m, "none", 1), T(`M${w * .22} ${h / 2}H${w * .78}m-9-7l9 7-9 7`, { "stroke-width": 2.4 })];
  }
  function etagere({ S, w, h, m, R }) {
    const dos = [S.tissu, S.pierre_claire, S.metal, S.feuille, S.pierre, S.bois], livres = Math.floor((w - 2 * m - 10) / 9);
    return [R(m, h * .2, w - 2 * m, h * .6, S.bois, 2),
      ...Array.from({ length: livres }, (_, i) => R(m + 5 + i * 9, h * (i % 4 ? .3 : .36), 8, h * (i % 4 ? .42 : .36), dos[i * 7 % 6], 1, { "stroke-width": 1 }))];
  }
  function canape({ S, w, h, m, R, T }) {
    return [R(m, m + 4, w - 2 * m, h - 2 * m - 8, S.tissu, 9), R(m + 11, h * .36, w - 2 * m - 22, h * .46, S.tissu, 5, FIN), T(`M${w / 2} ${h * .37}v${h * .43}`)];
  }
  function colonne(o) {
    const { S, C } = o;
    return repeter(o, (x, y, q) => [C(x, y, q * .43, S.pierre), C(x, y, q * .33, S.pierre_claire, FIN), C(x - q * .06, y - q * .07, q * .14, S.pierre_claire, SANS)]);
  }
  function statue({ S, w, h, m, R, C, T }) {
    const x = w / 2, y = h / 2;
    return [R(m, m, w - 2 * m, h - 2 * m, S.pierre, 2), R(x - 20, y - 20, 40, 40, S.pierre_claire, 2, FIN), T(`M${x - 15} ${y + 9}q15-20 30 0z`, { fill: S.pierre }), C(x, y - 4, 8, S.pierre)];
  }
  function puits({ S, w, h, O, T }) {
    return [O(w / 2, h / 2, w * .44, h * .44, S.pierre), O(w / 2, h / 2, w * .44 - 10, h * .44 - 10, S.eau),
      O(w / 2, h / 2, w * .44 - 5, h * .44 - 5, "none", { "stroke-width": 9, "stroke-dasharray": "1.5 13" }), T(`M${w / 2 - 10} ${h / 2}q5-6 10 0t10 0`, { stroke: S.pierre_claire })];
  }
  function rochers(o) {
    const { S, T } = o, plein = f => ({ fill: f, "stroke-width": 2.2 });
    return repeter(o, (x, y, q) => { const k = q / 64;
      const p = (dx, dy, s, f) => T(`M${x + (dx - 14 * s) * k} ${y + (dy + 8 * s) * k}l${4 * s * k} ${-15 * s * k}l${13 * s * k} ${-5 * s * k}l${11 * s * k} ${11 * s * k}l${-4 * s * k} ${12 * s * k}l${-14 * s * k} ${4 * s * k}z`, plein(f));
      return [p(-10, -4, 1.15, S.pierre), p(13, 6, 1, S.pierre_claire), p(-9, 18, .6, S.pierre_claire)]; });
  }
  function feu({ S, w, h, C, T }) {
    const x = w / 2, y = h / 2, q = Math.min(w, h);
    return [...Array.from({ length: 9 }, (_, i) => C(x + Math.cos(i * .698) * q * .35, y + Math.sin(i * .698) * q * .35, q * .1, S.pierre, FIN)),
      T(`M${x - 13} ${y + 9}l26-12M${x - 13} ${y - 3}l26 12`, { stroke: S.bois, "stroke-width": 6 }),
      T(`M${x} ${y - 19}q15 14 8 24q-8 9-16 0q-6-8 2-13q5-4 6-11z`, { fill: "#e8862e" }), T(`M${x} ${y - 5}q6 7 2 11q-4 3-6-1q-1-5 4-10z`, { fill: "#f7d774", stroke: "none" })];
  }
  function voiture({ S, w, h, R, C }) {
    return [...[.2, .74].flatMap(k => [.08, .8].map(v => R(w * k, h * v, w * .13, h * .12, S.encre, 3))), R(4, h * .15, w - 8, h * .7, S.tissu, h * .2),
      R(w * .26, h * .23, w * .14, h * .54, S.eau, 5, FIN), R(w * .42, h * .23, w * .3, h * .54, S.tissu, 4, FIN), R(w * .74, h * .25, w * .09, h * .5, S.eau, 4, FIN), ...[.26, .74].map(v => C(11, h * v, 4, S.metal, FIN))];
  }

  function console({ S, w, h, m, R, C, T }) {
    const nb = Math.max(1, Math.round(w / 64)), l = (w - 2 * m) / nb;
    return [R(m, h * .2, w - 2 * m, h * .62, S.pierre, 4), ...Array.from({ length: nb }, (_, i) => m + i * l).flatMap(x => [
      R(x + 5, h * .12, l - 10, h * .3, S.eau, 3), T(`M${x + 10} ${h * .22}h${l * .35}M${x + 10} ${h * .32}h${l * .55}`, { stroke: S.pierre_claire }),
      R(x + 7, h * .52, l * .5, h * .2, S.pierre_claire, 2, FIN), C(x + l * .72, h * .62, 3.5, S.tissu, FIN), C(x + l * .86, h * .62, 3.5, S.metal, FIN)])];
  }
  function serveurs({ S, w, h, m, R, C }) {
    const nb = Math.max(1, Math.round(w / 48)), l = (w - 2 * m) / nb;
    return Array.from({ length: nb }, (_, i) => m + i * l).flatMap((x, i) => [R(x, h * .1, l, h * .8, S.encre, 2, { stroke: S.pierre }),
      ...[0, 1, 2, 3].flatMap(k => [R(x + 4, h * (.17 + k * .17), l - 8, h * .12, S.pierre, 1, FIN),
        C(x + l - 10, h * (.23 + k * .17), 2.4, (i + k) % 3 ? S.eau : S.metal, SANS)])]);
  }
  function machine({ S, w, h, m, R, C, T }) {
    const x = w / 2, y = h / 2, q = Math.min(w, h) * .3;
    return [R(m, m, w - 2 * m, h - 2 * m, S.pierre, 6), ...(w > 1.4 * h ? [.12, .88].map(k => T(`M${w * k} ${m + 8}V${h - m - 8}`, { stroke: S.metal, "stroke-width": 6 })) : []),
      C(x, y, q, S.metal), C(x, y, q * .72, S.encre), C(x, y, q * .5, S.eau, FIN), T(Array.from({ length: 6 }, (_, i) => { const c = Math.cos(i * 1.047), s = Math.sin(i * 1.047);
        return `M${n(x + c * q * .5)} ${n(y + s * q * .5)}L${n(x + c * q)} ${n(y + s * q)}`; }).join(""), { stroke: S.pierre_claire, "stroke-width": 2.4 })];
  }
  function distributeur(o) {
    const { S, R, C } = o, teintes = [S.tissu, S.metal, S.feuille];
    return repeter(o, (x, y, q) => [R(x - q * .38, y - q * .42, q * .76, q * .84, S.tissu, 4), R(x - q * .3, y - q * .34, q * .42, q * .5, S.pierre_claire, 2, FIN),
      ...[0, 1, 2, 3, 4, 5].map(i => C(x - q * (.22 - i % 3 * .13), y - q * (.22 - Math.floor(i / 3) * .22), q * .045, teintes[i % 3], SANS)),
      R(x + q * .19, y - q * .2, q * .12, q * .2, S.metal, 1, FIN), R(x - q * .28, y + q * .24, q * .4, q * .1, S.encre, 1, SANS)]);
  }
  function guichet({ S, w, h, m, R, T }) {
    const nb = Math.max(1, Math.round(w / 90)), l = (w - 2 * m) / nb;
    return [R(m, h * .22, w - 2 * m, h * .56, S.bois, 3), ...Array.from({ length: nb }, (_, i) => m + i * l).flatMap(x => [
      R(x + 6, h * .42, l - 12, h * .13, S.eau, 1, FIN), R(x + l * .32, h * .6, l * .36, h * .12, S.pierre_claire, 1, FIN)]),
      T(Array.from({ length: nb + 1 }, (_, i) => `M${n(m + i * l)} ${n(h * .12)}V${n(h * .88)}`).join(""), { "stroke-width": 4 })];
  }
  function plante(o) {
    const { S, C, O } = o;
    return repeter(o, (x, y, q) => [C(x, y, q * .24, S.bois), ...Array.from({ length: 7 }, (_, i) => O(x, y - q * .24, q * .09, q * .2, i % 2 ? S.feuille : S.feuille_claire,
      { ...FIN, transform: `rotate(${i * 51.4} ${n(x)} ${n(y)})` })), C(x, y, q * .07, S.feuille, FIN)]);
  }
  function totem(o) {
    const { S, C, T } = o;
    return repeter(o, (x, y, q) => [C(x, y, q * .42, S.bois), C(x, y, q * .32, S.bois_clair, FIN), T(`M${n(x - q * .2)} ${n(y - q * .2)}l${n(q * .13)} ${n(q * .08)}M${n(x + q * .2)} ${n(y - q * .2)}l${n(-q * .13)} ${n(q * .08)}`, { "stroke-width": 3 }),
      C(x - q * .12, y - q * .04, q * .06, S.metal, FIN), C(x + q * .12, y - q * .04, q * .06, S.metal, FIN),
      T(`M${n(x - q * .16)} ${n(y + q * .12)}h${n(q * .32)}l${n(-q * .08)} ${n(q * .1)}h${n(-q * .16)}z`, { fill: S.tissu })]);
  }
  function nid({ S, w, h, O }) {
    const x = w / 2, y = h / 2;
    return [O(x, y, w * .43, h * .43, S.bois), ...[0, 1, 2, 3, 4].map(i => O(x, y, w * .38, h * .31, "none", { stroke: i % 2 ? S.encre : S.bois_clair, "stroke-width": 2, transform: `rotate(${i * 36} ${n(x)} ${n(y)})` })),
      O(x, y, w * .25, h * .25, S.encre, SANS), ...[[-8, 3], [8, 4], [0, -7]].map(([a, b]) => O(x + a, y + b, 6.5, 8.5, S.pierre_claire, FIN))];
  }
  function moto({ S, w, h, R, O, C, T }) {
    const y = h / 2;
    return [...[.17, .83].map(k => R(w * k - w * .13, y - 5, w * .26, 10, S.encre, 5)), T(`M${w * .72} ${y - h * .26}Q${w * .66} ${y} ${w * .72} ${y + h * .26}`, { "stroke-width": 4 }),
      R(w * .26, y - 8, w * .24, 16, S.encre, 6), O(w * .58, y, w * .14, h * .15, S.tissu), C(w * .79, y, 4.5, S.metal, FIN)];
  }
  function conteneur({ S, w, h, m, R, T }) {
    const pas = Math.max(5, Math.round((w - 2 * m) / 12));
    return [R(m, m, w - 2 * m, h - 2 * m, S.tissu, 1), T(Array.from({ length: pas - 1 }, (_, i) => `M${n(m + (i + 1) * (w - 2 * m) / pas)} ${m + 4}V${n(h - m - 4)}`).join(""), { opacity: .55 }),
      ...[m, w - m - 6].flatMap(x => [m, h - m - 6].map(y => R(x, y, 6, 6, S.metal, 0, FIN)))];
  }
  function camion({ S, w, h, m, R, T }) {
    return [...[.1, .24, .8].flatMap(k => [.06, .82].map(v => R(w * k, h * v, w * .1, h * .12, S.encre, 3))), R(w * .72, h * .16, w * .25, h * .68, S.tissu, 6), R(w * .85, h * .22, w * .07, h * .56, S.eau, 3, FIN),
      R(m, h * .12, w * .69 - m, h * .76, S.pierre_claire, 2), T([.2, .37, .54].map(k => `M${n(w * k)} ${n(h * .16)}V${n(h * .84)}`).join(""), { opacity: .5 })];
  }

  function meuble(o, S, X, Y, e, u) {
    const L = o.l * e, H = o.h * e, debout = H > L * 1.05, long = debout ? H : L, court = debout ? L : H;
    const k = Math.min(court, u * 1.3) / 64, w = long / k, h = court / k, t = outils(S, w, h), dessin = reconnaitre(o.texte), rond = Boolean(o.rond);
    const plein = () => rond ? t.O(w / 2, h / 2, w * .4, h * .4, S.pierre) : t.R(6, 6, w - 12, h - 12, S.bois_clair, 4);
    const place = trace("g", { transform: `translate(${n(X(o.x + o.l / 2))} ${n(Y(o.y + o.h / 2))})${debout ? " rotate(90)" : ""} scale(${k.toFixed(3)}) translate(${n(-w / 2)} ${n(-h / 2)})` },
      ...(dessin ? dessin({ ...t, rond }) : [plein()]));
    const g = trace("g", {}, trace("g", { class: "meuble" }, place));
    if (!o.texte) return g;
    g.prepend(trace("title", {}, o.texte));
    // Un objet sans dessin à lui dit son nom, s'il y tient lisiblement ; les autres le disent au survol.
    const corps = Math.min(26, L * .84 / (o.texte.length * .52), H * .55);
    if (!dessin && corps >= 13) g.append(trace("text", { x: X(o.x + o.l / 2), y: Y(o.y + o.h / 2) + corps * .35, "font-size": n(corps), fill: S.texte, class: "legende", stroke: S.cartouche, "stroke-width": 4, "paint-order": "stroke" }, o.texte));
    return g;
  }

  /** Décor d'un plan. `occupes` : rectangles [x, y, l, h] à l'écran que les noms évitent. */
  function decor(p, jeu, { X, Y, e, cases, occupes = [] }) {
    const S = style(jeu), id = `plan${++numero}`, u = cases ? e : Math.min(90, Math.max(45, e)), r = hasard();
    const largeur = Math.max(...p.pieces.map(q => X(q.x + q.l))), hauteur = Math.max(...p.pieces.map(q => Y(q.y + q.h))), marge = Math.max(24, u * .75);
    const forme = (q, a) => q.rond
      ? trace("ellipse", { cx: X(q.x + q.l / 2), cy: Y(q.y + q.h / 2), rx: q.l * e / 2, ry: q.h * e / 2, ...a })
      : trace("rect", { x: X(q.x), y: Y(q.y), width: q.l * e, height: q.h * e, ...a });
    const sol = q => S.sols[q.sol] ? q.sol : S.sols[S.sol] ? S.sol : "dalles", mur = Math.min(18, Math.max(7, u * .2)), genres = [...new Set(p.pieces.map(sol))];

    // Traits d'encre autour du bâtiment, comme sur une carte dessinée à la main.
    const traits = [], touffe = (x, y) => {
      const a = r() * Math.PI, l = u * (.12 + r() * .06), c = Math.cos(a), s = Math.sin(a);
      for (const o of [-u * .09, 0, u * .09]) traits.push(`M${n(x - s * o - c * l)} ${n(y + c * o - s * l)}L${n(x - s * o + c * l)} ${n(y + c * o + s * l)}`);
    };
    for (const q of p.pieces) {
      const x = X(q.x), y = Y(q.y), l = q.l * e, h = q.h * e, pas = u * .25;
      const bord = (a, b, nx, ny) => { for (const d of [.16, .4]) if (d < .2 || r() > .35) touffe(a + (nx * d + (r() - .5) * .12) * u, b + (ny * d + (r() - .5) * .12) * u); };
      if (q.rond) {
        const tour = Math.ceil(Math.PI * (l + h) / 2 / pas);
        for (let i = 0; i < tour; i++) { const a = i / tour * 2 * Math.PI, c = Math.cos(a), s = Math.sin(a); bord(x + l / 2 * (1 + c), y + h / 2 * (1 + s), c, s); }
      } else {
        for (let i = -.8; i * pas < l + .8 * pas; i++) { bord(x + i * pas, y, 0, -1); bord(x + i * pas, y + h, 0, 1); }
        for (let i = -.8; i * pas < h + .8 * pas; i++) { bord(x, y + i * pas, -1, 0); bord(x + l, y + i * pas, 1, 0); }
      }
    }
    const defs = trace("defs", {}, ...genres.map(g => motif(`${id}-${g}`, g, S, u)), ...p.pieces.map((q, i) => trace("clipPath", { id: `${id}-p${i}` }, forme(q, {}))));
    const fond = [defs, trace("path", { d: traits.join(""), stroke: S.hachure, "stroke-width": n(Math.max(1, u * .026)), "stroke-linecap": "round", fill: "none" }),
      // Sol, assombri au pied des murs.
      ...p.pieces.map((q, i) => trace("g", { "clip-path": `url(#${id}-p${i})` }, forme(q, { fill: `url(#${id}-${sol(q)})` }),
        ...[.88, .75, .64, .53, .44, .34].map(v => forme(q, { fill: "none", stroke: "#000", "stroke-width": n(v * u), opacity: .055 }))))];
    const trait = (couleur, l, a = {}) => p.pieces.map(q => forme(q, { fill: "none", stroke: couleur, "stroke-width": n(l), ...a }));
    const portes = p.portes.map(d => {
      const demi = cases ? e * .42 : Math.min(30, u * .42), l = Math.max(5, mur * .45);
      return trace("g", { transform: `translate(${n(X(d.x))} ${n(Y(d.y))})${d.sens === "v" ? " rotate(90)" : ""}` },
        trace("rect", { x: -demi, y: -mur * .75, width: 2 * demi, height: mur * 1.5, fill: S.sols[genres[0]][0] }),
        trace("rect", { x: -demi, y: -l / 2, width: 2 * demi, height: l, rx: 2, fill: S.porte, stroke: S.encre, "stroke-width": 2 }),
        ...[-demi, demi].map(x => trace("rect", { x: x - mur * .38, y: -mur * .88, width: mur * .76, height: mur * 1.76, rx: 1.5, fill: S.montant, stroke: S.encre, "stroke-width": 2 })));
    });
    const murs = [trace("g", { "pointer-events": "none" }, ...trait(S.lisere || S.encre, mur + 5), ...trait(S.mur, mur),
      ...(S.joint === S.mur ? [] : trait(S.joint, mur, { "stroke-dasharray": `2 ${n(u * .42)}` })))];
    const mobilier = (p.obstacles || []).map(o => meuble(o, S, X, Y, e, u));

    // Un nom se pose en haut de sa pièce, sinon là où il ne couvre rien.
    const pris = [...occupes, ...(p.obstacles || []).map(o => [X(o.x), Y(o.y), o.l * e, o.h * e]), ...p.reperes.map(q => [X(q.x) - 30, Y(q.y) - 8, 60, 42])];
    const noms = p.pieces.filter(q => q.nom).map(q => {
      const corps = Math.min(26, (q.l * e - 2 * mur) * .84 / (q.nom.length * .52)), l = q.nom.length * corps * .52 + corps, h = corps * 1.35, cx = X(q.x + q.l / 2);
      const haut = Y(q.y) + mur / 2 + 4 + h / 2 + (q.rond ? q.h * e * .1 : 0), bas = Y(q.y + q.h) - mur / 2 - 4 - h / 2 - (q.rond ? q.h * e * .1 : 0);
      const places = [haut, ...Array.from({ length: 13 }, (_, i) => bas - (bas - haut) * i / 12)];
      const gene = y => pris.reduce((s, [a, b, c, d]) => s + Math.max(0, Math.min(cx + l / 2, a + c) - Math.max(cx - l / 2, a)) * Math.max(0, Math.min(y + h / 2, b + d) - Math.max(y - h / 2, b)), 0);
      const y = places.find(y => gene(y) < l * h * .08) ?? places.reduce((a, b) => gene(b) < gene(a) ? b : a);   // un rien de recouvrement passe
      return trace("g", { "pointer-events": "none" }, trace("rect", { x: n(cx - l / 2), y: n(y - h / 2), width: n(l), height: n(h), rx: 4, fill: S.cartouche, stroke: S.encre, "stroke-width": 1.6, opacity: .92 }),
        trace("text", { x: n(cx), y: n(y + corps * .34), "font-size": n(corps), "font-style": "italic", fill: S.texte }, q.nom));
    });
    const reperes = p.reperes.flatMap(q => [trace("circle", { cx: X(q.x), cy: Y(q.y), r: 8, fill: S.case, stroke: S.encre, "stroke-width": 2 }),
      trace("text", { x: X(q.x), y: Y(q.y) + 28, "font-size": 20, fill: S.texte, stroke: S.cartouche, "stroke-width": 5, "paint-order": "stroke" }, q.texte || "")]);
    const habiller = e => {
      for (const [k, v] of [["--plan-case", S.case], ["--plan-encre", S.encre], ["--plan-papier", S.papier]]) e.style.setProperty(k, v);
      return e;
    };
    return { cadre: [-marge, -marge, largeur + 2 * marge, hauteur + 2 * marge].map(n).join(" "), fond, dessus: [...murs, ...mobilier, trace("g", { "pointer-events": "none" }, ...portes), ...reperes], noms, habiller };
  }
  return { decor };
})();
