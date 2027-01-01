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
      beton: ["#aaa59b", "#aaa59b", "#aaa59b", "#807b72"], tapis: ["#96584f", "#96584f", "#96584f", "#6f3a36"],
      route: ["#6f6e6c", "#6f6e6c", "#6f6e6c", "#55534f"], paves: ["#a39a8a", "#b0a796", "#968d7d", "#6f6759"], sable: ["#dcc48d", "#dcc48d", "#dcc48d", "#b99c62"],
      neige: ["#e9eff3", "#e9eff3", "#e9eff3", "#bccbd6"], glace: ["#bfdbe6", "#bfdbe6", "#bfdbe6", "#8fb5c6"], boue: ["#86694a", "#86694a", "#86694a", "#5f4830"],
      roche: ["#9a938a", "#9a938a", "#9a938a", "#6d665e"], metal: ["#9aa3a8", "#a5aeb3", "#8f989d", "#646c71"], grille: ["#4d5559", "#4d5559", "#4d5559", "#8b959b"],
      marbre: ["#e6e1d8", "#d5cec2", "#efebe4", "#a9a093"], moquette: ["#8c4a55", "#8c4a55", "#8c4a55", "#b98a5c"], pont: ["#a98258", "#9d774e", "#b48d63", "#6f5233"],
      foret: ["#7d8450", "#7d8450", "#7d8450", "#565c34"], marais: ["#6f7a52", "#6f7a52", "#6f7a52", "#4a5638"], lave: ["#3a2623", "#3a2623", "#3a2623", "#f2701d"], abime: ["#1d262b", "#1d262b", "#1d262b", "#3c4a52"], vide: ["#0b0e1c", "#0b0e1c", "#0b0e1c", "#dfe6ff"]
    }
  };
  /* Ce qui borde une pièce, quand le plan ne le dit pas (« bord »). Les autres sols ont des murs. */
  const BORDS = { herbe: "haie", terre: "rochers", foret: "arbres", roche: "rochers", lave: "rochers", eau: "rive", marais: "rive", sable: "ouvert", neige: "ouvert", glace: "ouvert", boue: "ouvert", abime: "ouvert", vide: "ouvert", route: "trottoir", paves: "ouvert" };
  const RUE = /^(?!.*(souterrain|couvert|interieur))(le |la |les |l'|grande? |petite? )*(rues?|ruelles?|trottoirs?|avenue|boulevard|chaussee|places?|placette|parvis|esplanade|quais?|terrasse|toits?|parking|piste|tarmac|marche)\b/;
  const NATURE = new Set(["herbe", "terre", "foret", "sable", "boue", "marais", "roche", "neige"]), DEHORS = new Set([...NATURE, "eau", "glace", "lave", "vide", "abime", "route", "paves"]);
  const style = jeu => {
    const s = jeu?.plan?.style || {};
    // Un jeu sombre assombrit aussi les sols qu'il n'a pas redéfinis.
    const clarte = c => rvb(c).reduce((a, b) => a + b), k = s.sols?.dalles ? Math.min(1, Math.max(.4, clarte(s.sols.dalles[0]) / clarte(STYLE.sols.dalles[0]))) : 1;
    const ajuster = (nom, c) => ["lave", "vide", "abime"].includes(nom) ? c : c.map(x => meler(x, "#000000", (1 - k) * (["neige", "glace"].includes(nom) ? .45 : 1)));
    return { ...STYLE, ...s, sols: { ...Object.fromEntries(Object.entries(STYLE.sols).map(([nom, c]) => [nom, ajuster(nom, c)])), ...s.sols } };
  };
  // Toujours la même suite : le plan ne change pas d'aspect chaque fois qu'il est redessiné.
  const hasard = () => { let s = 42; return () => (s = s * 1664525 + 1013904223 >>> 0) / 2 ** 32; };
  const n = x => x.toFixed(1);
  let numero = 0;
  /** Une suite propre à chaque pièce et à chaque meuble : tous différents, et toujours les mêmes d'un affichage à l'autre. */
  const graine = (...cles) => {
    let s = 2166136261;
    for (const c of cles.join("|")) s = Math.imul(s ^ c.codePointAt(0), 16777619) >>> 0;
    return () => { s = s + 0x6D2B79F5 >>> 0; let x = Math.imul(s ^ s >>> 15, 1 | s); x = x + Math.imul(x ^ x >>> 7, 61 | x) ^ x; return ((x ^ x >>> 14) >>> 0) / 2 ** 32; };
  };
  const rvb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
  /** Couleur entre a et b : les variantes restent dans la palette du jeu. */
  const meler = (a, b, k) => "#" + rvb(a).map((x, i) => Math.round(x + (rvb(b)[i] - x) * k).toString(16).padStart(2, "0")).join("");
  const sansAccent = texte => texte.normalize("NFD").replace(/\p{M}/gu, "").replace(/’/g, "'").replace(/œ/g, "oe").toLowerCase();

  /* L'état du lieu, en mots simples (« abandonné, nuit ») : il change les sols, les meubles et la lumière, jamais les cases. */
  const AMBIANCES = [["abandon", /abandon|ruine|delabr|desaffect|poussier/], ["luxe", /lux|riche|noble|palais/], ["inonde", /inond|submerg/], ["neige", /neig|glac|givr/],
    ["nuit", /nuit|sombre|obscur|noir/], ["pluie", /plui|humide|orage/], ["brule", /brul|incendi|calcin/], ["sang", /sang|massacre|carnage/], ["espace", /\bespace\b|\borbit|interstellaire/], ["mer", /\ben mer\b|haute mer|grand large|sous-?marin|\bocean/], ["brume", /brum|brouillard|fumee?\b|fume\b|vapeur/]];
  const lireAmbiance = texte => { const nu = sansAccent([texte || ""].flat().join(" ")); return new Set(AMBIANCES.filter(([, mots]) => mots.test(nu)).map(([nom]) => nom)); };

  /* Grain des sols : un seul carré de bruit sans raccord, calculé une fois en pixels. Bien plus léger à zoomer qu'un filtre SVG. */
  let grainFait = null;
  function grain() {
    if (grainFait) return grainFait;
    const T = 256, toile = document.createElement("canvas"), r = graine("grain"), image = new ImageData(T, T), somme = new Float32Array(T * T);
    toile.width = toile.height = T;
    for (const [cote, poids] of [[4, .28], [8, .32], [16, .3], [64, .45], [256, .6]]) {
      const g = Float32Array.from({ length: cote * cote }, () => r() * 2 - 1), doux = x => x * x * (3 - 2 * x);
      for (let y = 0; y < T; y++) for (let x = 0; x < T; x++) {
        const a = x * cote / T, b = y * cote / T, i = Math.floor(a), j = Math.floor(b), fx = doux(a - i), fy = doux(b - j), i2 = (i + 1) % cote, j2 = (j + 1) % cote;
        somme[y * T + x] += poids * ((g[j * cote + i] * (1 - fx) + g[j * cote + i2] * fx) * (1 - fy) + (g[j2 * cote + i] * (1 - fx) + g[j2 * cote + i2] * fx) * fy);
      }
    }
    somme.forEach((v, i) => image.data.set(v < 0 ? [0, 0, 0, Math.min(110, -v * 74)] : [255, 255, 255, Math.min(60, v * 36)], i * 4));
    toile.getContext("2d").putImageData(image, 0, 0);
    return grainFait = toile.toDataURL();
  }
  /** Contour irrégulier et fermé : tache, flaque, congère, buisson, rocher. */
  function tache(x, y, rx, ry, r, creux = .35, bouts = 9) {
    const p = Array.from({ length: bouts }, (_, i) => { const a = i / bouts * 2 * Math.PI, k = 1 - creux * r(); return [x + Math.cos(a) * rx * k, y + Math.sin(a) * ry * k]; });
    const m = i => [(p[i % bouts][0] + p[(i + 1) % bouts][0]) / 2, (p[i % bouts][1] + p[(i + 1) % bouts][1]) / 2].map(n).join(" ");
    return `M${m(0)}` + p.map((_, i) => `Q${p[(i + 1) % bouts].map(n).join(" ")} ${m(i + 1)}`).join("") + "Z";
  }

  /* Un motif de six cases de côté, qui se répète sans raccord visible. */
  function motif(id, genre, S, u) {
    const c = S.sols[genre], r = hasard(), T = 6 * u, au = () => c[Math.floor(r() * 3)], g = [trace("rect", { width: T, height: T, fill: c[0] })], clair = [], sombre = [];
    // Une arête claire en haut à gauche, une sombre en bas à droite : la dalle prend de l'épaisseur.
    const biseau = (x, y, l, h) => { clair.push(`M${n(x + 1)} ${n(y + h - 1)}V${n(y + 1)}H${n(x + l - 1)}`); sombre.push(`M${n(x + l - 1)} ${n(y + 1)}V${n(y + h - 1)}H${n(x + 1)}`); };
    const rect = (x, y, l, h, fill) => g.push(trace("rect", { x: n(x), y: n(y), width: n(l), height: n(h), fill }));
    if (["dalles", "parquet", "carrelage", "pont", "paves", "metal", "marbre"].includes(genre)) g[0].setAttribute("fill", c[3]);
    if (genre === "dalles") for (let y = 0; y < 6; y++) {
      const premiere = au();
      for (let x = y % 2 ? -.5 : 0; x < 6; x++) {
        // La dalle coupée par le bord droit est la même que celle du bord gauche.
        const j = u * .02, teinte = y % 2 && (x < 0 || x > 5) ? premiere : au();
        rect(x * u + j, y * u + j, u - 2 * j, u - 2 * j, teinte);
        biseau(x * u + j, y * u + j, u - 2 * j, u - 2 * j);
        if (x >= 0 && x <= 5 && r() < .16) g.push(trace("path", { d: `M${n((x + .2) * u)} ${n((y + .2 + r() * .6) * u)}l${n(u * .2)} ${n(u * .12)}l${n(u * .1)} ${n(-u * .08)}l${n(u * .2)} ${n(u * .1)}`, stroke: c[3], fill: "none", "stroke-width": n(u * .023) }));
      }
    } else if (genre === "parquet" || genre === "pont") for (let i = 0, p = genre === "pont" ? 2 : 1; i < 24 / p; i++) {
      const debut = r() * u, bouts = [debut];
      while (bouts.at(-1) + 1.3 * u < debut + T - u) bouts.push(bouts.at(-1) + u * (1.3 + r()));
      bouts.push(debut + T);
      for (let k = 1; k < bouts.length; k++) {
        const teinte = au(), a = bouts[k - 1], l = bouts[k] - a - u * .02;
        for (const x of [a, a - T]) if (x < T && x + l > 0) {
          const y = i * p * u / 4;
          rect(x, y + u * .01, l, u * (.25 * p - .02), teinte);
          clair.push(`M${n(x + 1)} ${n(y + u * .03)}H${n(x + l - 1)}`);
          sombre.push(`M${n(x + l * .15)} ${n(y + u * .1)}h${n(l * .5)}M${n(x + l * .35)} ${n(y + u * .17)}h${n(l * .45)}`, ...[x + u * .06, x + l - u * .06].map(a => `M${n(a)} ${n(y + u * .12)}h.1`));   // veines et clous
        }
      }
    } else if (genre === "carrelage") {
      for (let y = 0; y < 12; y++) for (let x = 0; x < 12; x++) { rect(x * u / 2 + .5, y * u / 2 + .5, u / 2 - 1, u / 2 - 1, c[(x + y) % 2]); biseau(x * u / 2 + .5, y * u / 2 + .5, u / 2 - 1, u / 2 - 1); }
    } else if (genre === "paves") for (let y = 0; y < 15; y++) for (let x = 0; x < 12; x++) {
      const a = (x + y % 2 / 2) * u / 2, b = y * u * .4, teinte = meler(au(), c[3], r() * .25);
      for (const k of a + u / 2 > T ? [a, a - T] : [a]) g.push(trace("rect", { x: n(k + 1), y: n(b + 1), width: n(u / 2 - 2), height: n(u * .4 - 2), rx: n(u * .09), fill: teinte }));
      clair.push(`M${n(a + u * .09)} ${n(b + 2)}h${n(u * .3)}`);
    } else if (genre === "metal") for (let y = 0; y < 3; y++) for (let x = 0; x < 3; x++) {
      const a = x * 2 * u + 1, b = y * 2 * u + 1, k = 2 * u - 2;
      rect(a, b, k, k, au());
      biseau(a, b, k, k);
      if (r() < .35) for (let i = 1; i < 6; i++) sombre.push(`M${n(a + k * .2)} ${n(b + k * i / 6)}H${n(a + k * .8)}`);
      for (const [i, j] of [[.07, .07], [.93, .07], [.07, .93], [.93, .93]]) g.push(trace("circle", { cx: n(a + k * i), cy: n(b + k * j), r: n(u * .035), fill: c[3] }));
    } else if (genre === "marbre") for (let y = 0; y < 3; y++) for (let x = 0; x < 3; x++) {
      const a = x * 2 * u + .5, b = y * 2 * u + .5, k = 2 * u - 1;
      rect(a, b, k, k, c[(x + y) % 3]);
      biseau(a, b, k, k);
      g.push(trace("path", { d: `M${n(a + k * r() * .5)} ${n(b)}q${n(k * .3)} ${n(k * .2)} ${n(k * .2)} ${n(k * .5)}t${n(k * .25)} ${n(k * .5)}M${n(a)} ${n(b + k * r())}q${n(k * .2)} ${n(-k * .1)} ${n(k * .45)} ${n(k * .05)}`, stroke: c[3], "stroke-width": n(u * .025), opacity: .5, fill: "none" }));
    } else if (genre === "grille") {
      const d = Array.from({ length: 24 }, (_, i) => `M${n((i + .5) * u / 4)} 0V${n(T)}M0 ${n((i + .5) * u / 4)}H${n(T)}`).join("");
      g.push(trace("path", { d, stroke: c[3], "stroke-width": n(u * .05), opacity: .7 }), trace("path", { d: [0, 2, 4].map(k => `M${k * u} 0V${n(T)}M0 ${k * u}H${n(T)}`).join(""), stroke: c[3], "stroke-width": n(u * .14) }));
    } else if (genre === "moquette") {
      for (let y = 0; y < 6; y++) for (let x = 0; x < 6; x++) { const a = (x + .5) * u, b = (y + .5) * u, k = u * .3; clair.push(`M${n(a)} ${n(b - k)}L${n(a + k)} ${n(b)}L${n(a)} ${n(b + k)}L${n(a - k)} ${n(b)}Z`); g.push(trace("circle", { cx: n(a), cy: n(b), r: n(u * .07), fill: c[3], opacity: .8 }), trace("circle", { cx: x * u, cy: y * u, r: n(u * .05), fill: c[3], opacity: .6 })); }
    } else if (genre === "lave") {
      for (let i = 0; i < 46; i++) { const k = u * (.35 + r() * .5), x = k + r() * (T - 2 * k), y = k + r() * (T - 2 * k); g.push(trace("path", { d: tache(x, y, k, k * .8, r, .4, 7), fill: meler(c[0], "#000000", r() * .4), stroke: c[3], "stroke-width": n(u * .07) })); }
    } else if (genre === "vide") {
      for (let i = 0; i < 90; i++) g.push(trace("circle", { cx: n(r() * T), cy: n(r() * T), r: n(u * (.012 + r() ** 4 * .05)), fill: c[3], opacity: n(.3 + r() * .7) }));
    } else if (genre === "roche") {
      for (let i = 0; i < 40; i++) { const k = u * (.3 + r() * .7), x = k + r() * (T - 2 * k), y = k + r() * (T - 2 * k); g.push(trace("path", { d: tache(x, y, k, k * .75, r, .45, 6), fill: meler(c[0], r() < .5 ? c[3] : "#ffffff", r() * .22), stroke: c[3], "stroke-width": n(u * .03), "stroke-opacity": .6 })); }
    } else if (genre === "foret") {
      for (let i = 0; i < 170; i++) { const x = (.2 + r() * 5.6) * u, y = (.2 + r() * 5.6) * u, k = u * (.05 + r() * .06); g.push(trace("ellipse", { cx: n(x), cy: n(y), rx: n(k * 1.7), ry: n(k), transform: `rotate(${Math.floor(r() * 180)} ${n(x)} ${n(y)})`, fill: [c[3], S.bois_clair, S.feuille, S.bois][i % 4], opacity: .55 })); }
    } else {
      const traits = [], points = [], nombre = { route: 150, sable: 70, neige: 26, glace: 0, abime: 0, boue: 60, marais: 150, terre: 110, herbe: 190, eau: 60, beton: 60, tapis: 0 }[genre] ?? 60;
      for (let i = 0; i < nombre; i++) {
        const x = (.2 + r() * 5.6) * u, y = (.2 + r() * 5.6) * u, k = u / 64;
        if (genre === "eau") traits.push(`M${n(x)} ${n(y)}q${n(5 * k)} ${n(-6 * k)} ${n(10 * k)} 0t${n(10 * k)} 0`);
        else if (genre === "herbe" || genre === "marais" || genre === "terre" && r() < .35) traits.push(`M${n(x)} ${n(y)}q${n(-2 * k)} ${n(-6 * k)} ${n(-5 * k)} ${n(-8 * k)}M${n(x)} ${n(y)}q0 ${n(-7 * k)} ${n(k)} ${n(-10 * k)}M${n(x)} ${n(y)}q${n(3 * k)} ${n(-5 * k)} ${n(6 * k)} ${n(-7 * k)}`);
        else points.push(trace("circle", { cx: n(x), cy: n(y), r: n((.8 + r() * 2) * k), fill: c[3], opacity: .55 }));
      }
      if (["sable", "neige", "abime"].includes(genre)) for (let i = 0; i < 9; i++) traits.push(`M0 ${n((i + .5) * T / 9)}c${n(T / 6)} ${n(-u * .22)} ${n(T / 3)} ${n(u * .22)} ${n(T / 2)} 0s${n(T / 3)} ${n(u * .22)} ${n(T / 2)} 0`);
      if (genre === "glace") for (let i = 0; i < 16; i++) { const x = r() * 4.6 * u, y = (1.3 + r() * 4.4) * u; clair.push(`M${n(x)} ${n(y)}l${n(u * (.5 + r() * .8))} ${n(-u * (.4 + r() * .8))}`); }
      if (genre === "beton") for (const k of [0, 3]) traits.push(`M${n(k * u)} 0V${n(T)}M0 ${n(k * u)}H${n(T)}`);   // joints de dilatation
      if (genre === "tapis") for (let i = 0; i < 24; i++) traits.push(`M0 ${n((i + .5) * u / 4)}H${T}`);
      g.push(...points, trace("path", { d: traits.join(""), stroke: c[3], "stroke-width": n(u * .024), "stroke-linecap": "round", fill: "none", opacity: { tapis: .45, sable: .5, neige: .55 }[genre] ?? 1 }));
    }
    for (const [d, stroke, opacity] of [[sombre, "#000", .24], [clair, "#fff", .2]]) if (d.length) g.push(trace("path", { d: d.join(""), stroke, opacity, "stroke-width": n(Math.max(1, u * .028)), "stroke-linecap": "round", fill: "none" }));
    return trace("pattern", { id, width: T, height: T, patternUnits: "userSpaceOnUse" }, ...g);
  }

  const eclabousser = ({ w, h, r, T }, fill, opacity) => [T(tache(w / 2, h / 2, w * .42, h * .42, r, .4, 13), { fill, opacity, stroke: "none" }),
    ...Array.from({ length: 9 }, () => { const a = r() * 6.283, d = .36 + r() * .12, k = 1.5 + r() * 4; return T(tache(w * (.5 + Math.cos(a) * d), h * (.5 + Math.sin(a) * d), k, k * .8, r), { fill, opacity, stroke: "none" }); })];
  const sang = o => eclabousser(o, TEINTES.r, .85);
  const flaque = o => [...eclabousser(o, o.S.eau, .6), o.T(`M${n(o.w * .3)} ${n(o.h * .4)}q8-7 20-4`, { stroke: "#fff", opacity: .5 })];
  /* Mobilier, dessiné sur 64 unités de profondeur et à l'horizontale, reconnu d'après son nom. */
  const MEUBLES = [
    [/\bsang\b/, sang], [/flaque|\bhuile\b/, flaque],
    [/sapin|\bpins?\b|conifere|epicea|meleze/, sapin], [/palmier|cocotier/, palmier], [/\brails?\b|voie ferree|aiguillage/, rails], [/passerelle|ponton|\bponts?\b|planches/, passerelle],
    [/maisons?\b|immeuble|batiment|cabanes?\b|\bhuttes?\b|hangar|boutique|\btoits?\b|grange/, maison],
    [/\blampes?\b|lampadaire|\btorches?\b|lanterne|chandel|candelabre|bougies?\b|\bneons?\b|projecteur/, lampe], [/\btapis\b|carpette/, carpette], [/baignoire|\bbains?\b|jacuzzi/, baignoire],
    [/toilettes?\b|\bwc\b|latrine/, toilettes], [/\bevier|lavabo/, evier], [/cuisiniere|\bfours?\b|fourneau|gaziniere/, cuisiniere], [/\btentes?\b|bivouac/, tente],
    [/\bbarques?\b|canot|pirogue|\bbateaux?\b/, barque], [/charrette|chariot|carriole|brouette/, charrette], [/\bcages?\b|cellule/, cage], [/\bpianos?\b|clavecin|\borgues?\b/, piano],
    // Avant les autres : « console de bureau », « distributeur de caisses », « moteur de camion ».
    [/\bconsoles?\b|pupitre|terminal|terminaux|ordinateur|\becrans?\b|tableau de bord/, console], [/\bserveurs?\b|baie informatique/, serveurs],
    [/reacteur|\bmoteurs?\b|generateur|chaudiere|transformateur|\bmachines?\b/, machine], [/distributeur|\bautomates?\b/, distributeur],
    [/guichet/, guichet], [/\bplantes?\b|pot de fleurs|jardiniere|fougere/, plante], [/\btotems?\b/, totem], [/\bnids?\b/, nid],
    [/\bmotos?\b|scooter|\bvelos?\b/, moto], [/conteneur|container|\bbennes?\b/, conteneur], [/camion\b|camions\b|poids lourd|\bbus\b/, camion],
    [/\bautels?\b/, autel], [/sarcophage|\btomb|cercueil/, tombe], [/\bbancs?\b|banquette/, banc], [/coffre|\bmalles?\b/, coffre],
    [/tonneau|baril|\bfuts?\b|barrique/, tonneau], [/caisse|cageot|carton|palette/, caisse], [/comptoir|reception|accueil|enregistrement|\bbar\b|\bzinc\b/, comptoir],
    [/arbre|buisson|bosquet|\bhaies?\b|chene/, arbre], [/\btables?\b|bureau|etabli/, table], [/chaise|tabouret|fauteuil|trone/, chaise],
    [/\blits?\b|couchette|paillasse/, lit], [/escalier|echelle|marches/, escalier], [/biblioth|etagere|armoire|rayon|placard|vaisselier/, etagere],
    [/canape|\bsofas?\b|divan/, canape], [/colonne|pilier/, colonne], [/statue|idole/, statue], [/puits|fontaine|bassin|\bmares?\b/, puits],
    [/rocher|eboul|gravat|decombre|\brocs?\b|pierres/, rochers], [/\bfeux?\b|foyer|chemin[ee]e|brasero|\batre\b|\bforge\b/, feu],
    [/voiture|camionnette|fourgon|\btaxi\b|vehicule/, voiture]
  ];
  /* Banque d'objets décrits en quelques formes, avant les dessins ci-dessus. Pour en ajouter un : un motif, des réglages, des formes.
     Réglages : r répété pour remplir la place, h haut (longue ombre), p à plat (pas d'ombre), puis une lumière « #couleur:rayon ».
     Formes, en centièmes de la largeur et de la hauteur : R x y l h teinte arrondi ; C x y rayon teinte ; O x y rx ry teinte ; L x1 y1 x2 y2 teinte épaisseur ;
     P teinte x1 y1 x2 y2…  En minuscule : un détail, sans volume. Teintes : voir TEINTES. */
  const TEINTES = { b: "bois", B: "bois_clair", p: "pierre", P: "pierre_claire", t: "tissu", m: "metal", f: "feuille", F: "feuille_claire", e: "eau", k: "encre", w: "#f4f1ea", r: "#a8322a", y: "#e0b03a", o: "#e8792c" };
  const FORMES = [
    // Hôtel, maison, bureaux
    [/fauteuil/, "r", "R 14 16 72 70 t 14;r 26 34 48 46 t 6;r 14 30 12 50 t 5;r 74 30 12 50 t 5"],
    [/commode|table de (nuit|chevet)|\bchevet|buffet|\bmeubles?\b/, "", "R 4 18 92 64 b 3;r 8 24 84 52 B 2;L 50 24 50 76 k 1.5;c 42 50 5 m;c 58 50 5 m"],
    [/televis|\btele\b|ecran (geant|plat)|\btv\b/, "#8ec8e8:2", "R 6 36 88 28 k 3;r 10 41 80 12 e 1"],
    [/refrigerat|frigo|congelat/, "rh", "R 16 14 68 72 P 4;L 16 40 84 40 k 1.5;L 26 20 26 34 m 3;L 26 46 26 70 m 3"],
    [/machine a laver|lave-|seche-linge|lavomatic/, "r", "R 12 12 76 76 P 4;r 18 17 64 11 p 1;c 50 56 25 p;c 50 56 17 e"],
    [/\bdouches?\b/, "r", "R 8 8 84 84 P 3;r 14 14 72 72 e 2;c 50 50 5 m;L 14 14 34 34 m 3"],
    [/miroir|psyche/, "", "R 4 36 92 28 m 3;r 8 41 84 18 P 1;L 20 58 32 42 w 2;L 28 58 40 42 w 2"],
    [/valise|bagage|malette|sac a dos/, "r", "R 18 22 64 56 t 6;r 38 12 24 10 k 3;L 32 22 32 78 m 3;L 68 22 68 78 m 3"],
    [/barricade|sacs? de sable|chevaux de frise/, "", "O 15 54 16 30 B;O 39 46 16 30 B;O 63 54 16 30 B;O 86 47 14 30 B"],
    [/\bsacs?\b|balles? de|ballot/, "r", "O 40 58 28 28 B;O 62 42 24 24 b;L 54 24 64 18 k 3;L 30 36 40 30 k 3"],
    [/billard/, "", "R 3 8 94 84 b 6;r 9 18 82 64 f 2;c 10 19 6 k;c 90 19 6 k;c 10 81 6 k;c 90 81 6 k;c 50 18 6 k;c 50 82 6 k;c 30 50 4 w;c 62 42 4 r;c 68 56 4 y;c 66 46 4 o;c 72 49 4 e"],
    [/echiquier|jeu d'echecs|roulette|(table|tapis) de (jeu|poker)|casino/, "", "R 4 8 92 84 b 30;r 9 17 82 66 f 26;c 34 44 7 r;c 42 56 7 w;c 50 42 7 y;r 62 34 9 24 w 1;r 72 38 9 24 w 1"],
    [/ascenseur|monte-charge/, "", "R 4 4 92 92 p 2;r 11 11 78 78 P 1;L 50 11 50 89 k 2.5;P m 30 44 37 30 44 44;P m 56 56 63 70 70 56"],
    [/casiers?|vestiaire|penderie|consigne|classeur/, "h", "R 3 18 94 64 p 2;L 19 18 19 82 k 1.5;L 35 18 35 82 k 1.5;L 50 18 50 82 k 1.5;L 66 18 66 82 k 1.5;L 82 18 82 82 k 1.5;L 7 30 15 30 k 2;L 23 30 31 30 k 2;L 39 30 46 30 k 2;L 54 30 62 30 k 2;L 70 30 78 30 k 2;L 86 30 93 30 k 2"],
    [/rideau|paravent|tenture/, "h", "P t 2 42 14 30 26 46 38 30 50 46 62 30 74 46 86 30 98 44 98 62 86 50 74 66 62 50 50 66 38 50 26 66 14 50 2 62"],
    [/aquarium|vivarium|terrarium/, "#7fd0e0:2", "R 4 12 92 76 P 3;r 9 22 82 56 e 2;o 34 44 6 5 o;o 60 60 6 5 y;L 78 76 72 42 f 4;L 84 76 82 50 F 4;L 18 76 22 52 f 4"],
    [/laborat|eprouvette|microscope|fioles?\b|alchimi|paillasse de labo/, "", "R 4 14 92 72 P 3;c 20 44 9 F;c 34 56 7 e;c 47 42 8 r;r 60 30 24 38 p 2;c 72 46 8 k;L 66 62 80 62 k 2"],
    [/\bscene\b|estrade|podium|plateforme|\bring\b/, "", "R 2 2 96 96 b 2;r 5 6 90 88 B 1;L 5 28 95 28 b 1.5;L 5 50 95 50 b 1.5;L 5 72 95 72 b 1.5;c 12 90 3 y;c 37 90 3 y;c 62 90 3 y;c 88 90 3 y"],
    [/enceintes?\b|haut-parleur|\bampli|\bsono\b/, "rh", "R 22 14 56 72 k 4;c 50 34 10 p;c 50 62 17 p;c 50 62 7 k"],
    [/arcade|flipper|jeu video|machine a sous|\bslot\b/, "rh#d56bff:2", "R 22 10 56 80 t 4;r 29 17 42 28 e 2;r 27 52 46 16 k 2;c 39 60 4 r;c 50 60 4 y;c 61 60 4 F"],
    // Rue, ville
    [/feux? (tricolore|rouge|de circulation|de signalisation)/, "rh", "R 34 12 32 76 k 6;c 50 28 10 r;c 50 50 10 y;c 50 72 10 f"],
    [/poubelle|corbeille/, "r", "C 50 50 34 p;c 50 50 26 k;L 32 44 66 56 P 2;L 40 62 58 36 B 2"],
    [/\begouts?\b|plaque de rue|regard de/, "rp", "c 50 50 36 k;c 50 50 29 p;L 30 40 70 40 k 3;L 24 50 76 50 k 3;L 30 60 70 60 k 3"],
    [/barriere|cloture|grillage|palissade|rambarde|balustrade|parapet|glissiere|garde-corps|barbele/, "", "R 2 42 96 16 B 1;r 6 28 6 44 b 1;r 28 28 6 44 b 1;r 50 28 6 44 b 1;r 72 28 6 44 b 1;r 90 28 6 44 b 1"],
    [/panneaux?\b(?! (solaire|photovolta|de (controle|soute)))|pancarte|enseigne/, "r", "R 45 44 10 48 b;R 10 16 80 34 B 3;L 20 28 76 28 k 2;L 20 38 60 38 k 2"],
    [/abribus|arret de|\babri\b/, "h", "R 4 10 92 80 e 3;r 4 10 92 14 k 1;r 16 62 68 16 b 2;L 50 24 50 90 P 1.5"],
    [/\betals?\b|\bstands?\b|kiosque|echoppe|marchand|buvette/, "h", "R 3 6 94 88 w 3;r 3 6 13 88 t;r 30 6 13 88 t;r 57 6 13 88 t;r 84 6 13 88 t"],
    [/boites? aux lettres|\bbornes?\b|parcmetre|horodateur|bouche d'incendie|pompe a essence/, "r", "C 50 50 24 r;c 50 50 15 m;c 50 50 6 k"],
    [/\bcones?\b/, "r", "R 24 24 52 52 k 4;c 50 50 21 o;c 50 50 14 w;c 50 50 8 o"],
    [/passage (pieton|cloute)|zebra/, "p", "r 3 4 10 92 w;r 20 4 10 92 w;r 37 4 10 92 w;r 54 4 10 92 w;r 71 4 10 92 w;r 88 4 10 92 w"],
    [/\btrains?\b|\bwagons?\b|\brames?\b|locomotive|tramway|\btram\b/, "h", "R 1 12 98 76 P 8;r 3 20 94 10 e 2;r 3 70 94 10 e 2;r 3 42 94 16 t;L 33 12 33 88 k 2;L 66 12 66 88 k 2"],
    [/\bgrues?\b/, "h", "R 3 40 94 20 y 1;L 38 42 46 58 k 2;L 46 58 54 42 k 2;L 54 42 62 58 k 2;L 62 58 70 42 k 2;L 70 42 78 58 k 2;R 12 22 26 56 o 4;C 25 50 12 m"],
    [/tracteur|pelleteuse|bulldozer|chantier|\bengins?\b|moissonneuse/, "h", "R 4 6 34 24 k 5;R 4 70 34 24 k 5;R 66 14 22 16 k 4;R 66 70 22 16 k 4;R 18 28 76 44 y 4;r 26 34 26 32 e 3"],
    [/\bmurs?\b|murets?|cloison|\bpan de/, "h", "R 0 14 100 72 p 1;r 3 22 94 56 P 1;L 33 22 33 50 k 1.5;L 66 22 66 50 k 1.5;L 18 50 18 78 k 1.5;L 50 50 50 78 k 1.5;L 82 50 82 78 k 1.5;L 3 50 97 50 k 1.5"],
    [/piscine|\bcuves?\b(?! (medicale|de (soin|clonage|stase)))|bac a/, "", "R 2 2 96 96 P 6;r 6 9 88 82 e 4;L 20 40 40 40 w 2;L 50 62 74 62 w 2;L 30 74 44 74 w 2;L 89 30 97 30 m 3;L 89 42 97 42 m 3"],
    // Nature
    [/cactus/, "rh", "C 50 50 24 f;c 50 50 14 F;o 24 42 10 14 f;o 78 56 10 14 f"],
    [/roseau|hautes herbes|\bjoncs?\b|\bble\b|\bmais\b|algue/, "r", "L 20 84 12 22 f 5;L 34 88 30 12 F 5;L 48 86 52 18 f 5;L 62 88 70 14 F 5;L 78 84 88 26 f 5;L 40 88 20 34 F 4;L 58 88 82 40 f 4"],
    [/souche/, "r", "C 50 50 36 b;c 50 50 28 B;c 50 50 18 B;c 50 50 8 b"],
    [/\btroncs?\b|arbre (couche|abattu|mort|tombe)|\bbuches?\b|rondin/, "", "R 4 28 92 44 b 12;c 93 50 20 B;c 93 50 11 b;L 12 42 76 40 k 1.5;L 18 58 80 60 k 1.5;R 40 8 8 22 b 3"],
    [/champignon/, "r", "C 36 56 19 r;c 30 50 4 w;c 42 60 4 w;c 40 47 3 w;C 68 38 13 B;C 66 72 10 r;c 66 72 3 w"],
    [/\bfleurs?\b|massif|parterre|potager|plantation/, "rp", "c 26 30 9 r;c 26 30 4 y;c 62 24 9 w;c 62 24 4 y;c 44 56 10 t;c 44 56 4 y;c 78 60 9 y;c 78 60 4 o;c 20 78 8 w;c 20 78 3 y;L 52 84 56 70 f 3;L 36 84 30 72 F 3"],
    [/gouffre|crevasse|\btrous?\b|\bfosses?\b|precipice|cratere/, "p", "o 50 50 49 48 b;o 50 51 43 41 k;o 53 56 34 30 k"],
    [/\bcheva(l|ux)\b|betail|\bvaches?\b|monture|\bmules?\b|\blamas?\b|\banes?\b|\bboeufs?\b|chameau|\bbetes?\b/, "", "O 44 50 32 24 b;O 82 50 14 11 b;L 14 50 2 58 k 5;o 42 50 14 16 t;o 94 50 5 6 B"],
    // Spatioport, guerre, techno
    [/vaisseau|navette|chasseur stellaire|\bfusees?\b|astronef|spationef/, "h#6fd0ff:3", "P k 20 2 42 24 42 76 20 98 10 98 16 60 16 40 10 2;P P 99 50 74 36 42 30 16 34 6 42 6 58 16 66 42 70 74 64;o 76 50 9 7 e;r 24 43 36 14 p 3;r 1 42 6 16 o 2;L 62 34 62 66 k 1.5;L 40 31 40 69 k 1.5;c 30 24 4 r;c 30 76 4 r"],
    [/\bavions?\b|\bjets?\b|planeur/, "h", "P P 98 50 88 44 62 43 46 3 35 3 44 43 16 44 8 24 2 24 6 50 2 76 8 76 16 56 44 57 35 97 46 97 62 57 88 56;o 88 50 4 3 e;L 20 50 80 50 p 1.5"],
    [/helico/, "h", "R 4 46 36 8 t 2;r 2 32 5 36 t 1;O 62 50 24 20 t;o 74 50 11 13 e;L 32 12 92 88 k 2.5;L 32 88 92 12 k 2.5;c 62 50 6 m"],
    [/capsule|caisson|\bcryo|\bpods?\b/, "h#7fd0e0:2", "R 4 12 92 76 P 26;r 14 24 62 52 e 20;c 86 50 7 m;L 26 38 50 38 w 2"],
    [/antenne|parabole|\bradars?\b|satellite/, "rh", "C 50 50 40 P;c 50 50 30 p;c 50 50 5 m;L 50 50 70 28 k 3;c 70 28 6 m"],
    [/citerne|reservoir|\bsilos?\b/, "h", "R 3 14 94 72 p 30;L 26 14 26 86 k 2;L 74 14 74 86 k 2;c 50 50 12 m;L 14 34 86 34 P 3"],
    [/\bchars?\b|\btanks?\b|blinde/, "h", "R 4 8 88 18 k 4;R 4 74 88 18 k 4;R 8 20 78 60 f 4;R 56 44 42 12 f 2;C 44 50 24 F;c 40 50 9 f"],
    [/\brobots?\b|\bdrones?\b|androide|\bmechas?\b|exosquelette/, "r", "R 12 32 13 36 k 4;R 75 32 13 36 k 4;R 26 24 48 52 p 8;C 50 46 15 P;c 50 46 7 e"],
    [/tourelle|\bcanons?\b|mitrailleuse|baliste|catapulte|mortier/, "h", "C 40 50 36 p;c 40 50 25 k;R 46 40 50 20 m 3;r 90 36 8 28 k 2"],
    [/tapis roulant|convoyeur|carrousel/, "", "R 2 16 96 68 k 3;r 4 25 92 50 p 1;L 16 30 24 50 P 2;L 24 50 16 70 P 2;L 36 30 44 50 P 2;L 44 50 36 70 P 2;L 56 30 64 50 P 2;L 64 50 56 70 P 2;L 76 30 84 50 P 2;L 84 50 76 70 P 2"],
    [/portique|\bsas\b|detecteur|portail|portillon|tourniquet|teleport/, "#6fd0ff:2", "r 14 40 72 20 e 1;R 4 10 14 80 m 3;R 82 10 14 80 m 3;c 11 30 3 r;c 89 30 3 F"],
    [/hologramm|projection/, "p#6fd0ff:2.5", "c 50 50 44 k;c 50 50 36 e;p w 50 24 70 62 30 62;c 50 50 6 e"],
    [/\bbombes?\b|explosif|\bmines?\b|missile|torpille|\bobus\b/, "", "P k 16 32 2 12 2 88 16 68;R 8 30 74 40 f 10;P r 80 31 98 50 80 69;L 30 30 30 70 y 4"],
    // Soins, rituels, donjon
    [/\bportes?\b|\btrappes?\b|\bvolets?\b/, "", "R 4 10 92 80 b 3;r 12 18 76 64 B 2;L 12 50 88 50 b 2;c 82 34 5 m"],
    [/juke-?box/, "h#ffb24a:3", "R 16 10 68 80 b 20;r 24 17 52 34 y 14;r 30 23 40 22 r 10;r 26 58 48 24 k 2;L 32 64 68 64 m 2;L 32 70 68 70 m 2;L 32 76 68 76 m 2"],
    [/treuil|\bpoulie|bobine|touret|rouleaux?\b/, "r", "R 12 30 76 40 b 3;r 26 22 48 56 B 6;L 34 24 34 76 b 2;L 42 24 42 76 b 2;L 50 24 50 76 b 2;L 58 24 58 76 b 2;L 66 24 66 76 b 2"],
    [/\bpoteaux?\b|\bpiquets?\b|\btotem|potence|gibet|pilori/, "rh", "C 50 50 20 b;c 50 50 12 B;c 50 50 4 b"],
    [/harnais|\bselles?\b|vetements?|manteau|costume/, "r", "L 8 20 92 20 m 4;R 16 20 18 54 t 5;R 41 20 18 62 b 5;R 66 20 18 50 t 5"],
    [/sillons?|traces?\b|empreintes?|ornieres?/, "p", "L 2 34 34 30 p 3;L 34 30 66 38 p 3;L 66 38 98 32 p 3;L 2 66 34 62 p 3;L 34 62 66 70 p 3;L 66 70 98 64 p 3"],
    [/brancard|civiere|lit d'hopital|table d'(operation|examen)|dissection/, "", "R 5 14 90 72 m 5;r 9 21 82 58 w 5;r 13 32 14 36 P 5;L 40 21 40 79 e 4;L 66 21 66 79 e 4"],
    [/scanner|\birm\b|radiograph/, "h", "R 30 3 32 94 P 8;r 38 14 16 72 k 3;R 4 34 92 32 w 6"],
    [/pentacle|pentagramme|cercle (magique|rituel|runique|d'invocation)|\brunes?\b/, "p#d0506a:2.4", "c 50 50 46 r;c 50 50 42 k;L 50 10 74 84 r 3;L 74 84 11 38 r 3;L 11 38 89 38 r 3;L 89 38 26 84 r 3;L 26 84 50 10 r 3"],
    [/squelette|ossement|\bcranes?\b/, "rp", "L 50 38 50 70 P 5;L 34 46 66 46 P 4;L 37 55 63 55 P 4;L 50 70 36 94 P 5;L 50 70 64 94 P 5;L 34 46 24 66 P 4;L 66 46 76 66 P 4;c 50 24 14 P;c 45 24 4 k;c 55 24 4 k"],
    [/cadavre|\bcorps\b|\bmorts?\b|depouille|\bblesses?\b/, "rp", "o 54 56 40 30 r;r 37 66 11 28 k 3;r 52 66 11 28 k 3;r 22 38 12 32 t 4;r 66 34 10 34 t 4;r 34 32 32 38 t 8;c 50 21 11 B"],
    [/cristal|cristaux|gemme|geode/, "rh#8fd0ff:2.4", "P e 50 5 65 40 50 95 35 40;p w 50 5 54 40 50 95 43 40;P e 24 36 35 60 24 92 14 60;P e 76 30 87 56 76 88 65 56"],
    [/ratelier|armurerie|\barmes?\b|panoplie/, "", "R 3 22 94 56 b 3;L 15 28 15 72 m 5;L 30 28 30 72 m 5;L 45 28 45 72 m 5;L 60 28 60 72 m 5;L 75 28 75 72 m 5;L 88 28 88 72 m 5;r 9 54 84 8 B 1"],
    [/chaudron|marmite|alambic/, "r#8fd06a:1.8", "C 50 50 38 k;c 50 50 29 f;c 42 44 6 F;c 58 54 5 F;c 50 62 3 w"],
    [/enclume/, "r", "P p 8 42 30 32 80 32 92 42 92 58 80 68 30 68 8 58;r 34 38 42 24 P 2"],
    [/^tresors?\b|tas de tresor|pieces d'or|\bbutin\b|tas d'or/, "r", "C 40 56 16 y;C 62 50 15 y;C 50 36 13 y;C 32 38 10 y;C 68 70 10 y;C 48 72 11 y;c 50 54 6 r;c 64 36 5 e"],
    [/\bjarres?\b|amphore|\burnes?\b|\bvases?\b|poterie/, "r", "C 50 50 32 B;c 50 50 20 b;c 50 50 13 k"],
    // Mer
    [/\bmats?\b|\bvergues?\b/, "h", "R 2 45 96 10 b 2;C 50 50 24 b;c 50 50 14 B"],
    [/cordage|\bcordes?\b|\bfilets?\b/, "r", "C 50 50 36 B;c 50 50 28 B;c 50 50 20 B;c 50 50 11 b"],
    [/gouvernail|\bbarre a roue/, "r", "L 50 8 50 92 b 5;L 14 29 86 71 b 5;L 14 71 86 29 b 5;C 50 50 28 b;c 50 50 20 B;c 50 50 7 m"],
    [/\bancres?\b/, "r", "L 50 20 50 86 m 7;L 30 32 70 32 m 6;L 20 60 50 86 m 6;L 80 60 50 86 m 6;c 50 13 8 m"],
    // Grotte, mine
    [/stalagmite|stalactite|concretion/, "rh", "O 50 52 32 28 p;o 46 47 21 18 P;c 42 42 8 w;O 79 76 13 11 p;c 77 73 5 P;O 20 24 11 10 p;c 18 22 4 P"],
    [/\btoiles?\b(?! (de tente|cir))|\bcocons?\b/, "rp", "L 50 50 50 4 w 1.5;L 50 50 90 22 w 1.5;L 50 50 94 62 w 1.5;L 50 50 62 95 w 1.5;L 50 50 18 88 w 1.5;L 50 50 6 44 w 1.5;L 50 50 22 12 w 1.5;L 50 20 75 34 w 1;L 75 34 77 56 w 1;L 77 56 57 77 w 1;L 57 77 31 73 w 1;L 31 73 24 47 w 1;L 24 47 33 27 w 1;L 33 27 50 20 w 1;L 50 35 62 42 w 1;L 62 42 63 54 w 1;L 63 54 53 63 w 1;L 53 63 40 61 w 1;L 40 61 37 48 w 1;L 37 48 50 35 w 1"],
    [/pioche|\bpelles?\b|\boutils?\b|marteau|\bhaches?\b/, "rp", "L 24 84 66 26 b 7;P p 46 12 72 20 90 44 84 48 66 32 46 20;L 74 84 40 40 B 5;P m 30 44 46 28 32 18 20 30"],
    [/\bfilons?\b|minerai|gisement|\bveines?\b/, "r", "P p 10 60 18 26 44 10 78 18 92 48 80 84 42 92;P y 28 34 42 28 48 42 36 50;P y 58 52 74 46 78 62 62 70;c 40 72 6 y;c 64 30 5 y"],
    [/\betais?\b|etaiement|\bpoutres?\b|boisage|\bmadriers?\b/, "h", "R 2 38 96 24 b 2;L 8 46 92 46 k 1.2;L 14 54 86 54 k 1.2;R 2 28 10 44 b 1;R 88 28 10 44 b 1"],
    [/wagonnets?|berlines?\b|draisine/, "", "R 10 2 14 12 k 2;R 76 2 14 12 k 2;R 10 86 14 12 k 2;R 76 86 14 12 k 2;R 4 12 92 76 m 5;r 12 22 76 56 k 4;C 34 42 13 p;C 58 56 14 p;C 72 38 10 P;c 48 34 7 y"],
    // Château, donjon
    [/cheminees?\b/, "#ff9a3c:4.5", "R 2 6 96 88 p 3;r 9 12 82 18 P 2;r 18 34 64 54 k 3;r 26 66 48 10 b 3;P o 32 70 40 44 48 60 54 40 64 62 70 70;p y 42 70 48 54 54 58 60 70"],
    [/\bherses?\b/, "h", "R 0 34 100 32 k 2;L 2 44 98 44 m 3;L 2 56 98 56 m 3;c 8 50 5 m;c 22 50 5 m;c 36 50 5 m;c 50 50 5 m;c 64 50 5 m;c 78 50 5 m;c 92 50 5 m"],
    [/barreaux|\bgrilles?\b/, "h", "R 0 42 100 16 k 1;c 6 50 5 m;c 17 50 5 m;c 28 50 5 m;c 39 50 5 m;c 50 50 5 m;c 61 50 5 m;c 72 50 5 m;c 83 50 5 m;c 94 50 5 m"],
    [/\bleviers?\b|manivelle|\bvannes?\b|cabestan/, "r", "R 24 24 52 52 p 5;r 32 32 36 36 P 3;L 50 50 76 18 m 7;c 76 18 8 r;c 50 50 7 k"],
    [/armures?\b|mannequin|scaphandre|combinaison/, "rh", "R 16 38 16 36 m 7;R 68 38 16 36 m 7;R 28 32 44 42 m 9;L 50 36 50 70 k 1.5;C 50 30 16 P;r 41 26 18 6 k 2"],
    [/tapisserie|banniere|etendard|drapeau|oriflamme/, "h", "R 2 30 96 8 b 2;R 6 36 88 32 t 1;r 12 42 76 4 y;r 12 58 76 4 y;P y 50 44 57 52 50 60 43 52"],
    // Ruines, lieux sacrés
    [/\bruines?\b|vestiges?\b|\bpans? ecroules?/, "h", "P p 2 22 40 16 46 34 30 44 34 84 6 90;P P 8 28 34 24 38 32 24 38 27 76 11 82;P p 60 62 92 54 96 86 66 92;C 52 56 8 P;C 72 34 9 p;c 84 24 5 P;c 50 78 5 P"],
    [/\bcroix\b|calvaire|crucifix|stele|pierre tombale/, "rh", "R 24 64 52 24 p 3;R 42 8 16 70 P 2;R 20 24 60 16 P 2"],
    [/mausolee|caveau|chapelle|tombeau/, "h", "R 2 2 96 96 p 2;r 10 10 80 80 P 1;L 10 10 90 90 p 2;L 90 10 10 90 p 2;r 36 36 28 28 p 2;L 50 40 50 60 k 3;L 43 47 57 47 k 3"],
    [/menhir|dolmen|megalithe|pierres? (levee|dressee)|monolithe/, "rh", "P p 22 72 16 40 34 14 62 12 82 36 80 70 58 86;p P 30 62 27 40 40 24 58 22 68 38 62 60;L 40 34 54 42 k 1.5;L 54 42 46 54 k 1.5"],
    [/obelisque|\bfleches?\b de pierre|cadran/, "rh", "R 14 14 72 72 p 2;R 26 26 48 48 P 1;L 26 26 74 74 k 1.5;L 74 26 26 74 k 1.5;c 50 50 7 y"],
    // Village, ferme, atelier
    [/\bfoin\b|\bpaille\b|\bmeules?\b|fourrage/, "r", "O 50 52 42 36 y;L 20 46 40 34 o 2;L 34 62 58 54 o 2;L 50 36 72 44 o 2;L 62 70 80 58 o 2;L 26 70 44 76 o 2;L 46 24 60 30 o 2"],
    [/mangeoire|abreuvoir|\bauges?\b/, "", "R 2 20 96 60 b 3;r 9 32 82 36 k 2;r 11 34 78 32 e 2;L 30 44 46 44 w 2;L 60 56 74 56 w 2"],
    [/\benclos\b|\bcorral\b|poulailler|\bchenil\b/, "", "R 2 2 96 6 b 1;R 2 92 96 6 b 1;R 2 2 6 96 b 1;R 92 2 6 96 b 1;o 34 40 12 8 w;c 47 38 5 k;o 62 66 12 8 w;c 75 64 5 k"],
    [/roulotte|caravane|camping-car|mobil-home/, "h", "R 10 2 16 12 k 3;R 74 2 16 12 k 3;R 10 86 16 12 k 3;R 74 86 16 12 k 3;R 3 10 92 80 t 8;r 9 20 80 60 B 4;L 9 50 89 50 t 3;r 30 30 16 12 e 2;r 60 58 16 12 e 2;L 95 50 100 50 k 4"],
    [/moulins?\b|eolienne/, "h", "C 50 50 26 P;c 50 50 17 p;P w 47 50 42 4 56 4 53 50;P w 50 47 96 42 96 56 50 53;P w 53 50 58 96 44 96 47 50;P w 50 53 4 58 4 44 50 47;c 50 50 6 b"],
    [/\bvignes?\b|treille|verger|champ de|houblon/, "", "L 2 18 98 18 b 2;L 2 50 98 50 b 2;L 2 82 98 82 b 2;o 12 18 9 10 f;o 34 18 9 10 F;o 56 18 9 10 f;o 78 18 9 10 F;o 20 50 9 10 F;o 44 50 9 10 f;o 68 50 9 10 F;o 88 50 9 10 f;o 12 82 9 10 f;o 34 82 9 10 F;o 56 82 9 10 f;o 78 82 9 10 F;c 30 22 3 t;c 62 54 3 t;c 48 86 3 t"],
    [/\bpresses?\b|pressoir|\bbarattes?\b/, "r", "R 8 8 84 84 b 4;C 50 50 34 B;c 50 50 24 b;L 14 50 86 50 m 5;c 50 50 8 m"],
    [/\bruches?\b/, "r", "C 50 50 34 y;c 50 50 25 o;c 50 50 16 y;c 50 50 7 k;c 80 24 3 k;c 18 70 3 k"],
    [/metier a tisser|rouet|machine a coudre/, "", "R 4 8 92 14 b 2;R 4 78 92 14 b 2;r 14 22 72 56 w;L 24 22 24 78 t 2;L 36 22 36 78 t 2;L 48 22 48 78 t 2;L 60 22 60 78 t 2;L 72 22 72 78 t 2;R 8 46 84 8 B 1"],
    // Usine, centrale
    [/\btuyau|canalisation|\bconduits?\b|pipeline|gaine/, "", "R 0 20 100 24 m 4;R 0 56 100 24 p 4;R 18 15 8 34 k 1;R 72 15 8 34 k 1;R 42 51 8 34 k 1;L 2 27 98 27 w 1.5;L 2 63 98 63 w 1.5"],
    [/turbines?\b|ventilat|\bhelices?\b|alternateur|dynamo/, "", "R 4 4 92 92 p 5;C 50 50 42 k;P m 50 50 44 12 62 14;P m 50 50 86 38 84 58;P m 50 50 62 86 42 88;P m 50 50 14 64 14 44;c 50 50 10 y"],
    [/pylone|ligne a haute|\bderrick\b/, "h", "R 6 6 14 14 k 1;R 80 6 14 14 k 1;R 6 80 14 14 k 1;R 80 80 14 14 k 1;L 13 13 87 87 m 4;L 87 13 13 87 m 4;L 13 13 87 13 m 3;L 13 87 87 87 m 3;L 13 13 13 87 m 3;L 87 13 87 87 m 3;c 50 50 8 r"],
    [/echafaud(?!s?$)|coffrage/, "h", "R 2 8 96 84 B 1;L 2 28 98 28 b 1.5;L 2 50 98 50 b 1.5;L 2 72 98 72 b 1.5;L 4 10 96 90 m 2.5;L 96 10 4 90 m 2.5;c 5 10 4 m;c 95 10 4 m;c 5 90 4 m;c 95 90 4 m"],
    [/panneaux? solaires?|photovolta/, "", "R 2 8 96 84 P 2;r 6 13 88 74 e 1;L 28 13 28 87 w 1.5;L 50 13 50 87 w 1.5;L 72 13 72 87 w 1.5;L 6 38 94 38 w 1.5;L 6 62 94 62 w 1.5"],
    // Spectacle, foire, sport, école
    [/gradins?\b|tribunes?\b|\bestrades? de/, "", "R 2 4 96 92 p 1;r 2 4 96 18 P;r 2 27 96 18 P;r 2 50 96 18 P;r 2 73 96 18 P;c 20 14 5 t;c 46 14 5 b;c 74 14 5 f;c 30 37 5 r;c 62 37 5 t;c 16 60 5 f;c 84 60 5 b;c 52 83 5 t"],
    [/chapiteau|\bcirque\b|pavillon|\byourte/, "h", "C 50 50 48 w;P r 50 50 50 2 84 16;P r 50 50 98 50 84 84;P r 50 50 50 98 16 84;P r 50 50 2 50 16 16;c 50 50 7 y"],
    [/manege|carrousel de chevaux|grande roue/, "h#ffd28a:3", "C 50 50 48 t;c 50 50 41 B;c 50 20 7 w;c 76 35 7 y;c 76 65 7 w;c 50 80 7 y;c 24 65 7 w;c 24 35 7 y;C 50 50 15 r;c 50 50 6 y"],
    [/haltere|musculation|punching|\bagres\b/, "", "R 20 30 60 40 k 4;L 4 50 96 50 m 4;R 6 22 8 56 k 2;R 86 22 8 56 k 2;r 30 38 40 24 r 3"],
    [/tableau noir|tableau blanc|\btableaux?\b/, "", "R 2 38 96 24 b 2;r 6 43 88 14 f 1;L 14 50 34 50 w 2;L 42 50 60 50 w 2"],
    [/caddies?\b|chariot de courses/, "r", "R 20 24 60 52 m 4;r 27 31 46 38 p 2;L 27 44 73 44 m 2;L 27 56 73 56 m 2;L 42 31 42 69 m 2;L 58 31 58 69 m 2;L 20 84 80 84 r 5"],
    // Plage, fonds marins
    [/\bepaves?\b|carcasse/, "", "P b 4 50 22 20 56 14 52 32 62 40 50 60 58 84 24 80;p k 14 50 26 30 48 26 44 40 50 50 42 62 46 72 28 70;L 28 30 30 70 B 3;L 40 28 42 70 B 3;P b 70 30 94 44 88 62 72 66 78 50;L 62 78 84 86 B 4"],
    [/corail|coraux|anemone/, "r", "L 50 88 50 30 r 7;L 50 62 24 34 r 6;L 50 54 76 24 o 6;L 36 46 30 18 r 5;L 64 40 84 48 o 5;c 50 28 6 r;c 24 32 5 o;c 77 22 5 r;c 30 17 4 o;c 85 48 4 r"],
    [/coquillage|etoiles? de mer|\bcrabes?\b/, "rp", "P o 50 14 58 40 86 40 64 56 72 84 50 66 28 84 36 56 14 40 42 40;c 50 52 5 y"],
    [/parasol/, "rh", "C 50 50 44 w;P r 50 50 50 6 82 20;P r 50 50 94 50 82 80;P r 50 50 50 94 18 80;P r 50 50 6 50 18 20;c 50 50 4 k"],
    [/transats?\b|chaise longue|serviettes?\b|hamac/, "", "R 4 18 92 64 B 4;r 8 24 84 52 w 2;r 8 24 84 10 r;r 8 46 84 10 r;r 8 66 84 10 r;r 72 24 20 52 P 3"],
    [/igloo/, "h", "C 46 50 44 w;c 46 50 34 P;c 46 50 24 w;c 46 50 12 P;R 78 34 20 32 w 4;r 88 42 10 16 k 1"],
    // Intérieurs de vaisseau et de véhicule
    [/poste de (pilotage|commande|tir|navigation)|cockpit|\bpasserelle de commandement|\btimonerie/, "#6fd0ff:3", "P p 2 20 22 4 78 4 98 20 98 62 80 62 72 34 28 34 20 62 2 62;p e 10 24 26 11 46 11 46 26 26 26 14 40;p e 90 24 74 11 54 11 54 26 74 26 86 40;c 8 50 3 r;c 14 55 3 y;c 92 50 3 F;c 86 55 3 o;R 36 56 28 34 k 8;r 41 60 18 22 t 5"],
    [/\bsieges?\b|strapontin|fauteuil de (pilote|commandement)/, "r", "R 22 14 56 72 p 10;r 29 28 42 50 t 7;r 30 17 40 12 k 5;r 15 36 9 34 k 3;r 76 36 9 34 k 3;L 36 32 50 56 k 2;L 64 32 50 56 k 2"],
    [/hublots?\b|baies? vitrees?|verriere|\bfenetres?\b|vitrail|\bvitres?\b|pare-brise|vitrine/, "#bfe6ff:1.6", "R 2 36 96 28 m 6;r 7 42 86 16 e 4;L 20 55 28 44 w 2;L 27 55 35 44 w 2;L 50 42 50 58 m 2"],
    [/(coeur|noyau) (d|de|du)\b|reacteur a fusion|hyperpropuls|hyperdrive|propulseur|\bwarp\b/, "h#6fe0ff:4.5", "R 4 4 92 92 p 12;C 50 50 40 k;c 50 50 32 e;c 50 50 20 w;L 50 4 50 20 m 6;L 50 80 50 96 m 6;L 4 50 20 50 m 6;L 80 50 96 50 m 6;c 50 50 10 e"],
    [/cuve (medicale|de (soin|clonage|stase))|stase|clonage|\bbacta\b/, "rh#7fe0b0:2.4", "C 50 50 42 m;c 50 50 34 F;o 50 52 11 20 B;c 50 30 8 B;c 32 40 3 w;c 66 62 3 w;c 62 34 2.5 w"],
    [/hydropon|\bserres?\b|potager de bord/, "#d58bff:2.2", "R 2 8 96 84 P 4;r 7 16 86 28 e 2;r 7 56 86 28 e 2;o 18 30 8 9 f;o 36 30 8 9 F;o 54 30 8 9 f;o 72 30 8 9 F;o 18 70 8 9 F;o 36 70 8 9 f;o 54 70 8 9 F;o 72 70 8 9 f;c 86 30 3 r;c 86 70 3 r"],
    [/tableau electrique|disjoncteur|\bfusibles?\b|armoire electrique|panneau de controle|\bcables?\b/, "#ffe07a:1.4", "R 8 20 84 60 p 3;r 14 27 72 46 k 2;c 24 38 4 r;c 36 38 4 F;c 48 38 4 y;L 22 54 40 64 r 3;L 40 64 58 52 y 3;L 58 52 78 62 e 3;r 60 33 20 9 e 1"],
    [/filet a cargaison|arrimage|\bfret\b|cargaison/, "h", "R 6 8 42 40 b 2;R 52 8 42 40 B 2;R 6 52 42 40 m 2;R 52 52 42 40 b 2;L 2 2 98 98 y 2;L 98 2 2 98 y 2;L 50 2 50 98 y 2;L 2 50 98 50 y 2"],
    [/ecoutille|\btrappe de|panneau de soute/, "", "R 6 6 88 88 m 16;c 50 50 34 p;c 50 50 26 m;L 32 50 68 50 k 5;L 50 32 50 68 k 5;c 50 50 7 r"],
    [/extincteur|bonbonne|bouteilles? (de|d')/, "r", "C 50 50 26 r;c 50 50 17 o;c 50 50 7 k;L 50 50 74 30 k 4"],
    [/chasseurs?\b|\bspeeder|aeronef|\bmotojet/, "h#6fd0ff:2", "P P 98 50 60 38 46 38 30 10 16 10 24 38 8 42 8 58 24 62 16 90 30 90 46 62 60 62;o 62 50 13 7 e;r 4 43 8 14 o 2;L 24 50 46 50 k 1.5"]
  ];
  function composer(o, formes) {
    const { S, w, h, R, C, O, T } = o, c = x => S[TEINTES[x]] || TEINTES[x] || S.pierre, m = Math.min(w, h) / 100;
    return formes.split(";").map(f => {
      const [k, ...v] = f.trim().split(" "), fin = k === k.toLowerCase() ? FIN : {}, [a, b, d, e, g, i] = v.map(Number), x = z => z * w / 100, y = z => z * h / 100;
      if (k === "R" || k === "r") return R(x(a), y(b), x(d), y(e), c(v[4]), (i || 0) * m, fin);
      if (k === "C" || k === "c") return C(x(a), y(b), d * m, c(v[3]), fin);
      if (k === "O" || k === "o") return O(x(a), y(b), x(d), y(e), c(v[4]), fin);
      if (k === "L") return T(`M${n(x(a))} ${n(y(b))}L${n(x(d))} ${n(y(e))}`, { stroke: c(v[4]), "stroke-width": i || 2 });
      const points = v.slice(1).map((z, j) => n(j % 2 ? y(z) : x(z)));
      return trace("g", {}, ...[c(v[0]), ...(k === "P" ? [S.volume] : [])].map((fill, j) => trace("polygon", { points: points.join(" "), fill, ...(j ? {} : { stroke: S.encre, "stroke-width": k === "P" ? 2.2 : 1.2, "stroke-linejoin": "round" }) })));
    });
  }
  const DECRITS = FORMES.map(([mots, reglages, formes]) => {
    const [, modes, couleur, rayon] = reglages.match(/^([rhp]*)(?:(#\w+):([\d.]+))?$/);
    const f = o => modes.includes("r") ? repeter({ ...o, unique: true }, (x, y, q) => [trace("g", { transform: `translate(${n(x - q / 2)} ${n(y - q / 2)})` }, ...composer({ ...o, w: q, h: q }, formes))], 6) : composer(o, formes);
    return [mots, Object.assign(f, { haut: modes.includes("h"), plat: modes.includes("p"), lumiere: couleur && [Number(rayon), couleur] })];
  });
  /** Le dessin d'un objet : celui demandé par « comme », sinon celui que dit son nom, au premier mot connu (« Comptoir grillagé » : un comptoir). */
  const reconnaitre = o => { for (const mot of [o.comme, o.texte]) { const nu = sansAccent(mot || ""), [f] = [...DECRITS, ...MEUBLES].map(([mots, f]) => [f, nu.search(mots)]).filter(([, i]) => i >= 0).sort((a, b) => a[1] - b[1]); if (f) return f[0]; } };

  const outils = (S, w, h, r) => {
    const contour = { stroke: S.encre, "stroke-width": 2.2, "stroke-linejoin": "round" };
    // Les grandes formes reçoivent une lumière venue d'en haut à gauche ; les détails (FIN, SANS) restent plats.
    const forme = (balise, a, plus) => a.fill === "none" || "stroke-width" in plus || plus.stroke === "none" ? trace(balise, { ...a, ...contour, ...plus })
      : trace("g", {}, trace(balise, { ...a, ...contour, ...plus }), trace(balise, { ...a, ...plus, fill: S.volume }));
    return { S, w, h, r, m: 6,
      R: (x, y, l, k, fill, rx = 2, a = {}) => forme("rect", { x, y, width: Math.max(0, l), height: Math.max(0, k), rx, fill }, a),
      C: (cx, cy, r, fill, a = {}) => forme("circle", { cx, cy, r, fill }, a),
      O: (cx, cy, rx, ry, fill, a = {}) => forme("ellipse", { cx, cy, rx, ry, fill }, a),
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
  /** « Sapin » : un seul, aussi grand que sa place. « Sapins », ou une place toute en longueur : autant qu'il en tient, jamais bien alignés. */
  const PLURIEL = /^(?!cactus|corps|bras|tas\b|repas|matelas)\S*[sx]\b/;
  function repeter({ w, h, r, texte, unique }, dessiner, tourne = 4) {
    const seul = texte && !PLURIEL.test(sansAccent(texte)) && (unique || Math.max(w, h) < 1.6 * Math.min(w, h));
    const nx = seul ? 1 : Math.max(1, Math.round(w / 64)), ny = seul ? 1 : Math.max(1, Math.round(h / 64)), q = Math.min(w / nx, h / ny);
    return Array.from({ length: nx * ny }, (_, i) => {
      const x = (i % nx + .5) * w / nx, y = (Math.floor(i / nx) + .5) * h / ny;
      return trace("g", { transform: `rotate(${n((r() - .5) * 2 * tourne)} ${n(x)} ${n(y)})` }, ...dessiner(x, y, q));
    });
  }
  /** Ce qui traîne sur un meuble : papiers, assiette, bougie, livre, bouteille, verre, cartes. */
  function objet({ S, r, R, C, T }, x, y, k = 1) {
    const a = n(r() * 360), g = (...e) => trace("g", { transform: `translate(${n(x)} ${n(y)}) rotate(${a}) scale(${k})` }, ...e);
    return [
      () => g(R(-8, -6, 12, 15, S.pierre, 0, FIN), R(-4, -8, 12, 15, S.pierre_claire, 0, FIN), T("M-1-4h6M-1-1h6M-1 2h4", { "stroke-width": .9, opacity: .6 })),
      () => g(C(0, 0, 9, S.pierre_claire, FIN), C(0, 0, 5.5, S.pierre, FIN), T("M12-7V7", { stroke: S.metal, "stroke-width": 2 })),
      () => g(C(0, 0, 7, S.metal, FIN), C(0, 0, 4, S.pierre_claire, FIN), C(0, 0, 1.6, "#f0a63c", SANS)),
      () => g(R(-9, -7, 18, 14, meler(S.tissu, S.encre, r() * .4), 1, FIN), T("M-5-7V7", { stroke: S.metal })),
      () => g(C(0, 0, 5, meler(S.feuille, S.encre, .3), FIN), C(0, 0, 2, S.bois_clair, FIN), C(13, 4, 4, S.pierre_claire, FIN)),
      () => g(C(-4, 2, 4.5, S.pierre_claire, FIN), C(8, -3, 4.5, S.metal, FIN)),
      () => g(...[-22, 0, 22].map(v => R(-4, -11, 8, 12, S.pierre_claire, 1, { ...FIN, transform: `rotate(${v})` })))
    ][Math.floor(r() * 7)]();
  }
  /** Quelques objets semés le long d'un plateau. */
  const garnir = (o, y = o.h / 2, debut = .16, fin = .84) => {
    const nb = Math.max(1, Math.round(o.w * (fin - debut) / 46)), pas = (fin - debut) / nb;
    return Array.from({ length: nb }, (_, i) => o.r() < .78 && objet(o, o.w * (debut + pas * (i + .3 + o.r() * .4)), y + (o.r() - .5) * o.h * .22)).filter(Boolean);
  };
  function tonneau(o) {
    const { S, C, T } = o;
    return repeter(o, (x, y, q) => [C(x, y, q * .38, S.bois), C(x, y, q * .33, "none", { stroke: S.metal, "stroke-width": 2 }), C(x, y, q * .29, meler(S.bois_clair, S.bois, o.r() * .7), FIN),
      T([-.16, -.05, .06, .17].map(k => `M${x + q * k} ${y - q * .23}v${q * .46}`).join(""), { opacity: .5 }), C(x + 4, y + q * .1, 3, S.encre, SANS)], 90);
  }
  function caisse(o) {
    const { S, R, T } = o;
    return repeter(o, (x, y, q) => { const a = q / 2 - 6, b = a - 7;
      const genre = o.r(), teinte = meler(S.bois, S.encre, o.r() * .3), bord = R(x - a, y - a, 2 * a, 2 * a, meler(S.bois_clair, S.bois, o.r() * .5));
      if (genre < .2) return [bord, R(x - b, y - b, 2 * b, 2 * b, meler(S.bois, S.encre, .6), 0, FIN), ...[[-.4, -.35], [.35, -.3], [-.2, .35], [.4, .35]].map(([i, j]) => objet(o, x + i * b, y + j * b, .8))];
      return [bord, R(x - b, y - b, 2 * b, 2 * b, teinte, 0, FIN), genre < .65 ? T(`M${x - b} ${y - b}L${x + b} ${y + b}M${x + b} ${y - b}L${x - b} ${y + b}`, { "stroke-width": 2 })
        : T([-.5, 0, .5].map(v => `M${x + v * b} ${y - b}v${2 * b}`).join(""), { "stroke-width": 1.6 })]; }, 5);
  }
  function comptoir(o) {
    const { S, w, h, m, R, T } = o;
    return [R(m, m, w - 2 * m, h - 2 * m, S.bois, 5), R(m + 7, m + 7, w - 2 * m - 14, h - 2 * m - 14, S.bois_clair, 3, FIN),
      T(`M${m + 16} ${h * .42}H${w * .4}M${w * .52} ${h * .6}H${w - m - 20}`, { opacity: .5 }),
      ...garnir(o, h / 2, .06, .94)];
  }
  function arbre(o) {
    const { S, w, h, T } = o;
    if (w > 1.6 * h) return repeter(o, (x, y, q) => [T(tache(x, y, q * .56, q * .56, o.r), { fill: S.feuille, "stroke-width": 2 }),
      T(tache(x - q * .06, y - q * .08, q * .34, q * .34, o.r), { fill: meler(S.feuille, S.feuille_claire, .5), stroke: "none" }), T(tache(x - q * .1, y - q * .13, q * .17, q * .17, o.r), { fill: S.feuille_claire, stroke: "none" })]);
    // Une couronne de touffes, de plus en plus claires vers la lumière.
    const depart = o.r() * 6.28, touffes = (nb, loin, k, dx, a) => Array.from({ length: nb }, (_, i) => {
      const v = depart + i * 6.283 / nb + o.r() * .3, t = k * (.85 + o.r() * .35);
      return T(tache(w * (.5 - dx + Math.cos(v) * loin), h * (.5 - dx + Math.sin(v) * loin), w * t, h * t, o.r, .22, 8), a);
    });
    return [...touffes(10, .33, .19, 0, { fill: S.feuille, "stroke-width": 2.2 }), T(tache(w / 2, h / 2, w * .37, h * .37, o.r, .15), { fill: S.feuille, stroke: "none" }),
      ...touffes(7, .2, .15, .03, { fill: meler(S.feuille, S.feuille_claire, .4), "stroke-width": 1, "stroke-opacity": .5 }),
      ...touffes(4, .08, .13, .08, { fill: meler(S.feuille, S.feuille_claire, .85), "stroke-width": 1, "stroke-opacity": .4 })];
  }
  function table(o) {
    const { S, w, h, m, r, rond, R, C, O, T } = o, verres = rond ? [objet(o, w / 2 - w * .1, h / 2 + 4), objet(o, w / 2 + w * .13, h / 2 - 7)] : garnir(o);
    if (rond) return [...[0, 1, 2, 3].map(i => C(w / 2 + Math.cos(i * 1.571 + .785) * w * .37, h / 2 + Math.sin(i * 1.571 + .785) * h * .37, Math.min(w, h) * .09, S.bois_clair)),
      O(w / 2, h / 2, w * .31, h * .31, S.bois), O(w / 2, h / 2, w * .31 - 5, h * .31 - 5, S.bois_clair, FIN), ...verres];
    return [R(m, m + 4, w - 2 * m, h - 2 * m - 8, S.bois, 4), R(m + 5, m + 9, w - 2 * m - 10, h - 2 * m - 18, S.bois_clair, 2, FIN),
      T([.3, .5, .7].map(k => `M${m + 8 + r() * 20} ${n(h * k)}H${n(w - m - 8 - r() * 30)}`).join(""), { stroke: S.bois, opacity: .5 }), ...verres];
  }
  function chaise(o) {
    const { S, R } = o;
    return repeter(o, (x, y, q) => [R(x - q * .26, y - q * .2, q * .52, q * .48, S.bois_clair, 5), R(x - q * .3, y - q * .32, q * .6, q * .15, S.bois, 4)], 16);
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
    return repeter(o, (x, y, q) => [[-.14, -.08, .34], [.2, .1, .27], [-.16, .26, .17], [.24, -.24, .12]].flatMap(([dx, dy, k]) => {
      const a = x + dx * q, b = y + dy * q, c = meler(S.pierre, S.encre, o.r() * .3);
      return [T(tache(a, b, k * q * 1.15, k * q, o.r, .3, 7), plein(c)), T(tache(a - k * q * .15, b - k * q * .2, k * q * .7, k * q * .55, o.r, .3, 6), { fill: meler(c, S.pierre_claire, .55), stroke: "none" })]; }), 180);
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
  function sapin(o) {
    return repeter(o, (x, y, q) => [[.5, 0], [.38, .35], [.25, .7], [.12, 1]].map(([k, clair], i) => o.T(Array.from({ length: 18 }, (_, j) => {
      const a = j / 18 * 6.283 + i * .2, d = q * k * (j % 2 ? .72 : 1);
      return `${j ? "L" : "M"}${n(x + Math.cos(a) * d)} ${n(y + Math.sin(a) * d)}`;
    }).join("") + "Z", { fill: meler(meler(o.S.feuille, o.S.encre, .3), o.S.feuille_claire, clair * .7), "stroke-width": i ? 1 : 2.2 })), 20);
  }
  function palmier(o) {
    const { S, C, O } = o;
    return repeter(o, (x, y, q) => [...Array.from({ length: 9 }, (_, i) => O(x, y - q * .26, q * .08, q * .25, i % 2 ? S.feuille : S.feuille_claire, { transform: `rotate(${i * 40} ${n(x)} ${n(y)})`, "stroke-width": 1.6 })),
      C(x, y, q * .07, S.bois), C(x + q * .07, y + q * .05, q * .05, S.bois_clair, FIN)], 20);
  }
  function rails({ S, w, h, R, T }) {
    return [...Array.from({ length: Math.max(3, Math.round(w / 16)) }, (_, i, { length } = { length: Math.max(3, Math.round(w / 16)) }) => R((i + .25) * w / length, h * .12, w / length * .5, h * .76, S.bois, 1, FIN)),
      ...[.28, .72].map(k => T(`M0 ${n(h * k)}H${n(w)}`, { stroke: S.metal, "stroke-width": 5 }))];
  }
  function passerelle({ S, w, h, r, R, T }) {
    const nb = Math.max(3, Math.round(w / 13));
    return [...Array.from({ length: nb }, (_, i) => R(i * w / nb, h * .06, w / nb, h * .88, meler(S.bois_clair, S.bois, r() * .7), 0, FIN)), T(`M0 ${n(h * .1)}H${n(w)}M0 ${n(h * .9)}H${n(w)}`, { stroke: S.bois, "stroke-width": 5 })];
  }
  function maison({ S, w, h, r, R, T }) {
    const pente = meler(S.tissu, S.encre, .25), rangs = Math.max(3, Math.round(h / 22));
    return [R(1, 1, w - 2, h - 2, S.tissu, 1), T(`M1 ${n(h / 2)}H${n(w - 1)}V${n(h - 1)}H1Z`, { fill: pente }), T(Array.from({ length: rangs * 2 }, (_, i) => `M2 ${n((i + .5) * h / rangs / 2)}H${n(w - 2)}`).join(""), { opacity: .35 }),
      T(`M1 ${n(h / 2)}H${n(w - 1)}`, { "stroke-width": 4 }), R(w * (.15 + r() * .5), h * .2, 16, 16, S.pierre), R(w * .3, h * .68, 18, 12, S.eau, 1, FIN)];
  }
  function lampe(o) {
    const { S, C } = o;
    return repeter(o, (x, y, q) => [C(x, y, q * .2, S.metal), C(x, y, q * .13, "#ffd98a", FIN), C(x, y, q * .06, "#fff6dc", SANS)]);
  }
  function carpette({ S, w, h, m, rond, R, O, T }) {
    const f = (k, fill, a = FIN) => rond ? O(w / 2, h / 2, w / 2 - m - k, h / 2 - m - k, fill, a) : R(m + k, m + k, w - 2 * (m + k), h - 2 * (m + k), fill, 1, a);
    return [...(rond ? [] : [T(Array.from({ length: Math.floor((h - 2 * m) / 5) }, (_, i) => `M1 ${m + 3 + i * 5}H${m}M${w - m} ${m + 3 + i * 5}H${w - 1}`).join(""), { stroke: S.pierre_claire })]),
      f(0, S.tissu), f(5, meler(S.tissu, S.metal, .55)), f(8, S.tissu), f(14, meler(S.tissu, S.encre, .3)), T(`M${w / 2} ${h * .32}L${w * .62} ${h / 2}L${w / 2} ${h * .68}L${w * .38} ${h / 2}Z`, { fill: S.metal, opacity: .75 })];
  }
  function baignoire({ S, w, h, m, R, C, T }) {
    return [R(m, m + 4, w - 2 * m, h - 2 * m - 8, S.pierre_claire, h * .3), R(m + 6, m + 10, w - 2 * m - 12, h - 2 * m - 20, S.eau, h * .24, FIN), C(w - m - 11, h / 2, 3.5, S.metal, FIN), T(`M${w * .25} ${h * .45}q8-6 16 0t16 0`, { stroke: S.pierre_claire })];
  }
  function toilettes(o) {
    const { S, R, O } = o;
    return repeter(o, (x, y, q) => [R(x - q * .24, y - q * .38, q * .48, q * .2, S.pierre_claire, 3), O(x, y + q * .08, q * .2, q * .27, S.pierre_claire), O(x, y + q * .09, q * .12, q * .18, S.eau, FIN)], 0);
  }
  function evier({ S, w, h, m, R, C, T }) {
    const nb = Math.max(1, Math.round(w / 70)), l = (w - 2 * m) / nb;
    return [R(m, h * .14, w - 2 * m, h * .72, S.pierre, 3), ...Array.from({ length: nb }, (_, i) => m + i * l).flatMap(x => [R(x + l * .16, h * .32, l * .68, h * .42, S.pierre_claire, 7, FIN), C(x + l / 2, h * .54, 2.6, S.encre, SANS), T(`M${x + l / 2} ${h * .2}V${h * .42}`, { stroke: S.metal, "stroke-width": 4 })])];
  }
  function cuisiniere(o) {
    const { S, R, C } = o;
    return repeter(o, (x, y, q) => [R(x - q * .42, y - q * .4, q * .84, q * .8, S.pierre, 3), ...[[-.2, -.16], [.2, -.16], [-.2, .16], [.2, .16]].flatMap(([a, b], i) => [C(x + a * q, y + b * q, q * .14, S.encre, FIN), C(x + a * q, y + b * q, q * .08, i === 1 ? "#f0832e" : S.metal, FIN)]),
      ...[-.24, -.08, .08, .24].map(a => C(x + a * q, y + q * .345, q * .03, S.pierre_claire, SANS))], 0);
  }
  function tente({ S, w, h, m, R, T }) {
    return [R(m, m, w - 2 * m, h - 2 * m, S.tissu, 2), T(`M${m} ${h / 2}H${w - m}`, { "stroke-width": 3 }), T(`M${m} ${m}L${w * .2} ${h / 2}L${m} ${h - m}Z`, { fill: meler(S.tissu, S.encre, .6) }),
      T([.35, .55, .75].map(k => `M${w * k} ${m + 4}V${h - m - 4}`).join(""), { opacity: .35 }), T(`M${m} ${m}l-5-5M${w - m} ${m}l5-5M${m} ${h - m}l-5 5M${w - m} ${h - m}l5 5`, { stroke: S.bois_clair, "stroke-width": 2 })];
  }
  function barque({ S, w, h, m, R, T }) {
    const coque = k => `M${m + k} ${h * .28 + k * .6}Q${w * .7} ${h * .08 + k} ${w - m - k * 2} ${h / 2}Q${w * .7} ${h * .92 - k} ${m + k} ${h * .72 - k * .6}Z`;
    return [T(coque(0), { fill: S.bois, "stroke-width": 2.2 }), T(coque(6), { fill: S.bois_clair }), ...[.3, .55].map(k => R(w * k, h * .24, 9, h * .52, S.bois, 1, FIN)), T(`M${w * .36} ${h * .1}L${w * .62} ${h * .9}`, { stroke: S.bois, "stroke-width": 4 })];
  }
  function charrette({ S, w, h, m, R, T }) {
    return [...[.08, .8].map(k => R(w * .3, h * k, w * .28, h * .12, S.encre, 4)), T(`M${w * .7} ${h * .34}H${w - m}M${w * .7} ${h * .66}H${w - m}`, { stroke: S.bois, "stroke-width": 5 }),
      R(m, h * .2, w * .68, h * .6, S.bois, 2), ...[0, 1, 2, 3].map(i => R(m + 5, h * (.25 + i * .13), w * .68 - 10, h * .11, S.bois_clair, 1, FIN))];
  }
  function cage({ S, w, h, m, R, T }) {
    const pas = Math.max(4, Math.round(w / 13));
    return [R(m, m, w - 2 * m, h - 2 * m, meler(S.encre, S.pierre, .25), 2), T(Array.from({ length: pas }, (_, i) => `M${n(m + (i + .5) * (w - 2 * m) / pas)} ${m}V${h - m}`).join("") + `M${m} ${h / 2}H${w - m}`, { stroke: S.metal, "stroke-width": 2.6 })];
  }
  function piano({ S, w, h, m, R, T }) {
    const nb = Math.round((w - 2 * m - 12) / 6);
    return [R(m, m, w - 2 * m, h * .56, meler(S.bois, S.encre, .55), 4), R(m + 4, h * .6, w - 2 * m - 8, h * .26, S.pierre_claire, 1, FIN), T(Array.from({ length: nb }, (_, i) => `M${m + 7 + i * 6} ${h * .6}v${i % 7 === 2 || i % 7 === 6 ? h * .26 : h * .15}`).join(""), { "stroke-width": 1.6 })];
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

  const ENRACINES = new Set([arbre, rochers, plante, sapin, palmier, maison, rails, passerelle]);
  function meuble(o, base, X, Y, e, u, etat) {
    const r = graine(o.x, o.y, o.texte), use = etat.has("abandon") || etat.has("brule") ? .3 : 0, S = { ...base };
    for (const c of ["bois", "bois_clair", "tissu", "metal", "pierre", "feuille"]) S[c] = meler(S[c], S.encre, r() * .2 + use * (etat.has("brule") ? 1.5 : .6));
    S.tissu = meler(S.tissu, [S.bois, S.feuille, S.metal, S.eau, S.tissu][Math.floor(r() * 5)], r() * .6);   // tentures, tôles et couvertures varient
    const L = o.l * e, H = o.h * e, debout = H > L * 1.05, long = debout ? H : L, court = debout ? L : H;
    const k = Math.min(court, u * 1.3) / 64, w = long / k, h = court / k, t = outils(S, w, h, r), dessin = reconnaitre(o), rond = Boolean(o.rond);
    const plein = () => rond ? t.O(w / 2, h / 2, w * .4, h * .4, S.pierre) : trace("g", {}, t.R(6, 6, w - 12, h - 12, meler(S.pierre, S.bois, r() * .8), 4), t.R(13, 13, w - 26, h - 26, meler(S.pierre_claire, S.bois_clair, r() * .8), 2, FIN));
    const place = trace("g", { transform: `translate(${n(X(o.x + o.l / 2))} ${n(Y(o.y + o.h / 2))})${debout ? " rotate(90)" : ""} rotate(${n(use && o.l * o.h < 4 && !ENRACINES.has(dessin) ? (r() - .5) * 26 : 0)}) scale(${k.toFixed(3)}) translate(${n(-w / 2)} ${n(-h / 2)})` },
      ...(dessin ? dessin({ ...t, rond, texte: o.texte }) : [plein()]));
    const g = trace("g", {}, trace("g", o.plat ? { "pointer-events": "none" } : { class: "meuble" }, place));
    if (!o.texte) return g;
    g.prepend(trace("title", {}, o.texte));
    // Un objet sans dessin à lui dit son nom, s'il y tient lisiblement ; les autres le disent au survol.
    const corps = Math.min(26, L * .84 / (o.texte.length * .52), H * .55);
    if (!dessin && corps >= 13) g.append(trace("text", { x: X(o.x + o.l / 2), y: Y(o.y + o.h / 2) + corps * .35, "font-size": n(corps), fill: S.texte, class: "legende", stroke: S.cartouche, "stroke-width": 4, "paint-order": "stroke" }, o.texte));
    return g;
  }

  /** Usure, flaques, neige, tapis… d'une pièce : tout est posé à plat sur le sol, sous les meubles. */
  function parure(q, genre, S, X, Y, e, u, etat, entrees, forme) {
    const r = graine(q.id, q.x, q.y, q.l, q.h), x0 = X(q.x), y0 = Y(q.y), l = q.l * e, h = q.h * e, aire = l * h / u / u, c = S.sols[genre], sortie = [];
    const dehors = NATURE.has(genre), nu = ["eau", "glace", "lave", "vide", "abime", "neige"].includes(genre), ici = () => [x0 + r() * l, y0 + r() * h], nb = k => Math.min(60, Math.round(aire * k + r()));
    // Le long d'un mur, là où s'accumulent débris, neige et mousse.
    const bord = () => { const k = r(), d = r() ** 2 * u * .6; return [[x0 + k * l, y0 + d], [x0 + k * l, y0 + h - d], [x0 + d, y0 + k * h], [x0 + l - d, y0 + k * h]][Math.floor(r() * 4)]; };
    const mettre = (d, a) => d && sortie.push(trace("path", { d, ...a })), semer = (combien, ou, f) => Array.from({ length: combien }, () => f(...ou())).join("");
    const fissure = (x, y) => { let a = r() * 6.28, d = `M${n(x)} ${n(y)}`; for (let i = 0; i < 5; i++) { a += (r() - .5) * 1.7; d += `l${n(Math.cos(a) * u * .24)} ${n(Math.sin(a) * u * .24)}`; } return d; };
    const plat = (rx, ry = rx) => (x, y) => { const k = .5 + r(); return tache(x, y, rx * u * k, ry * u * k, r, .5); };
    const trait = { fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" };
    // Là où l'on passe, d'une porte à l'autre : un sentier dehors, un sol usé dedans.
    if (entrees.length && !nu && !["sable", "marais", "moquette", "roche", "route"].includes(genre) && genre !== "tapis" && !etat.has("luxe")) {
      // Une seule entrée dehors : le sentier traverse et se perd en face.
      if (dehors && entrees.length === 1) entrees = [...entrees, [Math.min(x0 + l, Math.max(x0, 2 * x0 + l - entrees[0][0] + (r() - .5) * l * .4)), Math.min(y0 + h, Math.max(y0, 2 * y0 + h - entrees[0][1]))]];
      const cx = x0 + l * (.4 + r() * .2), cy = y0 + h * (.4 + r() * .2), d = entrees.map(([a, b]) => `M${n(a)} ${n(b)}Q${n((a + cx) / 2 + (r() - .5) * u * 2)} ${n((b + cy) / 2 + (r() - .5) * u * 2)} ${n(cx)} ${n(cy)}`).join("");
      for (const [large, opacity] of dehors ? [[1.5, .35], [1.05, .5]] : [[1.5, .05], [1, .07]]) mettre(d, { ...trait, stroke: ["herbe", "foret"].includes(genre) ? S.sols.terre[0] : meler(c[0], "#ffffff", .5), "stroke-width": n(u * large), opacity: genre === "terre" ? opacity * .35 : opacity });
    }
    if (genre === "route" && Math.min(l, h) > 2.5 * u) {   // marquage au sol, dans la longueur
      const d = l > h ? `M${n(x0)} ${n(y0 + h / 2)}H${n(x0 + l)}` : `M${n(x0 + l / 2)} ${n(y0)}V${n(y0 + h)}`;
      mettre(d, { ...trait, "stroke-linecap": "butt", stroke: "#efe9d8", "stroke-width": n(u * .12), "stroke-dasharray": `${n(u)} ${n(u * .8)}`, opacity: .7 });
    }
    if (genre === "marais") mettre(semer(nb(.09), ici, plat(.8, .55)), { fill: S.eau, opacity: .6 });
    if (genre === "foret") for (const fill of [S.feuille, meler(S.feuille, S.encre, .3)]) mettre(semer(nb(.05), ici, plat(.7, .6)), { fill, opacity: .3 });
    if (genre === "herbe" || genre === "foret" || genre === "marais") for (const [teinte, k] of [[meler(S.feuille, S.encre, .25), .55], [S.feuille_claire, .5]])
      mettre(semer(nb(k) * 2, ici, (x, y) => [-.1, -.03, .04, .11].map(v => `M${n(x + v * u)} ${n(y)}q${n(v * u * .3)} ${n(-u * .1)} ${n(v * u)} ${n(-u * (.14 + r() * .1))}`).join("")), { ...trait, stroke: teinte, "stroke-width": n(u * .035), opacity: .75 });
    if (genre === "eau" && (q.bord || "rive") === "rive") for (const [large, opacity] of [[1.6, .1], [.9, .14], [.4, .2]])
      sortie.push(forme(q, { fill: "none", stroke: "#fff", "stroke-width": n(large * u), opacity }));
    if (etat.has("luxe") && !DEHORS.has(genre) && !["moquette", "metal", "grille"].includes(genre) && Math.min(l, h) > (genre === "dalles" ? 6 : 3.4) * u) {
      const m = u * 1.1, d = (k, a) => trace(q.rond ? "ellipse" : "rect", q.rond ? { cx: x0 + l / 2, cy: y0 + h / 2, rx: l / 2 - m - k, ry: h / 2 - m - k, ...a } : { x: x0 + m + k, y: y0 + m + k, width: l - 2 * (m + k), height: h - 2 * (m + k), rx: 3, ...a });
      sortie.push(d(0, { fill: S.tissu, stroke: S.encre, "stroke-width": 2 }), d(u * .12, { fill: "none", stroke: S.metal, "stroke-width": n(u * .05) }), d(u * .3, { fill: meler(S.tissu, S.encre, .25), stroke: S.metal, "stroke-width": n(u * .03), "stroke-dasharray": `${n(u * .1)} ${n(u * .1)}` }));
    }
    if (!etat.has("luxe") && !nu) {
      mettre(semer(nb(.035), ici, plat(.55, .45)), { fill: "#000", opacity: .1 });
      if (!dehors && !["tapis", "moquette", "metal", "grille", "pont"].includes(genre)) mettre(semer(nb(etat.has("abandon") ? .14 : .018), ici, fissure), { ...trait, stroke: S.encre, "stroke-width": n(u * .028), opacity: .55 });
    }
    if (dehors && !nu) {
      mettre(semer(nb(.06), ici, plat(.7, .5)), { fill: genre === "herbe" ? S.feuille : c[3], opacity: .28 });
      mettre(semer(nb(.16), ici, plat(.08)), { fill: S.pierre, stroke: S.encre, "stroke-width": 1, opacity: .8 });
      if (genre === "herbe") mettre(semer(nb(.25), ici, plat(.035)), { fill: r() < .5 ? S.metal : S.pierre_claire, opacity: .9 });
    }
    if (etat.has("abandon")) {
      sortie.push(trace("rect", { x: n(x0), y: n(y0), width: n(l), height: n(h), fill: meler(S.pierre, S.encre, .35), opacity: dehors ? .12 : .3 }));   // poussière
      mettre(semer(nb(.06), ici, plat(.9, .7)), { fill: "#000", opacity: .16 });
      mettre(semer(nb(.12) + 3, bord, plat(.55, .42)), { fill: S.feuille, opacity: .5 });
      mettre(semer(nb(.05) + 2, bord, plat(.3, .24)), { fill: S.feuille_claire, opacity: .45 });
      mettre(semer(nb(.05), ici, (x, y) => Array.from({ length: 6 }, () => tache(x + (r() - .5) * u * .9, y + (r() - .5) * u * .7, u * (.07 + r() * .12), u * (.06 + r() * .1), r, .4, 6)).join("")), { fill: meler(S.pierre, S.encre, .15), stroke: S.encre, "stroke-width": 1.4 });   // gravats
      mettre(semer(nb(.5), bord, plat(.09)), { fill: meler(S.pierre, S.encre, .25), stroke: S.encre, "stroke-width": 1 });
      mettre(semer(nb(.1), ici, (x, y) => { const a = r() * 6.28, k = u * (.12 + r() * .16); return `M${n(x)} ${n(y)}l${n(Math.cos(a) * k)} ${n(Math.sin(a) * k)}`; }), { ...trait, stroke: S.bois, "stroke-width": n(u * .05) });
      if (!q.rond && !dehors) for (const [x, y, sx, sy] of [[x0, y0, 1, 1], [x0 + l, y0, -1, 1], [x0, y0 + h, 1, -1], [x0 + l, y0 + h, -1, -1]]) if (r() < .6) {   // toiles d'araignée
        const k = u * (.6 + r() * .4), rayons = [.05, .5, 1.05, 1.5].map(a => [x + sx * Math.cos(a) * k, y + sy * Math.sin(a) * k]);
        mettre(rayons.map(([a, b]) => `M${n(x)} ${n(y)}L${n(a)} ${n(b)}`).join("") + [.45, .75].map(f => "M" + rayons.map(([a, b]) => `${n(x + (a - x) * f)} ${n(y + (b - y) * f)}`).join("L")).join(""), { ...trait, stroke: "#fff", "stroke-width": 1.2, opacity: .4 });
      }
    }
    if (etat.has("pluie") && (DEHORS.has(genre) && !nu || genre === "beton")) mettre(semer(nb(.06), ici, plat(.6, .42)), { fill: S.eau, stroke: "#fff", "stroke-opacity": .35, "stroke-width": 1.5, opacity: .5 });
    if (etat.has("inonde")) {
      sortie.push(trace("rect", { x: n(x0), y: n(y0), width: n(l), height: n(h), fill: S.eau, opacity: .5 }));
      mettre(semer(nb(.05), ici, plat(.9, .6)), { fill: meler(S.eau, S.encre, .5), opacity: .25 });
      mettre(semer(nb(.3), ici, (x, y) => `M${n(x)} ${n(y)}q${n(u * .12)} ${n(-u * .12)} ${n(u * .24)} 0t${n(u * .24)} 0`), { ...trait, stroke: "#fff", "stroke-width": n(u * .03), opacity: .4 });
    }
    if (etat.has("brule")) {
      mettre(semer(nb(.09), ici, plat(.9, .7)), { fill: "#0a0605", opacity: .38 });
      mettre(semer(nb(.07), ici, plat(.45, .35)), { fill: "#0a0605", opacity: .5 });
      mettre(semer(nb(.5), ici, plat(.035)), { fill: "#f0832e", opacity: .9 });
    }
    if (etat.has("brume")) for (const [k, opacity] of [[1.5, .1], [.9, .12]]) mettre(semer(nb(.08) + 3, ici, plat(k * 1.5, k)), { fill: "#e9edf0", opacity });
    if (etat.has("neige")) {
      sortie.push(trace("rect", { x: n(x0), y: n(y0), width: n(l), height: n(h), fill: "#f3f8fc", opacity: dehors ? .62 : .2 }));
      mettre(semer(nb(.14) + 8, bord, plat(.8, .5)), { fill: "#f7fafd", opacity: .72 });
    }
    if (etat.has("sang")) {
      const rouge = "#6e1210", k = Math.max(1, nb(.02));
      for (let i = 0; i < k; i++) {
        const [x, y] = [x0 + l * (.2 + r() * .6), y0 + h * (.2 + r() * .6)], a = r() * 6.28;
        mettre(tache(x, y, u * .55, u * .4, r, .32, 13), { fill: rouge, opacity: .8 });
        mettre(Array.from({ length: 12 }, (_, j) => tache(x + Math.cos(a + (r() - .5) * .7) * u * (.5 + j * .13), y + Math.sin(a + (r() - .5) * .7) * u * (.5 + j * .13), u * (.02 + r() * .07), u * (.02 + r() * .05), r)).join(""), { fill: rouge, opacity: .8 });
      }
    }
    return sortie;
  }
  /* Ce qui éclaire : [rayon en cases, couleur]. */
  const LUMINEUX = new Map(), LUMIERES = S => new Map([...LUMINEUX, [lampe, [4, "#ffd28a"]], [cuisiniere, [1.8, "#ff9a3c"]], [feu, [4.5, "#ff9a3c"]], [autel, [2.6, "#ffc46b"]], [machine, [3, S.eau]], [console, [2.4, S.eau]], [serveurs, [2.2, S.eau]], [distributeur, [2.6, S.porte]], [comptoir, [2.6, "#ffc98a"]], [guichet, [2.2, "#ffe0b0"]]]);

  for (const [, f] of DECRITS) if (f.lumiere) LUMINEUX.set(f, f.lumiere);
  const HAUTS = new Set([...DECRITS.map(([, f]) => f).filter(f => f.haut), sapin, palmier, maison, etagere, caisse, colonne, statue, conteneur, camion, serveurs, arbre, distributeur, totem, tonneau, machine, tente, voiture]), PLATS = new Set([sang, flaque, ...DECRITS.map(([, f]) => f).filter(f => f.plat), rails, passerelle, carpette, escalier, lampe]);

  /** Décor d'un plan. `occupes` : rectangles [x, y, l, h] à l'écran que les noms évitent. */
  function decor(p, jeu, { X, Y, e, cases, occupes = [] }) {
    const id = `plan${++numero}`, S = { ...style(jeu), volume: `url(#plan${numero}-volume)` }, etat = lireAmbiance(p.ambiance), autour = etat.has("espace") ? "vide" : etat.has("mer") ? "eau" : null, etatDe = q => q.ambiance ? lireAmbiance(q.ambiance) : etat, u = cases ? e : Math.min(90, Math.max(45, e)), r = hasard(), bordure = q => q.bord || BORDS[sol(q)] || (RUE.test(sansAccent(q.nom || "")) ? "ouvert" : "mur"), naturel = q => bordure(q) !== "mur", plein = q => DEHORS.has(sol(q));
    if (autour) S.papier = S.sols[autour][0];   // le vaisseau flotte dans le vide, le navire sur l'eau
    const largeur = Math.max(...p.pieces.map(q => X(q.x + q.l))), hauteur = Math.max(...p.pieces.map(q => Y(q.y + q.h))), marge = Math.max(24, u * (p.pieces.some(q => (q.bord || BORDS[q.sol]) === "arbres") ? 1.4 : .75));
    const sol = q => S.sols[q.sol] ? q.sol : S.sols[S.sol] ? S.sol : "dalles", mur = Math.min(18, Math.max(7, u * .2)), genres = [...new Set([...p.pieces.map(sol), ...(autour ? [autour] : [])])];
    const touche = (d, m) => Math.abs(d.x - Math.max(m.x, Math.min(m.x + m.l, d.x))) + Math.abs(d.y - Math.max(m.y, Math.min(m.y + m.h, d.y))) < .01;
    /* Une pièce qui n'est pas un rectangle (« forme ») : ses sommets à l'écran. */
    const ligneBrisee = (q, lisse) => {
      const x = X(q.x), y = Y(q.y), l = q.l * e, h = q.h * e, coins = [[0, 0], [l, 0], [l, h], [0, h]].map(([a, b]) => [x + a, y + b]), [, sens] = (q.forme || "").split("-");
      if (sens) {   // une proue : la moitié avant se resserre. Même tracé que dedans(), dans plan.py.
        const tourne = { est: (a, b) => [a, b], ouest: (a, b) => [1 - a, 1 - b], sud: (a, b) => [1 - b, a], nord: (a, b) => [b, 1 - a] }[sens];
        return [[0, 0], [.5, 0], [1, .3], [1, .7], [.5, 1], [0, 1]].map(([a, b]) => { const [c, d] = tourne(a, b); return [x + c * l, y + d * h]; });
      }
      const libre = (a, b, k) => !p.portes.some(d => d.ouvert ? (d.sens === "v" ? Math.abs(a - X(d.x)) : Math.abs(b - Y(d.y))) < 2 && (d.sens === "v" ? Math.abs(b - Y(d.y)) : Math.abs(a - X(d.x))) < d.long * e / 2 + 2 : Math.hypot(X(d.x) - a, Y(d.y) - b) < k * u);
      const voisins = (a, b) => p.pieces.filter(m => m !== q && a > X(m.x) - 2 && a < X(m.x + m.l) + 2 && b > Y(m.y) - 2 && b < Y(m.y + m.h) + 2);
      if (q.forme === "pans") return coins.flatMap(([a, b], i) => {
        const k = Math.min(u, l / 3, h / 3), [sx, sy] = [[1, 1], [-1, 1], [-1, -1], [1, -1]][i], bouts = [[a, b + sy * k], [a + sx * k, b]];
        return libre(a, b, 1.7) && !ouvertes.some(d => touche(d, q)) ? i % 2 ? bouts.reverse() : bouts : [[a, b]];
      });
      const pts = [];   // roche, rivage : chaque point du bord s'écarte un peu, pareil des deux côtés d'une paroi commune
      coins.forEach(([a, b], i) => {
        const [c, d] = coins[(i + 1) % 4], vertical = a === c, debut = vertical ? b : a, fin = vertical ? d : c, signe = Math.sign(fin - debut), dehors = [[0, -1], [1, 0], [0, 1], [-1, 0]][i];
        const rentre = libre(a, b, 1.3) && !voisins(a, b).length ? u * .42 : 0;
        pts.push([a + (i === 0 || i === 3 ? 1 : -1) * rentre, b + (i < 2 ? 1 : -1) * rentre]);
        const pas = u * .8, rangs = [];
        for (let k = Math.ceil(Math.min(debut, fin) / pas); k * pas < Math.max(debut, fin); k++) if (Math.abs(k * pas - debut) > u * .6 && Math.abs(k * pas - fin) > u * .6) rangs.push(k);
        for (const k of signe > 0 ? rangs : rangs.reverse()) {
          const [mx, my] = vertical ? [a, k * pas] : [k * pas, b], fixe = !libre(mx, my, 1.1) || voisins(mx, my).some(m => m.forme !== "irreguliere");
          const ecart = fixe ? 0 : (graine("paroi", vertical, Math.round(vertical ? a : b), k)() - .5) * u * (voisins(mx, my).length ? .5 : .85);
          pts.push([mx + (vertical ? ecart : 0), my + (vertical ? 0 : ecart)]);
        }
      });
      return pts;
    };
    const ouvertes = p.portes.filter(d => d.ouvert), sommets = new Map(p.pieces.filter(q => q.forme && !q.rond).map(q => [q.id, ligneBrisee(q)]));
    const traceDe = q => {
      const s = sommets.get(q.id);
      if (q.forme !== "irreguliere") return `M${s.map(c => c.map(n).join(" ")).join("L")}Z`;
      const m = i => { const a = s[i % s.length], b = s[(i + 1) % s.length]; return `${n((a[0] + b[0]) / 2)} ${n((a[1] + b[1]) / 2)}`; };
      return `M${m(0)}${s.map((_, i) => `Q${s[(i + 1) % s.length].map(n).join(" ")} ${m(i + 1)}`).join("")}Z`;
    };
    /** Points régulièrement espacés sur le bord d'une telle pièce, avec la direction de l'extérieur. */
    const tour = (q, pas) => sommets.get(q.id).flatMap(([a, b], i, s) => {
      const [c, d] = s[(i + 1) % s.length], L = Math.hypot(c - a, d - b) || 1, nb = Math.max(1, Math.round(L / pas));
      return Array.from({ length: nb }, (_, k) => [a + (c - a) * k / nb, b + (d - b) * k / nb, (d - b) / L, -(c - a) / L]);
    });
    const forme = (q, a) => sommets.has(q.id) ? trace("path", { d: traceDe(q), ...a }) : q.rond
      ? trace("ellipse", { cx: X(q.x + q.l / 2), cy: Y(q.y + q.h / 2), rx: q.l * e / 2, ry: q.h * e / 2, ...a })
      : trace("rect", { x: X(q.x), y: Y(q.y), width: q.l * e, height: q.h * e, ...a });

    // Traits d'encre autour du bâtiment, comme sur une carte dessinée à la main.
    const dans = (o, q) => o.x >= q.x && o.y >= q.y && o.x + (o.l || 1) <= q.x + q.l && o.y + (o.h || 1) <= q.y + q.h;
    const traits = [], touffe = (x, y) => {
      const a = r() * Math.PI, l = u * (.12 + r() * .06), c = Math.cos(a), s = Math.sin(a);
      for (const o of [-u * .09, 0, u * .09]) traits.push(`M${n(x - s * o - c * l)} ${n(y + c * o - s * l)}L${n(x - s * o + c * l)} ${n(y + c * o + s * l)}`);
    };
    const ouverts = p.portes.filter(d => d.ouvert).map(d => ({ d, x: X(d.x), y: Y(d.y), k: d.long * e / 2, v: d.sens === "v" }));
    const pres = (a, b, marge = 0) => ouverts.some(o => Math.abs(o.v ? a - o.x : b - o.y) < u * .3 && Math.abs(o.v ? b - o.y : a - o.x) < o.k + marge);
    for (const q of p.pieces.filter(q => ["mur", "rochers"].includes(bordure(q)))) {
      const x = X(q.x), y = Y(q.y), l = q.l * e, h = q.h * e, pas = u * .25;
      const bord = (a, b, nx, ny) => { for (const d of [.16, .4]) if (d < .2 || r() > .35) touffe(a + (nx * d + (r() - .5) * .12) * u, b + (ny * d + (r() - .5) * .12) * u); };
      if (autour) continue;
      if (sommets.has(q.id)) for (const c of tour(q, pas)) bord(...c);
      else if (q.rond) {
        const tour = Math.ceil(Math.PI * (l + h) / 2 / pas);
        for (let i = 0; i < tour; i++) { const a = i / tour * 2 * Math.PI, c = Math.cos(a), s = Math.sin(a); bord(x + l / 2 * (1 + c), y + h / 2 * (1 + s), c, s); }
      } else {
        for (let i = -.8; i * pas < l + .8 * pas; i++) { bord(x + i * pas, y, 0, -1); bord(x + i * pas, y + h, 0, 1); }
        for (let i = -.8; i * pas < h + .8 * pas; i++) { bord(x, y + i * pas, -1, 0); bord(x + l, y + i * pas, 1, 0); }
      }
    }
    const defs = trace("defs", {}, ...genres.map(g => motif(`${id}-${g}`, g, S, u)), ...p.pieces.map((q, i) => trace("clipPath", { id: `${id}-p${i}` }, forme(q, {}))),
      ...p.pieces.flatMap((q, i) => {   // le même sol, décalé d'un nombre entier de cases : deux salles ne se ressemblent plus
        const g = graine(q.id, q.x, q.y), pas = () => 2 * u * Math.floor(g() * 3), x = X(q.x) + pas(), y = Y(q.y) + pas();
        return [trace("pattern", { id: `${id}-s${i}`, href: `#${id}-${sol(q)}`, patternTransform: `translate(${n(x)} ${n(y)})` }),
          trace("pattern", { id: `${id}-g${i}`, href: `#${id}-grain`, patternTransform: `translate(${n(g() * 700)} ${n(g() * 700)}) rotate(${Math.floor(g() * 4) * 90})` })];
      }),
      trace("pattern", { id: `${id}-grain`, width: n(9 * u), height: n(9 * u), patternUnits: "userSpaceOnUse" }, trace("image", { href: grain(), width: n(9 * u), height: n(9 * u), preserveAspectRatio: "none" })),
      trace("linearGradient", { id: `${id}-volume`, x1: 0, y1: 0, x2: 1, y2: 1 }, trace("stop", { offset: 0, "stop-color": "#fff", "stop-opacity": .22 }), trace("stop", { offset: .45, "stop-color": "#fff", "stop-opacity": 0 }), trace("stop", { offset: 1, "stop-color": "#000", "stop-opacity": .38 })));
    const loin = 30 * u, fond = [defs, ...(autour ? [trace("rect", { x: n(-loin), y: n(-loin), width: n(largeur + 2 * loin), height: n(hauteur + 2 * loin), fill: `url(#${id}-${autour})` })] : []), trace("path", { d: traits.join(""), stroke: S.hachure, "stroke-width": n(Math.max(1, u * .026)), "stroke-linecap": "round", fill: "none" }),
      // Un sol sans mur s'effiloche au bord.
      ...p.pieces.map((q, i) => {
        if (!["ouvert", "rive"].includes(bordure(q)) || q.rond || autour && sommets.has(q.id)) return null;
        const g = graine("frange", q.id), x = X(q.x), y = Y(q.y), l = q.l * e, h = q.h * e, d = [];
        const pose = (a, b) => d.push(tache(a, b, u * (.35 + g() * .3), u * (.35 + g() * .3), g, .35));
        if (sommets.has(q.id)) for (const [a, b] of tour(q, u * .6)) pose(a, b);
        else for (let k = 0; k <= l; k += u * .6) { pose(x + k, y); pose(x + k, y + h); }
        if (!sommets.has(q.id)) for (let k = 0; k <= h; k += u * .6) { pose(x, y + k); pose(x + l, y + k); }
        return trace("path", { d: d.join(""), fill: bordure(q) === "rive" ? S.sols.terre[0] : `url(#${id}-s${i})`, opacity: .9 });
      }).filter(Boolean),
      // Le sol passe sous la jonction de deux zones : pas de fil clair entre elles.
      ...ouverts.map(o => { const k = p.pieces.findIndex(q => touche(o.d, q)); return trace("rect", { x: n(o.x - (o.v ? 2 : o.k)), y: n(o.y - (o.v ? o.k : 2)), width: n(o.v ? 4 : 2 * o.k), height: n(o.v ? 2 * o.k : 4), fill: `url(#${id}-s${k})` }); }),
      // Sol, assombri au pied des murs.
      ...p.pieces.map((q, i) => trace("g", { "clip-path": `url(#${id}-p${i})` }, forme(q, { fill: `url(#${id}-s${i})` }), forme(q, { fill: `url(#${id}-g${i})` }),
        ...parure(q, sol(q), S, X, Y, e, u, etatDe(q), p.portes.filter(d => !d.ouvert && touche(d, q)).map(d => [X(d.x), Y(d.y)]), forme),
        // L'ombre portée des murs, sous la lumière d'en haut à gauche. Pas devant un côté ouvert.
        trace("g", ouverts.some(o => touche(o.d, q)) ? { mask: `url(#${id}-clair)` } : {}, ...(naturel(q) ? [] : [forme(q, { fill: "none", stroke: "#000", "stroke-width": n(u * .62), opacity: .26, transform: `translate(${n(u * .13)} ${n(u * .2)})` })]),
        ...(["ouvert", "trottoir", "barriere"].includes(bordure(q)) ? [] : naturel(q) ? (ouverts.some(o => touche(o.d, q)) ? [] : [.88, .5]) : [.88, .75, .64, .53, .44, .34]).map(v => forme(q, { fill: "none", stroke: "#000", "stroke-width": n(v * u), opacity: .055 }))))),
      // Entre deux sols naturels, l'un déborde sur l'autre.
      ...ouverts.flatMap(o => {
        const i = p.pieces.findIndex(q => touche(o.d, q) && (o.v ? Math.abs(q.x + q.l - o.d.x) : Math.abs(q.y + q.h - o.d.y)) < .01), j = p.pieces.findIndex((q, k) => k !== i && touche(o.d, q));
        if (i < 0 || j < 0) return [];
        if (["neige", "inonde"].some(a => etatDe(p.pieces[i]).has(a) && etatDe(p.pieces[j]).has(a))) return [];   // la neige ou l'eau couvre tout
        const sortie = [], k = [i, j].find(k => NATURE.has(sol(p.pieces[k])));
        if (k !== undefined && sol(p.pieces[i]) !== sol(p.pieces[j])) {
          const g = graine("couture", o.d.x, o.d.y), d = [];
          for (let z = -o.k + u * .3; z < o.k - u * .2; z += u * .45) { const dec = (g() - .5) * u * .3; d.push(tache(o.x + (o.v ? dec : z), o.y + (o.v ? z : dec), u * (.25 + g() * .2), u * (.25 + g() * .2), g, .35)); }
          sortie.push(trace("path", { d: d.join(""), fill: `url(#${id}-s${k})` }));
        }
        return sortie;
      })];
    const troues = (nom, epais) => trace("mask", { id: `${id}-${nom}`, maskUnits: "userSpaceOnUse", x: -2 * u, y: -2 * u, width: n(largeur + 4 * u), height: n(hauteur + 4 * u) }, trace("rect", { x: -2 * u, y: -2 * u, width: n(largeur + 4 * u), height: n(hauteur + 4 * u), fill: "#fff" }),
      ...ouverts.map(o => { const l = 2 * o.k - mur; return trace("rect", { x: n(o.x - (o.v ? epais : l) / 2), y: n(o.y - (o.v ? l : epais) / 2), width: n(o.v ? epais : l), height: n(o.v ? l : epais), fill: "#000" }); }));
    if (ouverts.length) defs.append(troues("perce", mur + 7), troues("clair", u * 1.7));
    const batis = p.pieces.filter(q => !naturel(q)), trait = (couleur, l, a = {}) => batis.map(q => forme(q, { fill: "none", stroke: couleur, "stroke-width": n(l), ...a }));
    // Trottoirs et barrières suivent les côtés, sauf là où c'est ouvert.
    const cotes = q => {
      if (sommets.has(q.id)) return tour(q, u / 2).map(([a, b], i, s) => { const [c, d] = s[(i + 1) % s.length]; return pres(a, b) || pres(c, d) || p.portes.some(d => !d.ouvert && Math.hypot(X(d.x) - a, Y(d.y) - b) < u * .6) ? "" : `M${n(a)} ${n(b)}L${n(c)} ${n(d)}`; }).join("");
      const x = X(q.x), y = Y(q.y), l = q.l * e, h = q.h * e;
      return [[0, 0, l, 0], [l, 0, l, h], [0, h, l, h], [0, 0, 0, h]].filter((_, i) => sol(q) !== "route" || (i % 2 ? h > l : l > h)).flatMap(([a, b, c, d]) => {
        const nb = Math.max(1, Math.round(Math.hypot(c - a, d - b) / u * 2)), libres = [];
        for (let i = 0; i < nb; i++) {
          const m = k => [x + a + (c - a) * k / nb, y + b + (d - b) * k / nb], [mx, my] = m(i + .5);
          if (pres(mx, my) || p.portes.some(d => !d.ouvert && Math.hypot(X(d.x) - mx, Y(d.y) - my) < u * .6) || batis.some(z => mx > X(z.x) - 2 && mx < X(z.x + z.l) + 2 && my > Y(z.y) - 2 && my < Y(z.y + z.h) + 2)) continue;
          libres.push(`M${m(i).map(n).join(" ")}L${m(i + 1).map(n).join(" ")}`);
        }
        return libres;
      }).join("");
    };
    const suivis = p.pieces.filter(q => ["trottoir", "barriere"].includes(bordure(q)) && !q.rond).map(q => {
      const d = cotes(q), ligne = (stroke, l, a = {}) => trace("path", { d, fill: "none", stroke, "stroke-width": n(l), ...a });
      return trace("g", { "pointer-events": "none" }, ...(bordure(q) === "trottoir" ? [ligne(S.encre, u * .5, { "stroke-linecap": "square" }), ligne(S.pierre, u * .42, { "stroke-linecap": "square" }), ligne(S.pierre_claire, u * .42, { "stroke-dasharray": `${n(u * .46)} ${n(u * .04)}` })]
        : [ligne(S.encre, u * .17, { "stroke-linecap": "round" }), ligne(S.bois_clair, u * .1, { "stroke-linecap": "round" }), ligne(S.encre, u * .34, { "stroke-dasharray": `${n(u * .2)} ${n(u * 1.3)}` }), ligne(S.bois, u * .24, { "stroke-dasharray": `${n(u * .16)} ${n(u * 1.34)}`, "stroke-dashoffset": n(-u * .02) })]));
    });
    // Dehors ou sous terre : une lisière de feuillage ou de roche au lieu d'un mur.
    const poses = new Set(), lisieres = p.pieces.filter(q => ["haie", "arbres", "rochers", "rive"].includes(bordure(q))).map(q => {
      const genre = bordure(q), arbres = genre === "arbres", rive = genre === "rive", g = graine("bord", q.id, q.x, q.y), x = X(q.x), y = Y(q.y), l = q.l * e, h = q.h * e, pas = u * (arbres ? .8 : .42), points = [], vert = genre === "haie" || arbres, neige = etatDe(q).has("neige");
      if (sommets.has(q.id)) points.push(...tour(q, pas));
      else if (q.rond) for (let i = 0, k = Math.ceil(Math.PI * (l + h) / 2 / pas); i < k; i++) { const a = i / k * 6.283; points.push([x + l / 2 * (1 + Math.cos(a)), y + h / 2 * (1 + Math.sin(a))]); }
      else { for (let d = 0; d <= l; d += pas) points.push([x + d, y], [x + d, y + h]); for (let d = pas; d < h; d += pas) points.push([x, y + d], [x + l, y + d]); }
      const fonds = [[], [], []], fond = [];
      for (const [a, b] of points) {
        const cle = `${Math.round(a / pas * 1.2)},${Math.round(b / pas * 1.2)}`;
        if (rive && g() < .55) continue;   // une berge n'a que quelques pierres
        if (poses.has(cle) || pres(a, b, u * .1) || p.portes.some(d => !d.ouvert && Math.hypot(X(d.x) - a, Y(d.y) - b) < u * .75)) continue;
        // Contre un bâtiment, c'est son mur que l'on voit.
        if (batis.some(m => a > X(m.x) - 2 && a < X(m.x + m.l) + 2 && b > Y(m.y) - 2 && b < Y(m.y + m.h) + 2)) continue;
        poses.add(cle);
        const k = u * (arbres ? .62 + g() * .3 : rive ? .12 + g() * .14 : .3 + g() * .16), cx = a + (g() - .5) * u * .16, cy = b + (g() - .5) * u * .16;
        const vx = a - x - l / 2, vy = b - y - h / 2, coin = Math.abs(vx) / l > Math.abs(vy) / h;   // vers l'extérieur
        if (!rive && g() < .6) fond.push(tache(cx + (coin ? Math.sign(vx) * u * .34 : 0), cy + (coin ? 0 : Math.sign(vy) * u * .34), k * 1.25, k * 1.2, g, .3, vert ? 10 : 6));
        fonds[Math.floor(g() * 3)].push(tache(cx, cy, k, k, g, .3, vert ? 9 : 6), tache(cx - k * .2, cy - k * .25, k * .5, k * .42, g, .3, vert ? 8 : 5));
      }
      const c = vert ? [S.feuille, S.feuille_claire] : [meler(S.pierre, S.encre, .25), S.pierre_claire];
      return trace("g", { "pointer-events": "none" }, trace("path", { d: fond.join(""), fill: meler(c[0], S.encre, .5), stroke: S.encre, "stroke-width": 2, "stroke-linejoin": "round" }), ...fonds.flatMap((d, i) => [
        trace("path", { d: d.filter((_, j) => j % 2 === 0).join(""), fill: meler(c[0], S.encre, i * .14), stroke: S.encre, "stroke-width": 2, "stroke-linejoin": "round" }),
        trace("path", { d: d.filter((_, j) => j % 2).join(""), fill: neige ? "#f7fafd" : meler(c[0], c[1], .55), opacity: neige ? .9 : .7 })]));
    });
    const portes = p.portes.filter(d => !d.ouvert && (batis.some(m => touche(d, m)) || d.seuil && p.pieces.some(m => !NATURE.has(sol(m)) && !["eau", "glace", "lave", "vide", "abime"].includes(sol(m)) && touche(d, m)))).map(d => {
      const demi = cases ? e * .42 : Math.min(30, u * .42), l = Math.max(5, mur * .45);
      return trace("g", { transform: `translate(${n(X(d.x))} ${n(Y(d.y))})${d.sens === "v" ? " rotate(90)" : ""}` },
        trace("rect", { x: -demi, y: -mur * .75, width: 2 * demi, height: mur * 1.5, fill: S.sols[genres[0]][0] }),
        trace("rect", { x: -demi, y: -l / 2, width: 2 * demi, height: l, rx: 2, fill: S.porte, stroke: S.encre, "stroke-width": 2 }), trace("circle", { cx: n(demi * .62), cy: 0, r: n(l * .28), fill: S.metal, stroke: S.encre, "stroke-width": 1 }),
        ...[-demi, demi].map(x => trace("rect", { x: x - mur * .38, y: -mur * .88, width: mur * .76, height: mur * 1.76, rx: 1.5, fill: S.montant, stroke: S.encre, "stroke-width": 2 })));
    });
    const murs = [trace("g", { "pointer-events": "none", ...(ouverts.length ? { mask: `url(#${id}-perce)` } : {}) }, ...trait(S.lisere || S.encre, mur + 5), ...trait(S.mur, mur),
      ...(S.joint === S.mur ? [] : [...trait(S.joint, mur, { "stroke-dasharray": Array.from({ length: 11 }, () => `2 ${n(u * (.26 + r() * .36))}`).join(" ") }),
        ...trait("#fff", mur * .3, { opacity: .2, transform: `translate(${n(-mur * .24)} ${n(-mur * .24)})` }), ...trait("#000", mur * .3, { opacity: .28, transform: `translate(${n(mur * .28)} ${n(mur * .28)})` })]))];
    const aPlat = [p.decors || []].flat().map(o => meuble({ ...o, plat: true }, S, X, Y, e, u, etatDe(p.pieces.find(q => dans(o, q)) || {})));
    const mobilier = (p.obstacles || []).map(o => meuble(o, S, X, Y, e, u, etatDe(p.pieces.find(q => dans(o, q)) || {})));

    // Lumières : un halo autour de ce qui brille, arrêté par les murs. La nuit, le reste s'assombrit.
    const eclats = LUMIERES(S), lampes = [...(p.obstacles || []), ...[p.decors || []].flat()].flatMap(o => {
      const i = p.pieces.findIndex(q => dans(o, q)), l = eclats.get(reconnaitre(o));
      return l && i >= 0 ? [{ i, x: X(o.x + o.l / 2), y: Y(o.y + o.h / 2), r: l[0] * u, c: l[1] }] : [];
    });
    // La nuit, une salle sans rien qui brille garde une lampe : on doit pouvoir y jouer.
    p.pieces.forEach((q, i) => { if (etatDe(q).has("nuit") && !naturel(q) && !plein(q) && !lampes.some(l => l.i === i)) {
      const nx = Math.max(1, Math.round(q.l * e / u / 7)), ny = Math.max(1, Math.round(q.h * e / u / 7));
      for (let k = 0; k < nx * ny; k++) lampes.push({ i, x: X(q.x + q.l * (k % nx + .5) / nx), y: Y(q.y + q.h * (Math.floor(k / nx) + .5) / ny), r: 4 * u, c: "#ffdca0", plafond: true });
    } });
    // Par une porte, la lumière déborde dans la pièce d'à côté.
    for (const d of p.portes) for (const l of lampes.filter(l => !l.seuil && touche(d, p.pieces[l.i]) && Math.hypot(X(d.x) - l.x, Y(d.y) - l.y) < l.r))
      p.pieces.forEach((q, i) => { if (i !== l.i && touche(d, q)) lampes.push({ i, x: X(d.x), y: Y(d.y), r: 1.9 * u, c: l.c, seuil: true }); });
    // Ombres projetées : chaque meuble cache la lumière derrière lui, loin s'il est haut, à peine s'il est bas.
    const ombres = lampes.filter(l => !l.seuil).map((l, k) => {
      const d = (p.obstacles || []).filter(o => dans(o, p.pieces[l.i]) && !PLATS.has(reconnaitre(o))).map(o => {
        const x = X(o.x) + u * .12, y = Y(o.y) + u * .12, L = o.l * e - u * .24, H = o.h * e - u * .24, mx = x + L / 2 - l.x, my = y + H / 2 - l.y;
        if (l.x > x - 2 && l.x < x + L + 2 && l.y > y - 2 && l.y < y + H + 2 || Math.hypot(mx, my) - Math.hypot(L, H) / 2 > l.r) return "";
        const axe = Math.atan2(my, mx), coins = [[x, y], [x + L, y], [x, y + H], [x + L, y + H]].map(([a, b]) => { const v = Math.atan2(b - l.y, a - l.x) - axe; return { a, b, v: Math.atan2(Math.sin(v), Math.cos(v)) }; }).sort((a, b) => a.v - b.v);
        const portee = l.plafond ? .5 * u : HAUTS.has(reconnaitre(o)) ? l.r : 1.1 * u, loin = ({ a, b }) => { const s = Math.hypot(a - l.x, b - l.y) || 1; return `${n(a + (a - l.x) / s * portee)} ${n(b + (b - l.y) / s * portee)}`; };
        const [g, h] = [coins[0], coins[3]];
        return `M${n(g.a)} ${n(g.b)}L${loin(g)}L${loin(h)}L${n(h.a)} ${n(h.b)}Z`;
      }).join("");
      if (!d) return null;
      defs.append(trace("radialGradient", { id: `${id}-o${k}`, gradientUnits: "userSpaceOnUse", cx: n(l.x), cy: n(l.y), r: n(l.r * 1.1) }, ...[[0, etatDe(p.pieces[l.i]).has("nuit") ? .62 : .4], [.6, .24], [1, 0]].map(([o, v]) => trace("stop", { offset: o, "stop-color": "#000", "stop-opacity": v }))));
      return trace("g", { "clip-path": `url(#${id}-p${l.i})`, "pointer-events": "none" }, trace("path", { d, fill: `url(#${id}-o${k})` }));
    }).filter(Boolean);
    const teintes = [...new Set(lampes.map(l => l.c))], degrade = (nom, c, a) => trace("radialGradient", { id: `${id}-${nom}` }, ...a.map(([o, v]) => trace("stop", { offset: o, "stop-color": c, "stop-opacity": v })));
    defs.append(...teintes.map((c, i) => degrade(`l${i}`, c, [[0, .5], [.35, .22], [1, 0]])), degrade("trou", "#000", [[0, 1], [.5, .75], [1, 0]]));
    const lumieres = p.pieces.map((q, i) => {
      const ici = lampes.filter(l => l.i === i), nuit = etatDe(q).has("nuit"), rond = (l, fill, k = 1) => trace("circle", { cx: n(l.x), cy: n(l.y), r: n(l.r * k), fill });
      if (!ici.length && !nuit) return null;
      const cadre = { x: n(X(q.x) - u), y: n(Y(q.y) - u), width: n(q.l * e + 2 * u), height: n(q.h * e + 2 * u) };   // un bord irrégulier dépasse un peu
      if (nuit) defs.append(trace("mask", { id: `${id}-m${i}`, maskUnits: "userSpaceOnUse", ...cadre }, forme(q, { fill: "#fff", stroke: "#fff", "stroke-width": .8 }), ...ici.map(l => rond(l, `url(#${id}-trou)`, 1.15))));
      return trace("g", { "pointer-events": "none" }, ...(nuit ? [trace("rect", { ...cadre, fill: "#050914", opacity: plein(q) ? .42 : .5, mask: `url(#${id}-m${i})` })] : []),
        trace("g", { "clip-path": `url(#${id}-p${i})` }, ...ici.map(l => rond(l, `url(#${id}-l${teintes.indexOf(l.c)})`))));
    }).filter(Boolean);

    // Un nom se pose en haut de sa pièce, sinon là où il ne couvre rien.
    const pris = [...occupes, ...(p.obstacles || []).map(o => [X(o.x), Y(o.y), o.l * e, o.h * e]), ...p.reperes.map(q => [X(q.x) - 30, Y(q.y) - 8, 60, 42])];
    const noms = p.pieces.filter(q => q.nom).map(q => {
      const corps = Math.min(26, (q.l * e - 2 * mur) * .84 / (q.nom.length * .52)), l = q.nom.length * corps * .52 + corps, h = corps * 1.35, cx = X(q.x + q.l * ({ "proue-est": .42, "proue-ouest": .58 }[q.forme] || .5));
      const haut = Y(q.y) + mur / 2 + 4 + h / 2 + (q.rond ? q.h * e * .1 : q.forme === "proue-nord" ? q.h * e * .2 : q.forme === "irreguliere" ? u * .2 : 0), bas = Y(q.y + q.h) - mur / 2 - 4 - h / 2 - (q.rond ? q.h * e * .1 : 0);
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
    // Jeu dessiné en noir et blanc : ni flammes, ni sang, ni lumières en couleur.
    if (jeu?.theme?.noir_et_blanc) for (const g of [...fond, ...aPlat, ...ombres, ...suivis, ...lisieres, ...murs, ...portes, ...mobilier, ...lumieres]) for (const x of [g, ...g.querySelectorAll("*")]) for (const a of ["fill", "stroke", "stop-color"]) {
      const v = x.getAttribute(a);
      if (/^#[0-9a-f]{6}$/i.test(v)) { const [r, g, b] = rvb(v), k = Math.round(.3 * r + .59 * g + .11 * b).toString(16).padStart(2, "0"); x.setAttribute(a, "#" + k + k + k); }
    }
    return { cadre: [-marge, -marge, largeur + 2 * marge, hauteur + 2 * marge].map(n).join(" "), fond, dessus: [...aPlat, ...ombres, ...suivis, ...lisieres, ...murs, ...mobilier, ...lumieres, trace("g", { "pointer-events": "none" }, ...portes), ...reperes], noms, habiller, forme, decoupe: q => `url(#${id}-p${p.pieces.indexOf(q)})` };
  }
  /** Ce point est-il dans la pièce, sans les angles d'une salle ronde ou d'une proue ? Même règle que dedans(), dans plan.py. */
  const dedans = (q, x, y) => {
    const u = (x - q.x) / q.l * 2 - 1, v = (y - q.y) / q.h * 2 - 1;
    if (q.rond) return u * u + v * v <= 1;
    const [avant, cote] = { "proue-est": [u, v], "proue-ouest": [-u, v], "proue-sud": [v, u], "proue-nord": [-v, u] }[q.forme] || [0, 0];
    return avant <= 0 || Math.abs(cote) <= 1 - .6 * avant;
  };
  return { decor, dedans };
})();
