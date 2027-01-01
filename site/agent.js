// Meneur intégré : Hemji dans la page, avec un shell et Python dans le navigateur (hardness, en WebAssembly).
//
// La boucle de l'agent tourne ici : elle appelle le modèle par le serveur (/api/ia/chat, la clé reste
// sur le serveur) et exécute ses outils dans le shell. Les fichiers de la partie vivent selon le stockage :
//   serveur : donnees/ et secrets/ du serveur, chargés au démarrage, chaque changement renvoyé (/api/espace) ;
//   local   : dans ce navigateur (IndexedDB). La page lit alors la partie ici même, par le même serveur.py ;
//   nextcloud : dans un dossier Nextcloud, par le serveur qui relaie (/api/nextcloud/espace, site/nuage.py).
//               La page lit la partie ici même, comme en mode local.
// Les outils et les jeux viennent du serveur, en lecture seule (/api/espace/base.tar.gz).
import { HardnessWorker, hardnessTools } from "/vendor/hardness/hardness-async.js";
import { IndexedDBStore } from "/vendor/hardness/stores.js";

const ACCUEIL = "/home/user";
const MAX_TOURS = 80;           // appels au modèle pour une seule réponse au joueur
const MAX_SORTIE = 40000;       // caractères d'une sortie d'outil renvoyés au modèle : les règles d'un jeu doivent passer entières
// Avec des comptes, chacun a ses réglages, ses conversations et ses parties locales dans ce navigateur.
const moi = await window.fetch("/api/compte").then(r => r.json()).catch(() => ({}));
const CLE = "hemji.meneur." + (moi.connecte ? `${moi.id}.` : "");
// Nextcloud n'est proposé que si le serveur en a la configuration.
const nuage = await window.fetch("/api/nextcloud").then(r => r.json()).catch(() => ({}));
const STOCKAGES = {
  serveur: "Sur le serveur",
  local: "Dans ce navigateur",
  ...(nuage.configure ? { nextcloud: `Sur Nextcloud (${nuage.dossier})` } : {}),
};
const stockage = Object.hasOwn(STOCKAGES, localStorage[CLE + "stockage"]) ? localStorage[CLE + "stockage"] : "serveur";
const pageIci = stockage !== "serveur";  // la page lit la partie dans le navigateur
const adresse = chemin => new URL(chemin, location.href).href;

/* ---------- Le shell ---------- */
async function json(chemin, corps, signal) {
  const r = await fetchServeur(chemin, corps === undefined ? { signal } : {
    method: "POST", signal, headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps),
  }).catch(e => { throw signal?.aborted ? e : Object.assign(new Error("Connexion au site perdue."), { reessayer: true }); });
  const valeur = await r.json().catch(() => ({}));
  // Sans explication du serveur, c'est le relais devant lui qui répond : le site redémarre.
  if (!r.ok) throw Object.assign(new Error(valeur.erreur || `Le site a répondu HTTP ${r.status}.`),
    { reessayer: valeur.reessayer ?? (!valeur.erreur && r.status >= 500), attente: valeur.attente });
  return valeur;
}

/* Ce qu'a demandé une réponse au joueur, subagent compris : appels, jetons lus, dont en cache (moins chers), et écrits.
   Le nom du champ du cache dépend de l'API : OpenAI, puis DeepSeek, puis Anthropic. */
let mesure = null;
function compterJetons(r) {
  const u = r.usage;
  if (!mesure || !u) return r;
  const cache = u.prompt_tokens_details?.cached_tokens ?? u.prompt_cache_hit_tokens ?? u.cache_read_input_tokens;
  mesure.appels++;
  mesure.lus += u.prompt_tokens || 0;
  mesure.ecrits += u.completion_tokens || 0;
  if (cache != null) mesure.cache = (mesure.cache || 0) + cache;
  return r;
}
function decrireMesure({ appels, lus, ecrits, cache }) {
  const n = x => x.toLocaleString("fr-FR");
  return `${appels} appel${appels > 1 ? "s" : ""} à l'IA · ${n(lus)} jetons lus, ${cache == null || !lus ? "cache non indiqué" : `dont ${Math.round(100 * cache / lus)} % en cache`} · ${n(ecrits)} écrits`;
}

/** Téléphone : l'écran qui s'éteint couperait la réponse. Le navigateur peut refuser (batterie faible, site sans https). */
let ecran = null;
async function garderEcran() {
  try {
    const verrou = await navigator.wakeLock?.request("screen");
    if (enCours) ecran = verrou; else verrou?.release();  // réponse finie entre-temps
  } catch { /* l'écran s'éteindra comme d'habitude */ }
}
function rendreEcran() { ecran?.release().catch(() => {}); ecran = null; }
// Le navigateur reprend le verrou dès que la page est cachée.
document.addEventListener("visibilitychange", () => { if (enCours && document.visibilityState === "visible") garderEcran(); });

const ATTENTES = [3, 10, 30];  // secondes avant chaque nouvel essai ; ensuite, le joueur décide
const dormir = (secondes, signal) => new Promise((suite, echec) => {
  const fin = setTimeout(suite, secondes * 1000);
  signal.addEventListener("abort", () => { clearTimeout(fin); echec(signal.reason); }, { once: true });
});
/** Une réponse du modèle, malgré les pannes passagères. Si elles durent, l'erreur porte `panne`. */
async function demanderIA(corps, signal, acteur) {
  for (let essai = 0; ; essai++) {
    indiquer(`${acteur} réfléchit…`);
    try {
      const r = compterJetons(await json("/api/ia/chat", corps, signal));
      if (r.choices?.[0]?.message) return r;
      throw Object.assign(new Error(r.error?.message || "L'IA a renvoyé une réponse vide."), { reessayer: true });
    } catch (e) {
      if (signal.aborted) throw e;
      noterErreur("ia", {}, e.message);
      const attente = Math.max(ATTENTES[essai] || 0, e.attente || 0);
      if (!e.reessayer || essai >= ATTENTES.length || attente > 60) throw Object.assign(e, { panne: Boolean(e.reessayer) });
      indiquer(`L'IA ne répond pas. Nouvel essai dans ${attente} s (${essai + 1} sur ${ATTENTES.length})…`);
      await dormir(attente, signal);
    }
  }
}

// Stockage « serveur » : le serveur garde donnees/ et secrets/ ; le reste ne vit qu'ici.
const magasinServeur = {
  load: () => json("/api/espace"),
  apply: changes => json("/api/espace", changes),
  clear: async () => {},  // jamais : le serveur garde la partie
};
// Stockage « nextcloud » : pareil, mais le serveur relaie vers un dossier Nextcloud.
const magasinNextcloud = {
  load: () => json("/api/nextcloud/espace"),
  apply: changes => json("/api/nextcloud/espace", changes),
  clear: async () => {},
};
const MAGASINS = { serveur: () => magasinServeur, local: () => new IndexedDBStore(moi.connecte ? `hemji-${moi.id}` : "hemji"), nextcloud: () => magasinNextcloud };

const fetchServeur = window.fetch.bind(window);
let shell = null;
let instantanes = new Map();  // adresse de l'API -> promesse de {code, corps}, en mode local
let pret = null;  // promesse du shell, lancée une fois le panneau en place

async function demarrer() {
  statut("Préparation du shell et de Python…");
  shell = await HardnessWorker.start({
    wasmURL: adresse("/vendor/hardness/hardness.wasm"),
    workerURL: adresse("/vendor/hardness/hardness-worker.js"),
    store: MAGASINS[stockage](),
    modules: {
      python3: { source: adresse("/vendor/hardness/python.wasm"), description: "CPython 3.15" },
      ...hardnessTools(adresse("/vendor/hardness/hardness-tools.wasm")),
    },
    base: [
      { path: "/usr/local/lib", source: adresse("/vendor/hardness/python-lib-compiled.tar.gz") },
      { path: ACCUEIL, source: adresse("/api/espace/base.tar.gz") },
    ],
    remoteCommands: { url: adresse("/api/commandes"), timeout: 180000 },
    config: { timeout_ms: 120000 },
    onChanges: () => { instantanes = new Map(); },
    onStoreError: e => statut(`Partie non enregistrée ${stockage === "nextcloud" ? "sur Nextcloud" : "sur le serveur"} : ${e.message}`, true),
  });
  await shell.exec("mkdir -p donnees secrets .images");
  statut("");
  return shell;
}

// Python ne connaît que l'heure UTC dans le navigateur : chaque script reçoit le décalage de la page.
async function executer(script, { signal, onOutput } = {}) {
  await pret;
  const decalage = -new Date().getTimezoneOffset();
  return shell.exec(`export HEMJI_DECALAGE_MINUTES=${decalage}\n${script}`, { signal, onOutput });
}

/* ---------- Mode local : la page lit la partie dans le navigateur ---------- */
const CORPS = "FIN_DU_CORPS_HEMJI";
async function api(methode, chemin, corps) {
  const entree = methode === "GET" ? "" : ` <<'${CORPS}'\n${corps || "{}"}\n${CORPS}`;
  const r = await executer(`python3 -B site/serveur.py --api ${methode} '${chemin.replace(/'/g, "")}'${entree}`);
  const code = r.exit_code === 0 ? 200 : Number(/HTTP (\d+)/.exec(r.stderr)?.[1] || 500);
  try {
    return { code, corps: await images(JSON.parse(r.stdout)) };
  } catch {
    return { code: 500, corps: { erreur: r.stderr || "Réponse illisible." } };
  }
}

// Les portraits et les lieux sont dans le navigateur : la page les reçoit en adresses blob:.
const blobs = new Map();
const IMAGE = /^\/campagnes\/([a-z0-9-]+)\/(portraits|lieux)\/([a-z0-9-]+\.(jpg|jpeg|png|webp|svg))(\?.*)?$/;
// Dossier d'une campagne, rangée dans celui de son jeu : donnees/JEU/ID.
const dossiers = new Map();
function dossierCampagne(id) {
  if (!dossiers.has(id)) {
    // Le ls du shell ne connaît pas -d ; le motif * laisse de côté .corbeille.
    dossiers.set(id, executer(`for d in donnees/*/${id}; do [ -d "$d" ] && echo "$d"; done; true`).then(r => {
      const d = r.stdout.split("\n").map(x => x.trim()).find(Boolean);
      if (!d) { dossiers.delete(id); throw new Error(`Campagne introuvable : ${id}`); }
      return `${ACCUEIL}/${d}`;
    }));
  }
  return dossiers.get(id);
}

async function images(valeur) {
  if (typeof valeur === "string") {
    const m = IMAGE.exec(valeur);
    if (!m) return valeur;
    if (!blobs.has(valeur)) {
      const type = { svg: "image/svg+xml", png: "image/png", webp: "image/webp" }[m[4]] || "image/jpeg";
      blobs.set(valeur, dossierCampagne(m[1]).then(d => shell.readBytes(`${d}/${m[2]}/${m[3]}`))
        .then(o => URL.createObjectURL(new Blob([o], { type }))).catch(() => null));
    }
    return blobs.get(valeur);
  }
  if (Array.isArray(valeur)) return Promise.all(valeur.map(images));
  if (valeur && typeof valeur === "object") {
    const sortie = {};
    for (const [k, v] of Object.entries(valeur)) sortie[k] = await images(v);
    return sortie;
  }
  return valeur;
}

if (pageIci) {
  window.fetch = async (entree, init = {}) => {
    const url = new URL(typeof entree === "string" ? entree : entree.url, location.href);
    if (url.origin !== location.origin || !/^\/api\/(etat$|campagnes\/)/.test(url.pathname)) {
      return fetchServeur(entree, init);
    }
    await pret;
    const methode = (init.method || "GET").toUpperCase();
    let reponse;
    if (methode === "GET") {
      if (!instantanes.has(url.pathname)) instantanes.set(url.pathname, api("GET", url.pathname));
      reponse = await instantanes.get(url.pathname);
    } else {
      reponse = await api(methode, url.pathname, init.body);
    }
    return new Response(JSON.stringify(reponse.corps), { status: reponse.code, headers: { "Content-Type": "application/json" } });
  };
}

// Mode serveur : les notes du joueur changent sur le serveur, par la page ; le meneur doit lire les dernières.
async function rafraichirNotes() {
  if (stockage !== "serveur") return;
  const etat = await json("/api/etat");
  for (const c of etat.campagnes || []) {
    const { texte } = await json(`/api/campagnes/${encodeURIComponent(c.id)}/notes`);
    const chemin = `${await dossierCampagne(c.id)}/notes.md`;
    const actuel = await shell.readFile(chemin).catch(() => "");
    if (texte && texte !== actuel) await shell.writeFile(chemin, texte);
  }
}

// Pareil pour un pion que le joueur a déplacé sur la carte (site/app.js) : sans cela, la prochaine commande du
// meneur remettrait l'ancienne position.
let carteTouchee = false;
window.Meneur = { occupe: () => Boolean(enCours), carteTouchee: () => { carteTouchee = true; },
  /** Une phrase venue de la carte : elle s'ajoute à ce que le joueur écrivait, sans l'envoyer. */
  proposer: texte => { saisie.value = [saisie.value.trim(), texte].filter(Boolean).join(" "); saisie.dispatchEvent(new Event("input")); saisie.focus(); } };
async function rafraichirCombat() {
  if (stockage !== "serveur" || !carteTouchee) return;
  for (const e of (await magasinServeur.load()).entries) {
    if (!/\/(combat|[a-z0-9-]+\.plan)\.json$/.test(e.path) || !e.data) continue;
    const texte = new TextDecoder().decode(Uint8Array.from(atob(e.data), x => x.charCodeAt(0)));
    if (texte !== await shell.readFile(e.path).catch(() => "")) await shell.writeFile(e.path, texte);
  }
  carteTouchee = false;
}

/* ---------- Dés ---------- */
// La page n'anime un jet que sur la page de la campagne. Ici, on suit la campagne active où que soit le joueur :
// des.js (Des.arrivee) retient les jets déjà vus, et n'anime que les nouveaux.
async function suivreDes() {
  if (typeof Des === "undefined") return;
  try {
    await shell.flush();  // mode serveur : que le jet soit arrivé sur le serveur avant de relire
    const r = await window.fetch("/api/campagnes/active");
    if (r.ok) { const camp = await r.json(); Des.arrivee(camp); return camp; }
  } catch { /* pas de campagne active, ou site injoignable : rien à animer */ }
}

/* ---------- Outils du modèle ---------- */
const fonction = (name, description, properties, required) =>
  ({ type: "function", function: { name, description, parameters: { type: "object", properties, required } } });
const OUTILS = [
  fonction("shell", "Exécute un script dans le shell POSIX (python3, outils courants, sans réseau), dans /home/user. " +
    "Renvoie le code de sortie, la sortie et les erreurs.", { script: { type: "string" } }, ["script"]),
  fonction("lire", "Lit un fichier texte, en entier ou à partir d'une ligne.", {
    chemin: { type: "string", description: "Relatif à /home/user, ou absolu." },
    debut: { type: "integer", description: "Première ligne, à partir de 1." },
    nombre: { type: "integer", description: "Nombre de lignes (défaut : 2000)." },
  }, ["chemin"]),
  fonction("ecrire", "Écrit un fichier texte en entier (dossiers créés au besoin).", {
    chemin: { type: "string" }, contenu: { type: "string" },
  }, ["chemin", "contenu"]),
  fonction("modifier", "Remplace un passage d'un fichier texte. Le passage doit s'y trouver une seule fois, recopié exactement.", {
    chemin: { type: "string" }, ancien: { type: "string" }, nouveau: { type: "string" },
  }, ["chemin", "ancien", "nouveau"]),
  fonction("agent", "Confie une tâche à un subagent de .claude/agents/ (par exemple chroniqueur), avec les mêmes " +
    "outils. Renvoie son compte rendu.", {
    nom: { type: "string" }, consigne: { type: "string", description: "Tout ce dont il a besoin : il ne voit pas la conversation." },
  }, ["nom", "consigne"]),
];

const absolu = chemin => (chemin.startsWith("/") ? chemin : `${ACCUEIL}/${chemin}`);
const guillemets = s => `'${String(s).replace(/'/g, "'\\''")}'`;
function couper(texte) {
  if (texte.length <= MAX_SORTIE) return texte;
  const moitie = MAX_SORTIE / 2;
  return `${texte.slice(0, moitie)}\n[… ${texte.length - MAX_SORTIE} caractères coupés …]\n${texte.slice(-moitie)}`;
}

// Les noms de Claude Code, que certains modèles emploient par habitude ou d'après les consignes d'un subagent.
const AUTRES_NOMS = { bash: "shell", read: "lire", write: "ecrire", "écrire": "ecrire", edit: "modifier" };
const AUTRES_CHAMPS = { command: "script", commande: "script", file_path: "chemin", path: "chemin", fichier: "chemin", offset: "debut", limit: "nombre",
  content: "contenu", texte: "contenu", old_string: "ancien", new_string: "nouveau", subagent_type: "nom", prompt: "consigne" };
const nomOutil = nom => AUTRES_NOMS[String(nom).toLowerCase()] || nom;
function normaliserArgs(args) {
  const sortie = { ...args };
  for (const [autre, vrai] of Object.entries(AUTRES_CHAMPS)) if (autre in sortie && !(vrai in sortie)) sortie[vrai] = sortie[autre];
  return sortie;
}
/** Un fichier introuvable : montrer ce qu'il y a à côté, plutôt que de laisser deviner. */
async function lireFichier(chemin) {
  try { return await shell.readFile(chemin); }
  catch (e) {
    const dossier = chemin.replace(/\/[^/]*$/, "") || "/";
    const r = await executer(`ls ${guillemets(chemin)} 2>/dev/null || ls ${guillemets(dossier)}`);
    throw new Error(`${chemin} : fichier introuvable ou illisible (${e.message}). ` +
      (r.exit_code ? `Le dossier ${dossier} n'existe pas non plus.` : `Présents à cet endroit : ${r.stdout.trim().split("\n").slice(0, 60).join(", ") || "rien"}.`));
  }
}

/* Journal des erreurs d'outils et d'IA, avec les conversations de la campagne : de quoi corriger le site sans lire la
   partie. Les noms, les chemins et les citations en sont retirés. */
const MAX_ERREURS = 200;
let erreurs = [];  // pas encore écrites
const SOUS_COMMANDES = /\b(?:(memoire|partie|fiche|combat|temps|lieu|plan)\.py\s+([a-z]+)|([a-z_]+)\.py(?:\s+--api\s+([A-Z]+))?)/g;
const echoue = sortie => /^(code de sortie [1-9]|Erreur|Outil inconnu)/.test(sortie)
  && !/^code de sortie 1\n(?![^]*\[erreurs\])/.test(sortie);  // un grep qui ne trouve rien n'est pas une erreur
function noterErreur(nom, args, sortie) {
  const script = String(args?.script ?? "");
  const commandes = [...new Set([...script.matchAll(SOUS_COMMANDES)].map(m => m[1] ? `${m[1]}.py ${m[2]}` : `${m[3]}.py${m[4] ? ` ${m[4]}` : ""}`))];
  let texte = sortie;
  if (nom === "shell") texte = (sortie.split("[erreurs]\n")[1] || "").trim().split("\n").at(-1).split(" : ")[0] || sortie.split("\n")[0];
  texte = texte.split("Présents à cet endroit")[0]
    .replace(/\b(arguments?|choice|value): .*/s, "$1: …")
    .replace(/(?:\/home\/user\/)?\b(donnees|secrets)\/[^\s"'»,)]*/g, "$1/…")
    .replace(/«[^»]*»|"[^"]*"|(?<!\p{L})'[^']*'/gu, "« … »");
  if (nom !== "ia") texte = texte.replace(/(?<=[\p{Ll},;:] )\p{Lu}\p{Ll}[\p{L}’-]*/gu, "…");
  for (const id of new Set(script.match(/(?<![\w-])[a-z0-9]+(?:-[a-z0-9]+)+/g))) texte = texte.replaceAll(id, "…");
  erreurs.push({ date: new Date().toISOString().slice(0, 19), outil: nom, ...(commandes.length ? { commandes } : {}), erreur: texte.trim().slice(0, 300) });
  erreurs = erreurs.slice(-MAX_ERREURS);
}
const fichierErreurs = async campagne => `${(await dossierCampagne(campagne)).replace("/donnees/", "/secrets/")}/.conversations/erreurs.jsonl`;
const lireErreurs = async campagne => (await shell.readFile(await fichierErreurs(campagne)).catch(() => "")).split("\n").filter(Boolean);
async function garderErreurs(campagne) {
  if (!erreurs.length || !campagne) return;  // pas encore de campagne : à la prochaine réponse
  const nouvelles = erreurs;
  try {
    const f = await fichierErreurs(campagne);
    await executer(`mkdir -p ${guillemets(f.replace(/\/[^/]*$/, ""))}`);
    await shell.writeFile(f, [...await lireErreurs(campagne), ...nouvelles.map(e => JSON.stringify(e))].slice(-MAX_ERREURS).join("\n") + "\n");
    erreurs = erreurs.filter(e => !nouvelles.includes(e));
  } catch { /* jamais au prix de la partie */ }
}

async function outil(nom, args, signal, profondeur) {
  try {
    const connu = OUTILS.find(o => o.function.name === nom)?.function.parameters;
    if (!connu) return `Outil inconnu : ${nom}. Outils : ${OUTILS.map(o => o.function.name).join(", ")}.`;
    const manque = connu.required.filter(k => typeof args[k] !== "string" || (!args[k] && !["contenu", "nouveau"].includes(k)));
    if (manque.length) return `Erreur : rien n'a été fait. L'outil ${nom} demande ${connu.required.join(", ")} (texte). Il manque : ${manque.join(", ")}.`;
    if (nom === "shell") {
      const r = await executer(String(args.script ?? ""), { signal });
      if (/\bdes\.py\b|\bcombat\.py\b/.test(args.script)) await suivreDes();
      return couper(`code de sortie ${r.exit_code}\n${r.stdout}${r.stderr ? `\n[erreurs]\n${r.stderr}` : ""}`);
    }
    if (nom === "lire") {
      await pret;
      const lignes = (await lireFichier(absolu(args.chemin))).split("\n");
      const debut = Math.max(1, Number(args.debut) || 1);
      const extrait = lignes.slice(debut - 1, debut - 1 + (Number(args.nombre) || 2000));
      return couper(extrait.join("\n") + (debut - 1 + extrait.length < lignes.length ? `\n[… ${lignes.length} lignes en tout]` : ""));
    }
    if (nom === "ecrire") {
      const chemin = absolu(args.chemin);
      await executer(`mkdir -p ${guillemets(chemin.replace(/\/[^/]*$/, "") || "/")}`);
      await shell.writeFile(chemin, String(args.contenu ?? ""));
      return `${chemin} écrit.`;
    }
    if (nom === "modifier") {
      await pret;
      const chemin = absolu(args.chemin), texte = await lireFichier(chemin);
      const fois = texte.split(args.ancien).length - 1;
      if (fois !== 1) return `Erreur : rien n'a été modifié. Le passage « ancien » se trouve ${fois} fois dans ${chemin} : ` +
        (fois ? "allonge-le pour qu'il soit unique." : "relis le fichier et recopie le passage exactement.");
      await shell.writeFile(chemin, texte.replace(args.ancien, () => args.nouveau));
      return `${chemin} modifié.`;
    }
    if (nom === "agent") {
      if (profondeur > 0) return "Un subagent ne peut pas en lancer un autre.";
      if (!/^[a-z0-9-]+$/.test(args.nom || "")) return "Nom de subagent incorrect.";
      const consignes = await shell.readFile(`${ACCUEIL}/.claude/agents/${args.nom}.md`).catch(() => null);
      if (!consignes) return `Pas de subagent « ${args.nom} » dans .claude/agents/.`;
      const fil = [{ role: "user", content: String(args.consigne ?? "") }];
      return await boucle(await systemeSubagent(consignes), fil, OUTILS.filter(o => o.function.name !== "agent"),
        signal, profondeur + 1, `Le ${args.nom}`);
    }
  } catch (e) {
    if (signal?.aborted || e.panne) throw e;  // IA en panne pendant un subagent : le joueur décide
    return `Erreur : ${e.message}`;
  }
}

// Ce que fait le meneur, en mots du joueur : la ligne d'activité sous la conversation.
const ACTIVITES = [
  [/\bdes\.py\b/, "lance les dés"],
  [/\bimage\b[^\n]*--style\s+lieu/, "dessine le lieu"],
  [/\bimage\b[^\n]*--style\s+carte/, "dessine une carte"],
  [/(^|[\s;&|(])image\s+--/, "dessine un portrait"],
  [/\b(portrait|lieu)\.py\b/, "accroche l'image à la fiche"],
  [/(^|[\s;&|(])wiki\s/, "consulte le wiki des règles"],
  [/\bmemoire\.py\s+(fait|corriger)/, "note ce qui vient d'être établi"],
  [/\bmemoire\.py\s+controle/, "vérifie la cohérence de l'histoire"],
  [/\bmemoire\.py/, "fouille sa mémoire"],
  [/\bcombat\.py/, "gère le combat"],
  [/\btemps\.py/, "fait avancer le temps"],
  [/\bfiche\.py/, "tient la fiche à jour"],
  [/\bpartie\.py\s+(campagne|scenario|pretire)/, "prépare la partie"],
  [/\bpartie\.py/, "regarde où en est la partie"],
  [/serveur\.py\s+--api\s+GET/, "regarde la page de la campagne"],
  [/serveur\.py\s+--api/, "met la page de la campagne à jour"],
  [/\/chroniques\//, "écrit la chronique"],
  [/\bsecrets\/[^\s]*\/notes\//, "prend ses notes de MJ"],
  [/\bsecrets\//, "relit ses secrets de MJ"],
  [/\blivre\.py\b|\/livres\//, "consulte le livre du jeu"],
  [/\bregles\/|\bmj\.md\b/, "consulte les règles"],
  [/\bpretires\//, "regarde le personnage prêt à jouer"],
  [/\bjeux\//, "consulte le livre du jeu"],
];
function decrire(nom, args, acteur) {
  if (nom === "agent") return `${acteur} confie la suite au ${args.nom || "subagent"}…`;
  const texte = String(nom === "shell" ? args.script : args.chemin ?? "");
  const trouve = ACTIVITES.find(([motif]) => motif.test(texte));
  if (trouve) return `${acteur} ${trouve[1]}…`;
  return `${acteur} ${nom === "ecrire" || nom === "modifier" ? "écrit" : nom === "lire" ? "relit ses documents" : "prépare la suite"}…`;
}
const majuscule = t => t.charAt(0).toUpperCase() + t.slice(1);

// Ni l'en-tête des consignes, ni leurs passages réservés à Claude Code (lancer le site, taper /jouer…).
const sansEntete = texte => texte.replace(/^---\n[\s\S]*?\n---\n/, "").replace(/<!-- claude-code -->[\s\S]*?<!-- \/claude-code -->/g, "");
async function systeme(consignes, fin = "") {
  await pret;
  const ici = await shell.readFile(`${ACCUEIL}/site/meneur.md`);
  return `${ici}\n\n---\n\n${sansEntete(consignes)}${fin ? `\n\n---\n\n${fin}` : ""}`;
}

/** Un subagent ne reçoit pas les consignes du MJ : seulement l'usage des outils, où est la partie, et son rôle. */
async function systemeSubagent(consignes) {
  const ici = await shell.readFile(`${ACCUEIL}/site/subagent.md`);
  const ou = await executer("python3 -B outils/partie.py").then(r => r.exit_code ? "" : r.stdout.trim()).catch(() => "");
  return [ici, ou && `# La partie en cours\n\n${ou}`, sansEntete(consignes)].filter(Boolean).join("\n\n---\n\n");
}

/* ---------- Rappel : ce qui est établi sur ce que le joueur évoque (outils/memoire.py rappel) ---------- */
// Gardé à part du message : le joueur ne le voit pas, sauf avec « Coulisses », et le modèle le relit au même endroit.
function pourModele({ rappel, point, pointRate, session, depassee, archivee, campagne, titre, panne, alerte, mesure, propositions, ...m }) {
  if (rappel || point) return { ...m, content: [point && `<point>\n${point}\n</point>`, m.content, rappel && `<rappel>\n${rappel}\n</rappel>`].filter(Boolean).join("\n\n") };
  // Le modèle imite ses réponses passées : une seule réplique sans « [Nom] » et il cesse d'écrire qui parle.
  if (m.role === "assistant" && m.content) return { ...m, content: m.content.replace(/^[ \t]*«[ \u00a0\u202f]*([^»\n]+?)[ \u00a0\u202f]*»(.*)$/gm, "— $1$2")
    .replace(/^([ \t]*[—–][ \t]*)(?![ \t]*\**\[)(.*)$/gm, (_, tiret, suite) => `${tiret}[${glossaire.get(parleurDevine(`— ${suite.replace(/\*/g, "")}`)?.cle)?.titre || "Quelqu'un"}] ${suite}`) };
  return m;
}
// Ce que tente le personnage, dit en un mot par le modèle choisi avant que Hemji réponde : memoire.py en tire la règle et
// le score utiles. Sans réponse à temps, le rappel s'en remet à ses mots-clés.
const DELAI_ACTION = 3000, ESSAIS_ACTION = 3;
const echecsAction = new Map();  // modèle -> échecs de suite : un modèle trop lent ne fait pas attendre à chaque message
let consigneAction = "";
/** Une scène est ouverte et pas finie : ni mise en place, ni bilan, ni préparation du scénario suivant. */
async function partieEnCours() {
  if (!enJeu()) return false;
  const titres = conversation.filter(m => m.role === "assistant" && !m.tool_calls).flatMap(m => (m.content || "").match(/^#{1,2} +\S.*/gm) || []);
  if (/^#+ +\**fin\b\s*:/i.test(titres.at(-1))) return false;
  const racine = await dossierCampagne(conversation[0].campagne || await campagneActive());
  const { scenario } = JSON.parse(await shell.readFile(`${racine}/campagne.json`));
  if (!scenario) return false;
  const { etat, scene } = JSON.parse(await shell.readFile(`${racine}/scenarios/${scenario}/scenario.json`));
  return etat === "en cours" && Boolean(scene);
}
async function reconnaitre(texte, signal) {
  const modele = choixModele.value, echecs = echecsAction.get(modele) || 0;
  if (!caseAction.checked || horsJeu(texte) !== null || texte.trim().length < 12 || echecs >= ESSAIS_ACTION) return "";
  if (!await partieEnCours().catch(() => false)) return "";
  try {
    const actions = JSON.parse(await shell.readFile(`${ACCUEIL}/outils/actions.json`));
    consigneAction ||= "Un joueur de jeu de rôle écrit à son maître de jeu. Dis quelle action tente son personnage, dans cette liste :\n" +
      Object.entries(actions).map(([nom, sens]) => `${nom} : ${sens}`).join("\n") +
      "\nRéponds seulement par le nom de l'action, ou deux noms séparés par une virgule s'il en tente vraiment deux. Dans le doute : aucune.";
    const avant = enClair(conversation.slice(0, -1)).at(-1)?.slice(-600) || "";
    const r = compterJetons(await json("/api/ia/chat", {
      model: modele, max_tokens: 300, reflexion: false,
      messages: [
        { role: "system", content: consigneAction },
        { role: "user", content: `${avant && `Juste avant, pour comprendre le message :\n${avant}\n\n`}Message du joueur :\n${texte}` },
      ],
    }, AbortSignal.any([signal, AbortSignal.timeout(DELAI_ACTION)])));
    const dites = (r.choices?.[0]?.message?.content || "").toLowerCase().match(/[a-z_]+/g)?.filter(a => Object.hasOwn(actions, a)) || [];
    echecsAction.set(modele, dites.length ? 0 : echecs + 1);
    return dites.slice(0, 2).join(",");
  } catch {
    if (!signal.aborted) echecsAction.set(modele, echecs + 1);
    return "";
  }
}
async function rappeler(texte, actions, signal) {
  try {
    const session = conversation[0].session ??= String(Date.now());
    const echange = conversation.filter(m => m.role === "user").length;
    const fin = `FIN_${crypto.getRandomValues(new Uint32Array(2)).join("")}`;
    const r = await executer(`python3 -B outils/memoire.py rappel --session ${session.replace(/\D/g, "")} --echange ${echange}${actions && ` --actions ${actions}`} <<'${fin}'\n${texte}\n${fin}`, { signal });
    return r.exit_code === 0 ? r.stdout.trim() : "";
  } catch {
    return "";  // jamais au prix de la partie
  }
}

// Ton et cadre de l'univers, redonnés à chaque réponse. Vide tant qu'il n'y a pas de campagne.
async function cadreDuJeu(signal) {
  try {
    const r = await executer("python3 -B outils/memoire.py cadre", { signal });
    return r.exit_code === 0 ? r.stdout.trim() : "";
  } catch {
    return "";
  }
}

// Hemji n'écrit de titre (scénario, chapitre) qu'en ouvrant l'aventure ou sa reprise : avant, il met la partie en place.
const enJeu = () => conversation.some(m => m.role === "assistant" && !m.tool_calls && /^#{1,2} +\S/m.test(m.content || ""));

// Redit à chaque message : dans les consignes seules, une longue partie bavarde l'emporte, car le modèle imite ses réponses.
const LONGUEUR = "Longueur : 100 à 180 mots, 250 pour une ouverture de chapitre, un lieu nouveau, un moment fort ou une révélation. " +
  "Paroles des PNJ, en tout : 50 mots au plus, même si le joueur les interroge. Deux exceptions : un PNJ connu pour être bavard (100 mots), " +
  "et celui qui livre enfin beaucoup d'important au PJ (150 mots). Un taciturne ou un méfiant : dix mots. " +
  "Si le PJ pose une question, le PNJ y répond de vive voix, sans tout dire. " +
  "Chaque réplique dans son paragraphe, tiret puis nom entre crochets, jamais de guillemets : « — [Frère Anselme] Qui va là ? » ; " +
  "« — [Homme masqué] » ou « — [Une voix] » si le PJ ignore qui parle. " +
  "Ce que tente le PJ se lance sans --secret : le joueur voit rouler ses dés. Après un jet public : une ligne « > **Jet** : … » avec le détail et le résultat, puis le récit, sans chiffres.";
// Les vieilles sorties d'outils sont raccourcies pour le modèle, qui peut relancer l'outil ; la conversation gardée reste
// entière. La limite avance par pas : la changer à chaque message ferait relire toute la conversation au prix fort.
const ECHANGES_ENTIERS = 3, PAS = 4, SORTIE_ANCIENNE = 1200;
const A_GARDER = /\b(?:mj|REGLES|scenario|intrigue)\.md\b/;  // lus une fois, utiles toute la séance
function alleger(fil) {
  const joueur = fil.flatMap((m, i) => m.role === "user" ? [i] : []);
  const limite = joueur[Math.floor(Math.max(0, joueur.length - ECHANGES_ENTIERS) / PAS) * PAS] ?? 0;
  const gardes = new Set(fil.flatMap(m => m.tool_calls || []).filter(a => A_GARDER.test(a.function.arguments)).map(a => a.id));
  return fil.map((m, i) => m.role !== "tool" || i >= limite || gardes.has(m.tool_call_id) || m.content.length <= SORTIE_ANCIENNE * 1.5 ? m
    : { ...m, content: `${m.content.slice(0, SORTIE_ANCIENNE)}\n[… ancienne sortie raccourcie : ${m.content.length - SORTIE_ANCIENNE} caractères retirés. Relance la commande si tu en as besoin.]` });
}
/** La conversation telle que le modèle la lit. Le rappel de longueur n'est ni gardé ni montré. */
function pourEnvoi(tous, jeu) {
  const fil = tous.slice(Math.max(0, tous.findLastIndex(m => m.point)));  // avant le dernier point : résumé dedans
  const dernier = jeu ? fil.findLastIndex(m => m.role === "user") : -1;
  const messages = alleger(fil).map((m, i) => pourModele(i === dernier && horsJeu(m.content) === null
    ? { ...m, rappel: [m.rappel, LONGUEUR].filter(Boolean).join("\n\n") } : m));
  // Un message resté sans réponse puis un autre : certaines API refusent deux messages du joueur à la suite.
  return messages.reduce((liste, m) => {
    if (m.role === "user" && liste.at(-1)?.role === "user") liste[liste.length - 1] = { ...m, content: `${liste.at(-1).content}\n\n${m.content}` };
    else liste.push(m);
    return liste;
  }, []);
}

// Le joueur doit lire tous les jets publics du tour. Ceux que Hemji n'a pas dits sont ajoutés sous son récit ; il les
// relit ensuite dans sa propre réponse, ce qui lui en redonne l'habitude.
let jetsAvant = { campagne: undefined, cles: new Set() };
const jetsDe = camp => (camp?.scenarios || []).flatMap(s => (s.jets || []).map(j => ({ ...j, cle: `${camp.id}/${s.id}/${j.n}` })));
const SANS_RECIT = new Set(["initiative", "secret", "tirage"]);
/** Jets dont ni les dés ni le total ne figurent dans une ligne de jet du récit. Un même nombre ne sert qu'une fois. */
function jetsOublies(jets, recit) {
  const lignes = recit.split("\n").filter(l => /^\s*>.*\bjet/i.test(l) || estJet(l.replace(/^\s*>\s?/, "")));
  const dits = lignes.flatMap(l => [...l.replace(/\*/g, "")
    .replace(/(?:contre|\bCA|\bDD|\bMR|seuil|difficulté|écart)(?:\s+(?:de|CA|DD))?\s*[+−–-]?\s*\d+|[+−–-]\s*\d+|\d*d\d+/giu, " ").matchAll(/\d+/g)].map(m => m[0]));
  return jets.filter(j => {
    if (SANS_RECIT.has(j.type)) return false;
    const siens = [...j.texte.matchAll(/(?:\bd\d+ = |total )(\d+)/gi)].map(m => m[1]);
    const trouve = siens.filter(n => dits.includes(n));
    for (const n of trouve) dits.splice(dits.indexOf(n), 1);
    return siens.length && !trouve.length;
  });
}
const ligneJet = j => `> **Jet** : ${j.qui && !(j.raison || "").includes(j.qui) && !j.texte.startsWith(j.qui) ? `${j.qui}, ` : ""}${[j.raison, ...j.texte.split("\n").map(l => l.replace(/^\s*(?:=>|Attaque -)\s*/, "").trim())].filter(Boolean).join(" ; ").replace(/[*\n]/g, " ")}`;
async function completerJets(contenu, messages) {
  const camp = await suivreDes();
  const tour = messages.slice(messages.findLastIndex(m => m.role === "user") + 1), dit = role => tour.filter(m => m.role === role).map(m => m.content);
  // Campagne ouverte pendant ce tour (ou site muet au départ) : seuls comptent les jets vus dans les sorties d'outils.
  const connue = camp?.id === jetsAvant.campagne, sorties = dit("tool").join("\n");
  const neufs = jetsDe(camp).filter(j => connue ? !jetsAvant.cles.has(j.cle) : sorties.includes(j.texte.split("\n")[0]));
  const oublies = jetsOublies(neufs, [...dit("assistant"), contenu].join("\n"));
  if (!oublies.length) return contenu;
  // À la suite des jets déjà dits, sinon après le récit, avant les suggestions.
  const fin = SUGGESTION.exec(contenu)?.[0].trim(), blocs = sansSuggestion(contenu).split(/\n\s*\n/);
  const place = blocs.findLastIndex(b => /^\s*>.*\bjet/i.test(b.split("\n")[0]));
  blocs.splice(place < 0 ? blocs.length : place + 1, 0, ...oublies.map(ligneJet));
  return [...blocs, fin].filter(Boolean).join("\n\n");
}

async function boucle(invite, fil, outils, signal, profondeur = 0, acteur = "Hemji") {
  const reflexion = enJeu();  // pendant la mise en place, réfléchir avant chaque commande prend des minutes
  for (let tour = 0; tour < MAX_TOURS; tour++) {
    etapes++;
    const envoi = {
      model: choixModele.value, max_tokens: 16384, tools: outils, reflexion,
      ...(tour === MAX_TOURS - 1 ? { tool_choice: "none" } : {}),  // dernière étape : répondre au joueur
      messages: [{ role: "system", content: invite }, ...pourEnvoi(fil, reflexion && !profondeur)],
    };
    const r = await demanderIA(envoi, signal, majuscule(acteur));
    const m = r.choices[0].message;
    // Ce que le modèle a lu, en jetons ; sans décompte de l'API, environ un pour quatre caractères.
    if (!profondeur) poids = r.usage?.prompt_tokens || Math.round(JSON.stringify(envoi).length / 4);
    const message = { role: "assistant", content: m.content || "" }, illisibles = new Set();
    if (m.tool_calls?.length) message.tool_calls = m.tool_calls.map(a => {
      let args = a.function.arguments || "{}";
      // Un appel coupé ou mal écrit, renvoyé tel quel, ferait refuser toute la suite par certaines API.
      try { if (!JSON.parse(args) || typeof JSON.parse(args) !== "object") throw 0; } catch { illisibles.add(a.id); args = "{}"; }
      return { ...a, function: { ...a.function, name: nomOutil(a.function.name), arguments: args } };
    });
    if (!profondeur && !message.tool_calls && message.content.trim()) message.content = await completerJets(message.content, fil);
    fil.push(message);
    if (!profondeur) garder();  // à chaque étape : la page peut être fermée avant la fin
    montrer(message, profondeur);
    if (!message.tool_calls) return message.content;
    for (const appel of message.tool_calls) {
      const args = illisibles.has(appel.id) ? null : normaliserArgs(JSON.parse(appel.function.arguments));
      if (args) indiquer(decrire(appel.function.name, args, majuscule(acteur)));
      const sortie = args ? await outil(appel.function.name, args, signal, profondeur) : "Erreur : rien n'a été fait. " + (r.choices[0].finish_reason === "length"
        ? "L'appel a été coupé, car trop long : écris le début avec « ecrire », puis la suite en plusieurs fois avec « shell » (cat >> FICHIER <<'FIN')."
        : "Les arguments ne sont pas du JSON correct : refais l'appel, avec les guillemets et les retours à la ligne échappés.");
      if (echoue(sortie)) noterErreur(profondeur ? `${appel.function.name} (${acteur.replace(/^Le /, "")})` : appel.function.name, args, sortie);
      const reponse = { role: "tool", tool_call_id: appel.id, content: sortie };
      fil.push(reponse);
      if (!profondeur) garder();
      montrer(reponse, profondeur);
    }
  }
  return "J'ai atteint le nombre maximal d'étapes pour une seule réponse.";
}

/* ---------- Actions proposées ---------- */
// Hemji termine sa réponse par « Suggestions : … | … | … » (ou une liste) : retirées du récit, elles deviennent des boutons.
const SUGGESTION = /(?:^|\n)[ \t>*_]*Suggestions?[*_]*[ \t\u00a0]*:[ \t\u00a0*_]*([^\n]*(?:\n\s*(?:[-–—*•]|\d+[.)])[ \t]+[^\n]+)*)\s*$/i;
const MAX_PROPOSITIONS = 3;
const nettoyer = t => t.replace(/^[\s*_\u00a0]+|[\s*_\u00a0]+$/g, "").replace(/^[«"“][\s\u00a0]*([^«»"“”]*?)[\s\u00a0]*[»"”]$/, "$1");
const decouper = texte => [...new Set(texte.split(/\n|\s\|\s/).map(t => nettoyer(t.replace(/^\s*(?:[-–—*•|]|\d+[.)])\s+/, ""))).filter(Boolean))]
  .slice(0, MAX_PROPOSITIONS);
const suggestions = texte => decouper(SUGGESTION.exec(texte || "")?.[1] || "");
const sansSuggestion = texte => (texte || "").replace(SUGGESTION, "").trimEnd();

const SOUFFLEUR = "Tu souffles au joueur d'une partie de jeu de rôle ses prochaines répliques possibles à Hemji, le maître de jeu. " +
  "Écris trois choses différentes que le joueur pourrait répondre maintenant : chacune à la première personne, en une phrase de moins de vingt mots. " +
  "En jeu, c'est ce que fait ou dit son personnage, d'après ce qu'il sait et ce qu'il cherche, sans solution qu'il ignore. " +
  "L'une des trois suit la piste ou l'objectif en cours, tel que la conversation le montre ; ne la signale pas. " +
  "Si Hemji vient de poser une question, ce sont des réponses simples à cette question. " +
  "Réponds seulement par ces trois phrases, une par ligne, sans numéro, guillemets ni commentaire.";
// Le modèle a oublié les suggestions : un court appel à part, sur la fin de la conversation, sans outils.
async function suggerer(signal) {
  const visibles = enClair(conversation).slice(-6).join("\n\n");
  try {
    const r = compterJetons(await json("/api/ia/chat", {
      model: choixModele.value, max_tokens: 300, reflexion: false,
      messages: [
        { role: "system", content: SOUFFLEUR },
        { role: "user", content: `Fin de la conversation :\n\n${visibles}\n\nRépliques possibles du joueur :` },
      ],
    }, signal));
    const texte = r.choices?.[0]?.message?.content || "", dites = suggestions(texte);
    return dites.length ? dites : decouper(texte);
  } catch {
    return [];
  }
}

const retirerPropositions = () => fil.querySelectorAll(":scope > .propositions").forEach(p => p.remove());
/** Sous la dernière réponse, des actions à cliquer. Un clic envoie ; ce que le joueur écrivait reste dans la saisie. */
function proposer(textes) {
  retirerPropositions();
  if (!textes.length) return;
  fil.append(el("ul", { class: "propositions", "aria-label": "Propositions d'actions" }, ...textes.map(texte => {
    const choix = el("button", { type: "button" }, texte);
    choix.onclick = () => envoyer(texte);
    return el("li", {}, choix);
  })));
}

/* ---------- Conversation ---------- */
let conversation = [];
try { conversation = JSON.parse(localStorage[CLE + "conversation." + stockage] || "[]"); } catch { conversation = []; }
const garder = () => {
  try { localStorage[CLE + "conversation." + stockage] = JSON.stringify(conversation); }
  catch { statut("Conversation trop longue pour être gardée dans ce navigateur : ouvre-en une nouvelle.", true); }
};

// Chaque conversation est aussi gardée avec sa campagne, pour la reprendre plus tard ou sur un autre appareil :
// secrets/JEU/CAMPAGNE/.conversations/SESSION.b64 (JSON, gzip, base64 : le shell n'écrit que
// du texte). Dans secrets/, car elle contient les coulisses du meneur.
const parFlux = (donnees, flux) => new Response(new Blob([donnees]).stream().pipeThrough(flux));
async function compresser(texte) {
  const octets = new Uint8Array(await parFlux(texte, new CompressionStream("gzip")).arrayBuffer());
  let binaire = "";
  for (let i = 0; i < octets.length; i += 32768) binaire += String.fromCharCode(...octets.subarray(i, i + 32768));
  return btoa(binaire);
}
const decompresser = b64 => parFlux(Uint8Array.from(atob(b64.trim()), x => x.charCodeAt(0)), new DecompressionStream("gzip")).text();
async function ecrireArchive(messages, campagne, fin = Date.now()) {
  const racine = await dossierCampagne(campagne);
  const dossier = racine.replace("/donnees/", "/secrets/") + "/.conversations";
  const tete = messages[0], session = tete.session ??= String(Date.now());
  tete.campagne = campagne;
  tete.titre = JSON.parse(await shell.readFile(`${racine}/campagne.json`)).titre;
  await executer(`mkdir -p ${guillemets(dossier)}`);
  await shell.writeFile(`${dossier}/${session}.b64`, await compresser(JSON.stringify({ session, fin, messages })));
  tete.archivee = true;  // si elle disparaît ensuite, c'est qu'on l'a supprimée : ne pas la recréer
}
const campagneActive = async () => JSON.parse(await shell.readFile(`${ACCUEIL}/donnees/actif.json`).catch(() => "{}")).campagne;
/** Après une réponse : la campagne active est celle qu'on joue (Hemji vient peut-être de la créer). */
async function archiver() {
  if (!conversation.length) return;
  try {
    await ecrireArchive(conversation, await campagneActive());
    garder();
  } catch { /* pas encore de campagne : la conversation reste dans ce navigateur */ }
}

/* Une conversation appartient à une campagne (conversation[0].campagne). Ouvrir une autre campagne la met de côté, puis
   la range avec la sienne : Hemji ne reçoit jamais les échanges d'une autre partie. */
const COTE = `${CLE}a-ranger.${stockage}`;
const lireCote = () => { try { return JSON.parse(localStorage[COTE] || "[]"); } catch { return []; } };
const oublierCote = session => { localStorage[COTE] = JSON.stringify(lireCote().filter(m => m[0].session !== session)); };
const campagneOuverte = () => {
  const id = location.hash.slice(1).split("/")[0];
  return /^[a-z0-9-]+$/.test(id) && !["active", "actif"].includes(id) ? id : "";
};
// Les conversations d'avant ce rattachement : la dernière campagne que leurs commandes ont touchée, ou "".
function campagneDevinee(messages) {
  const textes = messages.flatMap(m => (m.tool_calls || []).map(a => a.function.arguments || ""));
  for (const t of textes.reverse()) {
    const vues = [...t.matchAll(/\bpartie\.py\s+(?:campagne|reprendre)\s+["'\\]*([a-z0-9-]+)|\b(?:donnees|secrets)\/([a-z0-9-]+)\/([a-z0-9-]+)(?![a-z0-9.-])/g)]
      .map(([, id, un, deux]) => id || (/^(scenarios|pnj|portraits|lieux|documents)$/.test(deux) ? un : deux));
    if (vues.length) return vues.at(-1);
  }
  return "";
}
function rattacher(messages) {
  if (messages.length) messages[0].campagne ??= campagneDevinee(messages);
  return messages[0]?.campagne || "";
}
/** Met la conversation affichée de côté si la campagne ouverte n'est pas la sienne. Vrai si elle a changé. */
function accorder() {
  const id = campagneOuverte();
  if (!id || enCours || !conversation.length || rattacher(conversation) === id) return false;
  conversation[0].session ??= String(Date.now());
  const ancienne = conversation, cote = lireCote().filter(m => m[0].session !== ancienne[0].session);
  conversation = [];
  garder();
  try { localStorage[COTE] = JSON.stringify([...cote, ancienne]); }
  catch {
    conversation = ancienne;
    garder();
    statut("Plus de place dans ce navigateur pour mettre de côté l'autre conversation : supprime-en dans « Reprendre ».", true);
    return false;
  }
  rangerConversations();
  return true;
}
let rangement = Promise.resolve();
/** Range avec leur campagne les conversations mises de côté. Celles qui n'en ont pas restent dans ce navigateur. */
const rangerConversations = () => rangement = rangement.then(async () => {
  if (!pret) return;  // au chargement de la page : relancé dès que le shell démarre
  await pret;
  for (const messages of lireCote()) {
    const { campagne, session, archivee } = messages[0];
    if (!campagne) continue;
    try {
      const dossier = (await dossierCampagne(campagne)).replace("/donnees/", "/secrets/") + "/.conversations";
      const gardee = await shell.readFile(`${dossier}/${session}.b64`).then(decompresser).then(JSON.parse).catch(() => null);
      // Déjà rangée, ou supprimée depuis un autre appareil : rien à écrire.
      if (gardee ? gardee.messages.length < messages.length : !archivee) await ecrireArchive(messages, campagne, gardee?.fin || Number(session) || Date.now());
      await shell.flush();
      oublierCote(session);
    } catch { /* campagne supprimée ou partie injoignable : elle reste de côté */ }
  }
}).catch(() => {});

const enClair = messages => messages.filter(m => (m.role === "user" || m.role === "assistant") && m.content?.trim())
  .map(m => `${m.role === "user" ? "Joueur" : "Hemji"} : ${sansSuggestion(m.content)}`);
/** Une conversation neuve repart des fichiers ; la fin de la précédente évite un trou si des notes manquent. */
async function finPrecedente(campagne) {
  const avant = (await archives(campagne).catch(() => [])).find(a => a.derniere && a.session !== conversation[0].session
    && (rattacher(a.messages) || campagne) === campagne);  // jamais les échanges d'une autre partie, rangés ici par erreur autrefois
  const fin = avant && enClair(avant.messages).slice(-4).join("\n\n").slice(-4000);
  return fin ? "Nouvelle conversation dans une campagne en cours. Commence par « python3 outils/memoire.py reprise » : les fichiers font foi. " +
    `Voici, pour enchaîner sans trou, la fin de la conversation précédente (ne la récite pas) :\n\n${fin}` : "";
}
// Les conversations gardées de toutes les campagnes, la plus récente d'abord. `derniere` : la partie n'a pas avancé
// dans une autre depuis, même supprimée (.supprimee garde la date de la plus récente qu'on a effacée).
async function archives(seulement = "") {
  await pret;
  await rangement;
  const r = await executer(`for f in secrets/*/${seulement || "*"}/.conversations/*.b64; do [ -f "$f" ] && echo "$f"; done; true`);
  const effacees = new Map(), manifestes = new Map();
  const lues = await Promise.all(r.stdout.split("\n").filter(Boolean).map(async f => {
    try {
      const [, jeu, campagne] = f.split("/");
      const fiche = JSON.parse(await shell.readFile(`${ACCUEIL}/${f.split("/").slice(0, 3).join("/").replace("secrets", "donnees")}/campagne.json`));
      const dossier = `${ACCUEIL}/${f.slice(0, f.lastIndexOf("/"))}`;
      if (!effacees.has(campagne)) effacees.set(campagne, shell.readFile(`${dossier}/.supprimee`).then(Number, () => 0));
      await effacees.get(campagne);
      if (!manifestes.has(jeu)) manifestes.set(jeu, shell.readFile(`${ACCUEIL}/jeux/${jeu}/jeu.json`).then(JSON.parse).catch(() => ({})));
      const { nom, theme } = await manifestes.get(jeu);
      return { ...JSON.parse(await decompresser(await shell.readFile(`${ACCUEIL}/${f}`))), campagne, titre: fiche.titre, dossier, jeu: nom || jeu, theme };
    } catch { return null; }  // illisible : les autres restent proposées
  }));
  const triees = lues.filter(a => a?.messages?.length).sort((a, b) => b.fin - a.fin), vues = new Set();
  for (const a of triees) {
    a.derniere = !vues.has(a.campagne) && a.fin >= (await effacees.get(a.campagne) || 0);
    vues.add(a.campagne);
  }
  if (seulement) return triees;
  // Sans campagne, ou d'une campagne supprimée : dans ce navigateur seulement.
  return [...triees, ...lireCote().map(messages => ({ session: messages[0].session, fin: Number(messages[0].session) || 0, messages,
    campagne: "", titre: messages[0].titre || "Sans campagne", dossier: "", derniere: true }))];
}
async function supprimerArchive(a) {
  if (!a.dossier) return oublierCote(a.session);
  const marque = `${a.dossier}/.supprimee`;
  const fin = Math.max(a.fin, Number(await shell.readFile(marque).catch(() => 0)) || 0);
  await shell.writeFile(marque, String(fin));
  const r = await executer(`rm -f ${guillemets(`${a.dossier}/${a.session}.b64`)}`);
  if (r.exit_code) throw new Error(r.stderr.trim() || "suppression impossible");
  if (conversation[0]?.session === a.session) { conversation = []; garder(); }
}

let enCours = null;
let poids = 0;  // jetons lus par le modèle à sa dernière réponse
const LOURDE = 60000, ENCORE = 30000;  // abréger la conversation ; si c'est impossible, en proposer une nouvelle, puis le redire
const ECART_POINTS = 6, ECHANGES_REDITS = 3;  // messages du joueur entre deux points ; derniers échanges redonnés mot pour mot
const POINT = "Message du site, que le joueur ne voit pas. La conversation est longue : tes prochaines réponses partiront des fichiers de la partie, " +
  "des trois derniers échanges et de la note que tu écris maintenant. N'appelle aucun outil et ne raconte pas la suite. " +
  "Écris, en français et en 400 mots au plus, ce que les fichiers risquent de ne pas contenir :\n" +
  "- la scène en cours : où est chacun, ce qu'il tient, ce qu'il fait, ce qui vient de se passer ;\n" +
  "- ce que le PJ a dit, promis, demandé ou laissé en suspens, et ce que le joueur cherche à faire ;\n" +
  "- la voix et l'humeur des PNJ présents, les détails du décor déjà décrits ;\n" +
  "- ce que tu prévois pour la suite, marqué SECRET, comme tout ce que le PJ ignore ;\n" +
  "- ce que le joueur a demandé hors jeu sur ta façon de mener.\n" +
  "N'invente rien. Si tu n'es pas sûr d'un détail, dis-le ou laisse-le.";
/** Jetons lus à la dernière réponse, même après un rechargement de la page ; 0 si le dernier point date d'après. */
function poidsActuel() {
  const m = conversation.findLast(x => x.mesure || x.point)?.mesure;
  return m ? m.poids ?? Math.round(m.lus / m.appels) : 0;
}
/** Conversation trop longue : Hemji en écrit l'essentiel, et les anciens échanges ne lui sont plus envoyés. Le joueur garde tout. */
async function faireLePoint(consignes, signal) {
  const question = conversation.at(-1), tete = conversation[0];
  const depuis = conversation.slice(Math.max(0, conversation.findLastIndex(m => m.point)), -1);
  if (question.role !== "user" || question.point || !tete.campagne || poidsActuel() < LOURDE
    || depuis.filter(m => m.role === "user").length < ECART_POINTS) return;
  try {
    const fichiers = await executer("python3 -B outils/memoire.py point", { signal });
    if (fichiers.exit_code) throw new Error(fichiers.stderr.trim());
    // Même début que d'habitude : presque tout est déjà en cache.
    const r = await demanderIA({
      model: choixModele.value, max_tokens: 4096, tools: OUTILS, tool_choice: "none", reflexion: false,
      messages: [{ role: "system", content: consignes }, ...pourEnvoi([...conversation.slice(0, -1), { role: "user", content: POINT }], false)],
    }, signal, "Hemji fait le point et");
    const note = r.choices[0].message.content?.trim();
    if (!note || r.choices[0].finish_reason === "length") throw new Error("Point de situation vide ou coupé.");
    const joueur = conversation.slice(0, -1).flatMap((m, i) => m.role === "user" ? [i] : []);
    const derniers = enClair(conversation.slice(joueur.at(-ECHANGES_REDITS) ?? 0, -1).map(m => m.role === "assistant" ? pourModele(m) : m));
    for (const m of conversation) if (m.point) m.point = "ancien";  // seul le dernier sert
    question.point = [
      "La conversation était longue : le site en a retiré le début, que le joueur voit toujours. Voici de quoi continuer sans coupure. " +
        "Ne rouvre pas la séance, ne fais pas de « Précédemment », ne parle pas de ce point : enchaîne sur le message du joueur, plus bas. " +
        "En cas de désaccord, les fichiers l'emportent sur ta note.",
      `# Les fichiers de la partie\n\n${fichiers.stdout.trim()}`, `# Ta note\n\n${note}`,
      `# Les derniers échanges, mot pour mot\n\n${derniers.join("\n\n")}`].join("\n\n");
    delete tete.pointRate;
    montrerPoint(question.point);
    garder();
  } catch (e) {
    if (signal.aborted || e.panne) throw e;
    noterErreur("point", {}, e.message);
    tete.pointRate = true;  // on continue avec tout ; le joueur se verra proposer une nouvelle conversation
  }
}
/** Hemji doit encore répondre : panne, arrêt, ou page fermée pendant sa réponse. */
const sansReponse = () => conversation.length > 0 && !(conversation.at(-1).role === "assistant" && !conversation.at(-1).tool_calls);
/** Sous la conversation : pourquoi Hemji n'a pas répondu, et de quoi reprendre où il en était. */
function proposerReprise() {
  if (!sansReponse()) return;
  const panne = conversation.at(-1).panne;
  const reprendre = el("button", { type: "button" }, panne === "" ? "Reprendre" : "Réessayer");
  reprendre.onclick = () => envoyer(null);
  fil.append(el("div", { class: "avis", role: "alert" },
    el("p", {}, panne === "" ? "Réponse arrêtée." : "Hemji n'a pas pu finir sa réponse."),
    panne ? el("p", { class: "discret" }, panne) : null,
    panne === "" ? null : el("p", { class: "discret" }, "Ton message est gardé. Réessaie quand tu veux : Hemji reprendra où il en était."),
    el("div", { class: "actions" }, reprendre)));
}
function proposerNouvelle() {
  const tete = conversation[0];
  const poids = poidsActuel();
  if (!tete?.campagne || !tete.pointRate || poids < (tete.alerte || LOURDE)) return;
  tete.alerte = poids + ENCORE;
  garder();
  const neuve = el("button", { type: "button" }, "Nouvelle conversation"), tard = el("button", { type: "button" }, "Plus tard");
  const avis = el("div", { class: "avis" },
    el("p", {}, "Cette conversation devient longue : Hemji répond plus lentement et coûte plus cher."),
    el("p", { class: "discret" }, "Entre deux scènes, ouvres-en une nouvelle : la partie continue au même endroit."),
    el("div", { class: "actions" }, neuve, tard));
  neuve.onclick = () => nouvelle.click();
  tard.onclick = () => avis.remove();
  fil.append(avis);
}
/** Un appel d'outil sans réponse rendrait la conversation invalide pour le modèle. */
function completer(raison) {
  const faits = new Set(conversation.map(m => m.tool_call_id));
  for (const a of conversation.findLast(m => m.role === "assistant")?.tool_calls || []) {
    if (!faits.has(a.id)) conversation.push({ role: "tool", tool_call_id: a.id, content: raison });
  }
}
/** Envoie le message du joueur ; sans texte, reprend la réponse interrompue. */
async function envoyer(texte) {
  if (enCours) return;
  if (accorder() && texte === null) return afficherConversation();
  if (texte === null && !sansReponse()) return;
  fil.querySelectorAll(":scope > .avis").forEach(a => a.remove());
  retirerPropositions();
  statut("");
  enCours = new AbortController();
  mesure = { appels: 0, lus: 0, ecrits: 0 };
  poids = 0;
  garderEcran();
  basculer(true);
  const page = campagneOuverte();
  if (conversation.length) delete conversation.at(-1).panne;
  completer("Interrompu : la page a été fermée. Regarde ce qui a déjà été fait, puis relance si besoin.");
  if (texte !== null) conversation.push({ role: "user", content: texte });
  conversation[0].session ??= String(Date.now());
  const campagne = rattacher(conversation) || (conversation[0].campagne = page);
  suivre = true;
  if (texte !== null) montrer(conversation.at(-1));
  garder();
  let panne = null;
  try {
    await pret;
    const question = conversation.at(-1);
    // Une reprise garde le rappel déjà fait, et n'en refait pas au milieu d'une réponse.
    const neuf = question.role === "user" && !question.rappel;
    const action = neuf ? reconnaitre(question.content, enCours.signal) : "";  // pendant que le reste se prépare
    // Hemji joue la campagne « active » : que ce soit celle de cette conversation.
    if (campagne && await campagneActive() !== campagne) {
      const r = await executer(`python3 -B outils/partie.py reprendre ${guillemets(campagne)}`);
      if (r.exit_code) throw new Error(`Campagne non reprise : ${r.stderr.trim()}`);
    }
    await rafraichirNotes();
    await rafraichirCombat();
    const consignes = await shell.readFile(`${ACCUEIL}/.claude/agents/hemji.md`);
    const rappel = neuf ? await rappeler(question.content, await action, enCours.signal) : "";
    const rattrapage = conversation[0].depassee ? "La partie a continué dans une autre conversation depuis le message précédent : " +
      "ce que tu lis plus haut peut être dépassé. Lance d'abord « python3 outils/memoire.py reprise » : les fichiers font foi." : "";
    delete conversation[0].depassee;
    const suite = neuf && campagne && conversation.length === 1 ? await finPrecedente(campagne) : "";
    const tout = [rattrapage, suite, rappel].filter(Boolean).join("\n\n");
    if (tout) question.rappel = [question.rappel, tout].filter(Boolean).join("\n\n");
    if (tout) montrerRappel(tout);
    // Les jets déjà faits, pour n'animer et ne vérifier que ceux de ce tour.
    const avant = await suivreDes();
    jetsAvant = { campagne: avant?.id, cles: new Set(jetsDe(avant).map(j => j.cle)) };
    const derniere = await shell.readFile(`${ACCUEIL}/site/meneur-suggestion.md`).catch(() => "");
    const fin = [await cadreDuJeu(enCours.signal), derniere].filter(Boolean).join("\n\n---\n\n");
    const invite = await systeme(consignes, fin);
    await faireLePoint(invite, enCours.signal);
    const reponse = await boucle(invite, conversation, OUTILS, enCours.signal);
    if (!parleHorsJeu()) {
      const dites = suggestions(reponse), autres = dites.length > 1 ? [] : await suggerer(enCours.signal);
      if (autres.length) conversation.at(-1).propositions = autres;  // absentes du texte : gardées pour la réouverture
      proposer(autres.length ? autres : dites);
    }
  } catch (e) {
    panne = enCours.signal.aborted ? "" : e.message;
  } finally {
    completer(panne ? "Interrompu par une panne. Regarde ce qui a déjà été fait, puis relance si besoin." : "Interrompu par le joueur.");
    if (panne !== null && sansReponse()) conversation.at(-1).panne = panne;
    if (mesure.appels) { conversation.at(-1).mesure = { ...mesure, ...(poids ? { poids } : {}) }; montrerMesure(mesure); }
    // Hemji a ouvert une autre campagne : elle commence ici, sans les échanges de la précédente (archivés avec elle).
    const jouee = await campagneActive().catch(() => "");
    const separer = Boolean(campagne && jouee && jouee !== campagne);
    if (separer) {
      conversation = conversation.slice(conversation.findLastIndex(m => m.role === "user"));
      delete conversation[0].point;
      conversation[0].session = String(Date.now());
    }
    garder();
    await garderErreurs(jouee);
    await archiver();
    enCours = null;
    rendreEcran();
    basculer(false);
    if (separer && page && campagneOuverte() === page) location.hash = jouee;
    if (accorder() || separer) afficherConversation();
    else if (sansReponse()) proposerReprise();
    else proposerNouvelle();
    chargerGlossaire();  // nouveaux PNJ, lieux ou compétences de ce tour
  }
}

/* ---------- Panneau ---------- */
function el(balise, attributs = {}, ...enfants) {
  const e = document.createElement(balise);
  for (const [k, v] of Object.entries(attributs)) if (v != null) e.setAttribute(k, v);
  e.append(...enfants.filter(x => x != null));
  return e;
}

// Une réplique commence par un tiret long. Entre guillemets, c'est une parole si une phrase y finit ou si deux-points
// l'annoncent : ni une enseigne (« Au Cheval blanc »), ni un mot cité.
const REPLIQUE = /^\s*[—–]\s*\S/;
// « — [Frère Anselme] Entrez. » : qui parle, d'après meneur.md. La marque ne s'affiche pas ; elle donne le portrait.
const LOCUTEUR = /^\s*(?:[—–]\s*\**\[([^\]\n]{1,60})\](?!\()\**\s*:?\s*|\**\[([^\]\n]{1,60})\]\**\s*:?\s*[—–]\s*)/;
const estParole = (cite, avant) => /[.!?…]/.test(cite) || /:\s*$/.test(avant);
// Markdown réduit : gras, italique, code, citations et listes. Tout passe par textContent.
function enLigne(texte) {
  const morceaux = [];
  const motif = /(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`|«[^«»]+»)/g;
  let fin = 0;
  for (const m of texte.matchAll(motif)) {
    morceaux.push(texte.slice(fin, m.index));
    const t = m[0];
    if (t.startsWith("«")) {
      const contenu = ["«", ...enLigne(t.slice(1, -1)), "»"];
      if (estParole(t, texte.slice(0, m.index))) morceaux.push(el("span", { class: "parole" }, ...contenu));
      else morceaux.push(...contenu);
    } else morceaux.push(t.startsWith("**") ? el("strong", {}, t.slice(2, -2)) : t.startsWith("`") ? el("code", {}, t.slice(1, -1)) : el("em", {}, t.slice(1, -1)));
    fin = m.index + t.length;
  }
  morceaux.push(texte.slice(fin));
  return morceaux;
}
// Hors jeu, selon les consignes de Hemji : entre parenthèses, en italique, ou annoncé « Hors jeu : ».
// La première parenthèse ferme-t-elle à la toute fin ? « (a) et (b) » : non.
function entoure(t) {
  let profondeur = 0;
  for (let i = 0; i < t.length; i++) {
    if (t[i] === "(") profondeur++;
    else if (t[i] === ")" && --profondeur === 0 && i < t.length - 1) return false;
  }
  return profondeur === 0;
}
function horsJeu(paragraphe) {
  let t = paragraphe.trim(), vu = false;
  const italique = /^\*([^*]+)\*$/.exec(t) || /^_([^_]+)_$/.exec(t);
  if (italique) { t = italique[1].trim(); vu = true; }
  if (t.startsWith("(") && t.endsWith(")") && entoure(t)) { t = t.slice(1, -1).trim(); vu = true; }
  const annonce = /^(?:\*\*)?hors[- ]jeu(?:\*\*)?\s*[:,—–-]\s*/i.exec(t);
  if (annonce) { t = t.slice(annonce[0].length); vu = true; }
  return vu ? t : null;
}

// Résultat d'un jet : « > **Jet** : … », ou une ligne qui en a l'air si Hemji a oublié la citation : des dés avec
// leur résultat (« D666 = 623 », « 1d20+5 = 19 ») et une issue. Une réplique n'en est jamais une.
const DES_LANCES = /(?<![\p{L}\d])\d*d\d{1,3}(?:\s*[+−–-]\s*\d+)*(?:\s*\([^)]*\))?\s*(?:=|:|→)\s*[[(]?\d/iu;
const ISSUE = /réussi|raté|échec|échou|succès|manqué|critique|emporte|touché|seuil|contre|\bMR\b|\bDD\b/i;
const estJet = l => {
  const t = l.replace(/\*/g, "").trim();
  return t.length <= 400 && !/^[—–«-]/.test(t) && DES_LANCES.test(t) && ISSUE.test(t);
};

// Titres du récit, selon meneur.md : « # Titre » ouvre une aventure, « ## Chapitre 2 : Titre » un chapitre,
// « ### … » une scène ; « *** » marque une pause. Ils deviennent des séparations.
function separation(niveau, titre) {
  titre = titre.replace(/^[*_]+|[*_]+$/g, "").trim();
  if (niveau === 1) return el("div", { class: "separation debut-aventure", role: "separator" }, el("span", { class: "etiquette" }, "Une aventure commence"), el("h2", {}, titre));
  if (niveau === 2) {
    const m = /^((?:chapitre|prologue|épilogue|epilogue|interlude)\b[^:—–-]*?)\s*[:—–-]\s*(.+)$/i.exec(titre);
    return el("div", { class: "separation debut-chapitre", role: "separator" },
      el("span", { class: "etiquette" }, m ? m[1] : "Chapitre"), el("h3", {}, m ? m[2] : titre));
  }
  return el("h4", { class: "titre-scene" }, titre);
}
const PAUSE = /^\s*(?:\*\s*\*\s*\*|-{3,}|_{3,}|⁂|❧)\s*$/;

function rendre(texte) {
  const bloc = el("div", { class: "texte" });
  for (const paragraphe of texte.trim().split(/\n\s*\n/)) {
    if (PAUSE.test(paragraphe)) { bloc.append(el("div", { class: "pause", role: "separator" }, el("span"), el("span"), el("span"))); continue; }
    let lignes = paragraphe.split("\n");
    const titre = /^(#{1,3})\s+(.+)$/.exec(lignes[0]);
    if (titre) {
      bloc.append(separation(titre[1].length, titre[2]));
      lignes = lignes.slice(1);
      if (!lignes.some(l => l.trim())) continue;
    }
    if (lignes.every(l => l.startsWith(">"))) {
      let cite = lignes.map(l => l.replace(/^>\s?/, "")).join(" ");
      const genre = /^\s*\*\*(R[èe]gle|Jet)(?:\s*:\s*\*\*|\*\*\s*:)\s*/i.exec(cite);
      if (genre) cite = cite.slice(genre[0].length);
      const classe = genre ? (/^j/i.test(genre[1]) ? "jet" : "regle") : estJet(cite) ? "jet" : null;
      bloc.append(el("blockquote", { class: classe }, ...enLigne(cite)));
      continue;
    }
    const hj = horsJeu(lignes.join("\n"));
    if (hj !== null) {
      const boite = el("div", { class: "hors-jeu" });
      lignesVers(boite, hj.split("\n"));
      bloc.append(boite);
      continue;
    }
    // Les jets en tête du paragraphe, puis le récit qui suit.
    while (lignes.length && estJet(lignes[0])) bloc.append(el("blockquote", { class: "jet" }, ...enLigne(lignes.shift())));
    if (lignes.length) lignesVers(bloc, lignes);
  }
  return bloc;
}

// Lignes de texte et listes (« - », « * », « 1. ») peuvent alterner dans un même paragraphe.
function lignesVers(bloc, lignes) {
    let p = null, liste = null;
    for (const l of lignes) {
      const puce = /^\s*(?:[-*]|\d+[.)])\s+(.*)$/.exec(l);
      if (puce) {
        if (!liste) bloc.append(liste = el(/^\s*\d/.test(l) ? "ol" : "ul"));
        liste.append(el("li", {}, ...enLigne(puce[1])));
        p = null;
      } else {
        const marque = LOCUTEUR.exec(l), replique = marque || REPLIQUE.test(l);
        // Chaque réplique a son paragraphe, même si une seule ligne la sépare du récit.
        if (p && !replique && !p.matches(".replique")) p.append(el("br"));
        else bloc.append(p = el("p", { class: replique ? "replique" : null, "data-locuteur": marque && (marque[1] || marque[2]) }));
        p.append(...enLigne(marque ? `— ${l.slice(marque[0].length)}` : l));
        liste = null;
      }
    }
}

/* ---------- Ce que le joueur sait, au survol ---------- */
// Tiré de la campagne active telle que la page la montre (jamais de secrets) : personnages, lieux, documents,
// compétences, dons et capacités du PJ. Les noms en gras, et certains termes du texte, deviennent survolables.
let glossaire = new Map();   // nom normalisé -> fiche
let personnes = [];          // {nom, cle, mots, image} du PJ et des PNJ rencontrés
let motifTermes = null;      // termes reconnus aussi hors du gras
const normaliser = t => t.normalize("NFC").toLowerCase().replace(/[«»"“”*_]/g, "").replace(/\s+/g, " ").trim();
const PETITS_MOTS = new Set(["de", "du", "des", "la", "le", "les", "l", "d", "et", "au", "aux", "sur", "en"]);
// Une valeur de fiche lisible : 5 → « +5 », { total: 5, rangs: 1 } → « +5 », null → rien.
function valeurLisible(v, avecSigne = true) {
  if (v == null || v === "") return null;
  if (typeof v === "number") return avecSigne && v >= 0 ? `+${v}` : String(v);
  if (typeof v === "string") return v;
  if (typeof v === "object" && !Array.isArray(v)) {
    for (const k of ["total", "bonus", "valeur", "score", "niveau", "rang"]) if (v[k] != null) return valeurLisible(v[k], avecSigne);
    const morceaux = Object.entries(v).filter(([, x]) => x != null && typeof x !== "object").map(([k, x]) => `${k} ${x}`);
    return morceaux.length ? morceaux.join(", ") : null;
  }
  return null;
}

const motsDuNom = nom => normaliser(nom).split(/[\s'’-]+/).filter(m => m.length >= 2 && !PETITS_MOTS.has(m));
const seule = liste => (liste.length === 1 ? liste[0] : null);
// Dans le doute (deux « Bergeroux », un inconnu), personne : pas de bulle plutôt qu'un mauvais visage.
function personneNommee(nom) {
  const cle = normaliser(nom), mots = motsDuNom(nom);
  return seule(personnes.filter(p => p.cle === cle)) || (mots.length ? seule(personnes.filter(p => mots.every(m => p.mots.includes(m)))) : null);
}
// Sans marque : « …, dit Marta », le nom juste après le verbe.
const INCISE = /[,?!…]\s+(?:s['’])?(?:dit|répond|demande|ajoute|murmure|reprend|lance|souffle|grommelle|grogne|crie|chuchote|explique|déclare|marmonne|soupire|exclame|insiste|conclut|fait|continue|poursuit|rétorque|réplique|gronde|annonce|avoue|bredouille)\s+([^,.;:!?…]+)/iu;
function parleurDevine(texte) {
  const suite = INCISE.exec(texte)?.[1];
  if (!suite) return null;
  const mots = normaliser(suite).split(/\s+/);
  for (let n = Math.min(4, mots.length); n > 0; n--) {
    const p = personneNommee(mots.slice(0, n).join(" "));
    if (p) return p;
  }
  return null;
}
// Le portrait de qui parle, devant sa première réplique d'affilée. Refait quand un PNJ vient d'être rencontré.
function placerVisages(racine) {
  for (const p of racine.querySelectorAll(".replique")) {
    p.querySelector(".visage")?.remove();
    const qui = p.dataset.locuteur ? personneNommee(p.dataset.locuteur) : parleurDevine(p.textContent);
    const visible = qui?.image ? qui.cle : "";
    p.classList.toggle("avec-visage", Boolean(visible));
    p.dataset.visage = visible;
    const avant = p.previousElementSibling;
    if (!visible || (avant?.matches(".replique") && avant.dataset.visage === visible)) continue;
    const image = el("img", { src: qui.image, alt: "" });
    const visage = el("span", { class: "visage", role: "img", "aria-label": glossaire.get(qui.cle)?.titre }, image);
    image.onerror = () => { visage.remove(); p.classList.remove("avec-visage"); };
    marquer(visage, qui.cle);
    p.prepend(visage);
  }
}

async function chargerGlossaire() {
  let c;
  try {
    const r = await window.fetch("/api/campagnes/active");
    if (!r.ok) return;
    c = await r.json();
  } catch { return; }
  const g = new Map(), termes = [];
  const ajouter = (nom, fiche, { alias = false, texte = false } = {}) => {
    if (!nom || typeof nom !== "string") return;
    const n = normaliser(nom);
    if (!n) return;
    if (!g.has(n)) g.set(n, fiche);
    if (texte && n.length >= 4) termes.push(nom.trim());
    if (!alias) return;
    for (const surnom of nom.match(/«\s*[^»]+?\s*»/g) || []) if (!g.has(normaliser(surnom))) g.set(normaliser(surnom), fiche);
    for (const mot of nom.replace(/«[^»]*»/g, " ").split(/[\s'’-]+/)) {
      const a = normaliser(mot);
      if (a.length >= 3 && !PETITS_MOTS.has(a) && !g.has(a)) g.set(a, fiche);
    }
  };
  const pj = c.personnage;
  const personne = (f, type) => ({
    type, titre: f.nom, image: f.portrait,
    sous: [f.race || f.espece, f.classe, f.niveau && `niveau ${f.niveau}`].filter(Boolean).join(", "),
    texte: f.description, note: f.relation || (f.statut && f.statut !== "vivant" ? f.statut : null),
  });
  if (pj) ajouter(pj.nom, personne(pj, "Ton personnage"), { alias: true, texte: true });
  for (const f of c.pnj || []) ajouter(f.nom, personne(f, "Personnage"), { alias: true, texte: true });
  for (const l of c.lieux || []) ajouter(l.nom, { type: "Lieu", titre: l.nom, texte: l.description, image: l.image }, { alias: true, texte: true });
  for (const d of c.documents || []) ajouter(d.titre, { type: "Document", titre: d.titre, texte: d.provenance }, { texte: true });
  if (pj) {
    const de = pj.nom?.split(" ")[0];
    const scores = x => (x && typeof x === "object" && !Array.isArray(x) ? Object.entries(x) : []);
    for (const [nom, v] of scores(pj.competences)) {
      const t = valeurLisible(v);
      if (t) ajouter(nom, { type: "Compétence", titre: nom, texte: `${de} : ${t}` }, { texte: true });
    }
    for (const [nom, v] of scores(pj.caracs)) {
      const t = valeurLisible(v, false);
      if (t) ajouter(nom, { type: "Caractéristique", titre: nom, texte: `${de} : ${t}` });
    }
    // « Robustesse (+3 pv) », « Domaine de l'Artisanat : réparation… » : le nom, puis le détail.
    for (const [type, liste] of [["Don", pj.dons], ["Capacité", pj.capacites]]) {
      for (const x of Array.isArray(liste) ? liste : []) {
        const brut = typeof x === "string" ? x : x?.nom;
        const m = /^(.+?)(?:\s*\((.+)\)|\s*:\s*(.+))?$/.exec(brut || "");
        if (m) ajouter(m[1], { type, titre: m[1], texte: m[2] || m[3] || x?.description }, { texte: true });
      }
    }
    for (const x of Array.isArray(pj.sorts) ? pj.sorts : [])
      if (x?.nom) ajouter(x.nom, { type: "Sort", titre: x.nom, sous: x.niveau != null ? `niveau ${x.niveau}` : null, texte: x.notes });
  }
  glossaire = g;
  personnes = [pj, ...(c.pnj || [])].filter(f => f?.nom).map(f => ({ cle: normaliser(f.nom), mots: motsDuNom(f.nom), image: f.portrait }));
  const echapper = t => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const tries = [...new Set(termes)].sort((a, b) => b.length - a.length).map(echapper);
  motifTermes = tries.length ? new RegExp(`(?<![\\p{L}\\p{N}])(?:${tries.join("|")})(?![\\p{L}\\p{N}])`, "giu") : null;
  fil.querySelectorAll(".hemji .texte").forEach(annoter);
}

function marquer(e, cle) {
  e.classList.add("info");
  e.dataset.cle = cle;
  e.tabIndex = 0;
}
function annoter(racine) {
  if (!glossaire.size) return;
  placerVisages(racine);
  for (const s of racine.querySelectorAll("strong:not(.info)")) {
    const cle = normaliser(s.textContent);
    if (glossaire.has(cle)) marquer(s, cle);
  }
  if (!motifTermes) return;
  const marcheur = document.createTreeWalker(racine, NodeFilter.SHOW_TEXT, {
    acceptNode: n => (n.parentElement.closest(".info, code") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
  });
  const noeuds = [];
  while (marcheur.nextNode()) noeuds.push(marcheur.currentNode);
  for (const n of noeuds) {
    const t = n.data, morceaux = [];
    let fin = 0;
    for (const m of t.matchAll(motifTermes)) {
      const cle = normaliser(m[0]);
      if (!glossaire.has(cle)) continue;
      const span = el("span", {}, m[0]);
      marquer(span, cle);
      morceaux.push(t.slice(fin, m.index), span);
      fin = m.index + m[0].length;
    }
    if (morceaux.length) n.replaceWith(...morceaux, t.slice(fin));
  }
}

const bulle = el("div", { id: "infobulle", role: "tooltip", hidden: "" });
document.body.append(bulle);
function montrerBulle(cible) {
  const f = glossaire.get(cible.dataset.cle);
  if (!f) return;
  const ok = x => x != null && x !== "" && !/^(null|undefined)$/.test(String(x).trim());
  bulle.replaceChildren(...[
    ok(f.image) ? el("img", { src: f.image, alt: "" }) : null,
    el("p", { class: "type" }, f.type),
    el("p", { class: "titre" }, f.titre),
    ok(f.sous) ? el("p", { class: "sous" }, String(f.sous)) : null,
    ok(f.texte) ? el("p", {}, String(f.texte)) : null,
    ok(f.note) ? el("p", { class: "note" }, String(f.note)) : null].filter(Boolean));
  bulle.hidden = false;
  const r = cible.getBoundingClientRect(), b = bulle.getBoundingClientRect();
  const gauche = Math.min(Math.max(8, r.left), window.innerWidth - b.width - 8);
  const haut = r.bottom + 6 + b.height > window.innerHeight ? r.top - b.height - 6 : r.bottom + 6;
  bulle.style.left = `${gauche}px`;
  bulle.style.top = `${Math.max(8, haut)}px`;
}
const cacherBulle = () => { bulle.hidden = true; };

const panneau = el("aside", { id: "meneur", "aria-label": "Conversation avec Hemji" });
const fil = el("div", { class: "fil", "aria-live": "polite" });
const ligneStatut = el("p", { class: "statut", role: "status", hidden: "" });
const choixModele = el("select", { "aria-label": "Modèle" });
const choixStockage = el("select", { "aria-label": "Où garder les parties" },
  ...Object.entries(STOCKAGES).map(([k, v]) => el("option", { value: k, ...(k === stockage ? { selected: "" } : {}) }, v)));
const saisie = el("textarea", { rows: "3", enterkeyhint: "send", placeholder: "Parle à Hemji… (Entrée pour envoyer, Maj+Entrée pour aller à la ligne)" });
const bouton = el("button", { type: "submit" }, "Envoyer");
// Le clavier d'un téléphone ne s'ouvre que si le joueur touche lui-même la zone de saisie : le code ne lui donne le
// focus qu'avec une souris, donc un vrai clavier.
const souris = matchMedia("(hover: hover) and (pointer: fine)");
const donnerFocus = () => { if (souris.matches) saisie.focus(); };
const nouvelle = el("button", { type: "button", title: "Nouvelle conversation (la partie reste dans ses fichiers)" }, "Nouvelle");
const historique = el("button", { type: "button", title: "Reprendre une conversation précédente" }, "Reprendre");
// Réglages rares dans un menu, pour garder l'en-tête sur une ligne.
const caseCoulisses = el("input", { type: "checkbox" });
const reglageCoulisses = el("label", { class: "bascule-coulisses", title: "Ajouter les commandes de Hemji et leurs sorties aux boîtes « En coulisses », et sous chaque réponse ce qu'elle a consommé" }, caseCoulisses, " Coulisses");
const caseAction = el("input", { type: "checkbox" });
const reglageAction = el("label", { class: "bascule-coulisses", title: "Avant chaque réponse, le modèle dit d'un mot ce que tente ton personnage, et Hemji reçoit la règle et le score utiles. Un petit appel de plus par message, 3 secondes au plus. Décoché : seuls les mots-clés comptent." },
  caseAction, " Reconnaître l'action du joueur (expérimental)");
const voirErreurs = el("button", { type: "button", title: "Commandes ratées et pannes de l'IA dans cette campagne, sans rien dévoiler de l'histoire" }, "Journal des erreurs");
const reglages = el("details", { class: "reglages" },
  el("summary", { title: "Réglages", "aria-label": "Réglages" }, "⚙"),
  el("div", { class: "menu" },
    el("label", {}, "Parties gardées", choixStockage),
    reglageCoulisses, reglageAction, voirErreurs));
document.addEventListener("click", e => { if (!reglages.contains(e.target)) reglages.open = false; });
const fermer = el("button", { type: "button", class: "fermer", "aria-label": "Fermer la conversation" }, "×");
const activite = el("p", { class: "activite", role: "status", hidden: "" });
// Parler hors jeu sans l'écrire : tant que l'interrupteur est allumé, chaque message part précédé de « Hors jeu : ».
const boutonHorsJeu = el("button", { type: "button", class: "bascule-hors-jeu", role: "switch", "aria-checked": "false",
  "aria-label": "Parler hors jeu", title: "Parler hors jeu : à Hemji, pas dans l'histoire" }, "Hors jeu");
const parleHorsJeu = () => boutonHorsJeu.getAttribute("aria-checked") === "true";
const enHorsJeu = t => horsJeu(t) !== null ? t : `Hors jeu : ${t.replace(/\n\s*\n/g, "\n")}`;  // un seul encadré
const formulaire = el("form", {}, saisie, el("div", { class: "actions" }, choixModele, boutonHorsJeu, bouton));
panneau.append(
  el("header", {}, el("strong", {}, "Hemji"), historique, nouvelle, reglages, fermer),
  ligneStatut, fil, activite, formulaire);
document.body.append(panneau);

// Téléphone : la conversation est une page du site (voir telephone() dans app.js). Une ligne pour écrire, le reste au menu.
const petit = matchMedia("(max-width: 900px)");
const LONG = saisie.placeholder;
function placer() {
  const menu = reglages.querySelector(".menu");
  if (petit.matches) {
    menu.prepend(nouvelle, historique, choixModele);
    formulaire.prepend(reglages);
  } else {
    panneau.querySelector("header strong").after(historique, nouvelle, reglages);
    boutonHorsJeu.before(choixModele);
  }
  saisie.rows = petit.matches ? 1 : 3;
  nouvelle.textContent = petit.matches ? "Nouvelle conversation" : "Nouvelle";
  historique.textContent = petit.matches ? "Reprendre une conversation" : "Reprendre";
  boutonHorsJeu.textContent = petit.matches ? "HJ" : "Hors jeu";
  inviter();
}
function inviter() {
  saisie.placeholder = parleHorsJeu() ? (petit.matches ? "Hors jeu…" : "Hors jeu : une question, une règle, un souhait pour la partie…")
    : petit.matches ? "Que fais-tu ?" : LONG;
}
boutonHorsJeu.onclick = () => {
  const actif = !parleHorsJeu();
  boutonHorsJeu.setAttribute("aria-checked", String(actif));
  formulaire.classList.toggle("hors-jeu-actif", actif);
  inviter();
  donnerFocus();
};
petit.addEventListener("change", placer);
placer();
// Défilement : le fil suit les derniers messages, sauf si le joueur remonte lire ; il reprend en bas.
let suivre = true;
function enBas() { fil.scrollTop = fil.scrollHeight; }
// Hauteur vraiment visible : le clavier d'un iPhone recouvre la page sans la réduire.
let pleine = 0, largeurVue = 0;
function mesurer() {
  const v = window.visualViewport;
  if (!v || v.scale > 1.01) return;   // page agrandie avec les doigts
  if (v.width !== largeurVue) { largeurVue = v.width; pleine = 0; }
  pleine = Math.max(pleine, v.height);
  document.documentElement.style.setProperty("--hauteur", `${Math.round(v.height)}px`);
  document.body.classList.toggle("clavier", document.activeElement === saisie && v.height < pleine - 120);
  if (petit.matches && v.offsetTop) scrollTo(0, 0);
  if (petit.matches && suivre) enBas();   // la dernière réponse reste au-dessus du clavier
}
window.visualViewport?.addEventListener("resize", mesurer);
window.visualViewport?.addEventListener("scroll", mesurer);
saisie.addEventListener("focus", mesurer);
saisie.addEventListener("blur", mesurer);
mesurer();

// Largeur du panneau : la poignée du bord gauche se glisse, ou se règle aux flèches du clavier.
const LARGEUR = { min: 320, defaut: 480 };
const largeurMax = () => Math.max(LARGEUR.min, Math.round(window.innerWidth * 0.8));
const poignee = el("div", { class: "poignee", role: "separator", tabindex: "0", "aria-orientation": "vertical",
  "aria-label": "Largeur de la conversation", title: "Glisser pour changer la largeur (double-clic : largeur par défaut)" });
panneau.prepend(poignee);
function regler(largeur, garderLa = true) {
  const l = Math.round(Math.min(largeurMax(), Math.max(LARGEUR.min, largeur)));
  document.documentElement.style.setProperty("--largeur-meneur", `${l}px`);
  poignee.setAttribute("aria-valuenow", String(l));
  poignee.setAttribute("aria-valuemin", String(LARGEUR.min));
  poignee.setAttribute("aria-valuemax", String(largeurMax()));
  if (garderLa) localStorage[CLE + "largeur"] = String(l);
}
regler(Number(localStorage[CLE + "largeur"]) || LARGEUR.defaut, false);
poignee.onpointerdown = e => {
  e.preventDefault();
  poignee.setPointerCapture(e.pointerId);
  document.body.classList.add("redimension");
  poignee.onpointermove = m => regler(window.innerWidth - m.clientX);
  poignee.onpointerup = poignee.onpointercancel = () => {
    poignee.onpointermove = poignee.onpointerup = poignee.onpointercancel = null;
    document.body.classList.remove("redimension");
  };
};
poignee.ondblclick = () => regler(LARGEUR.defaut);
poignee.onkeydown = e => {
  const pas = e.shiftKey ? 80 : 20;
  const actuelle = panneau.getBoundingClientRect().width;
  if (e.key === "ArrowLeft") regler(actuelle + pas);
  else if (e.key === "ArrowRight") regler(actuelle - pas);
  else return;
  e.preventDefault();
};
window.addEventListener("resize", () => regler(Number(localStorage[CLE + "largeur"]) || LARGEUR.defaut, false));

const ouvrir = el("button", { type: "button", id: "ouvrir-meneur", "aria-controls": "meneur" }, "Hemji");
document.querySelector("header")?.append(ouvrir);
fil.addEventListener("scroll", () => { suivre = fil.scrollHeight - fil.scrollTop - fil.clientHeight < 60; });
new MutationObserver(() => { if (suivre) enBas(); }).observe(fil, { childList: true, subtree: true, characterData: true });
new ResizeObserver(() => { if (suivre) enBas(); }).observe(fil);
// Le panneau masque ou montre des éléments (Coulisses, ligne d'activité) : rester en bas.
new MutationObserver(() => { if (suivre) requestAnimationFrame(enBas); })
  .observe(panneau, { attributes: true, attributeFilter: ["class"] });

function afficherPanneau(ouvert) {
  document.body.classList.toggle("meneur-ouvert", ouvert);
  ouvrir.setAttribute("aria-expanded", String(ouvert));
  localStorage[CLE + "ouvert"] = ouvert ? "1" : "";
  if (ouvert) { enBas(); donnerFocus(); }
}
// La page défile dans <body> quand le panneau est ouvert : remonter aussi là à chaque changement de vue.
addEventListener("hashchange", () => document.body.scrollTo(0, 0));
// Revenir de la conversation à la scène quand aucune IA n'est configurée : toucher « Jouer ».
document.getElementById("bas")?.addEventListener("click", e => {
  if (e.target.closest("a") && localStorage[CLE + "sans-ia"] === "1" && !conversation.length) document.body.classList.add("sans-ia");
});
ouvrir.onclick = () => {
  if (petit.matches) document.body.classList.remove("sans-ia");
  else afficherPanneau(!document.body.classList.contains("meneur-ouvert"));
};
fermer.onclick = () => afficherPanneau(false);
afficherPanneau(localStorage[CLE + "ouvert"] !== "");

function statut(texte, erreur = false) {
  ligneStatut.textContent = texte;
  ligneStatut.hidden = !texte;
  ligneStatut.classList.toggle("erreur", erreur);
}

// Ce que fait Hemji, puis où il en est de sa réponse : une mise en place demande des dizaines d'étapes.
let etapes = 0, debut = 0, horloge = null;
const avancee = el("span", { class: "avancee", "aria-hidden": "true" });  // sans quoi le lecteur d'écran lirait chaque seconde
function compter() {
  const s = Math.round((Date.now() - debut) / 1000);
  avancee.textContent = s < 10 ? "" : `étape ${etapes}, ${s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, "0")}`}`;
}
function indiquer(texte) {
  activite.replaceChildren(texte, avancee);
  activite.hidden = !texte;
}

function basculer(occupe) {
  clearInterval(horloge);
  if (occupe) { etapes = 0; debut = Date.now(); compter(); horloge = setInterval(compter, 1000); }
  if (!occupe) indiquer("");
  bouton.textContent = occupe ? "Arrêter" : "Envoyer";
  bouton.classList.toggle("arreter", occupe);
  panneau.classList.toggle("occupe", occupe);
  if (!occupe) donnerFocus();
}

fil.addEventListener("mouseover", e => { const c = e.target.closest?.(".info"); if (c) montrerBulle(c); });
fil.addEventListener("mouseout", e => { if (e.target.closest?.(".info")) cacherBulle(); });
fil.addEventListener("focusin", e => { const c = e.target.closest?.(".info"); if (c) montrerBulle(c); });
fil.addEventListener("focusout", cacherBulle);
fil.addEventListener("scroll", cacherBulle);

// Jets montrés dans le fil, sur téléphone. La sortie d'un outil peut contenir un jet caché : on n'affiche que ceux
// que le site a déjà rendus publics, reconnus à leur texte.
const attentes = [];   // {repere, sortie} de chaque lancer
const jetsPlaces = new Set();
function placerJets() {
  for (const { repere, sortie } of attentes) for (const j of window.jetsPublics || []) {
    if (jetsPlaces.has(j.cle) || !j.texte || !sortie.includes(j.texte)) continue;
    jetsPlaces.add(j.cle);
    repere.append(el("p", { class: `jet ${j.ton}` }, el("strong", {}, j.titre), j.issue ? ` ${j.signe || ""} ${j.issue}` : ""));
  }
}
addEventListener("hemji:jets", placerJets);
function oublierJets() { attentes.length = 0; jetsPlaces.clear(); }

const appels = new Map();  // id d'un appel d'outil -> son élément, pour y ajouter la sortie
// Ce que Hemji écrit en travaillant (avec ses appels d'outils) n'est pas le récit : une boîte repliée par tour,
// « En coulisses », le garde à part, toujours fermé au départ. Les commandes du shell y vont aussi, visibles avec le réglage « Coulisses ».
let coulisses = null;
const TITRE = /^#{1,3}\s/m;
function boiteCoulisses() {
  if (!coulisses) {
    coulisses = el("details", { class: "coulisses" }, el("summary", { title: "Le travail de Hemji : peut dévoiler l'intrigue" }, "En coulisses"));
    fil.append(coulisses);
  }
  return coulisses;
}
function ranger(element) {
  const boite = boiteCoulisses();
  boite.append(element);
  boite.querySelector("summary").dataset.n = boite.querySelectorAll(":scope > .note").length || "";
}
function montrerRappel(rappel) {
  ranger(el("details", { class: "outil rappel" }, el("summary", {}, el("b", {}, "rappel")), el("pre", {}, rappel)));
}
const montrerMesure = m => fil.append(el("p", { class: "mesure" }, decrireMesure(m)));
const montrerPoint = point => ranger(el("details", { class: "outil rappel" }, el("summary", {}, el("b", {}, "point"), " ",
  "conversation abrégée pour Hemji"), point === "ancien" ? "" : el("pre", {}, point)));
function montrer(message, profondeur = 0) {
  const classe = profondeur ? " sous" : "";
  if (message.role === "user") {
    coulisses = null;
    fil.append(el("div", { class: "joueur" + classe }, rendre(message.content)));
    if (message.rappel) montrerRappel(message.rappel);
    if (message.point) montrerPoint(message.point);
  } else if (message.role === "assistant") {
    const texte = profondeur ? message.content : sansSuggestion(message.content);
    const enTravail = profondeur || message.tool_calls?.length;
    if (texte?.trim()) {
      const rendu = rendre(texte);
      annoter(rendu);
      // Un titre d'aventure ou de chapitre ouvre le récit, même écrit avant un dernier appel d'outil.
      if (enTravail && !(TITRE.test(texte) && !profondeur)) ranger(el("div", { class: "note" + classe }, rendu));
      else { fil.append(el("div", { class: "hemji" + classe }, rendu)); coulisses = null; }
    } else if (!enTravail && coulisses) {
      // Réponse finale vide : le récit était dans la dernière note.
      const derniere = [...coulisses.querySelectorAll(":scope > .note:not(.sous)")].at(-1);
      if (derniere) { derniere.className = "hemji"; fil.append(derniere); coulisses = null; }
    }
    for (const a of message.tool_calls || []) {
      let args = {};
      try { args = JSON.parse(a.function.arguments || "{}"); } catch { /* affiché brut */ }
      const resume = args.script?.split("\n")[0] ?? args.chemin ?? args.nom ?? "";
      const details = el("details", { class: "outil" + classe },
        el("summary", {}, el("b", {}, a.function.name), " ", resume),
        el("pre", {}, args.script ?? args.contenu ?? args.consigne ?? a.function.arguments));
      appels.set(a.id, details);
      ranger(details);
    }
  } else if (message.role === "tool") {
    const details = appels.get(message.tool_call_id);
    if (details) {
      details.append(el("pre", { class: "sortie" }, message.content.slice(0, 6000)));
      if (/\b(?:des|combat)\.py\b/.test(details.textContent)) {
        const repere = el("div", { class: "jets-du-fil" });
        fil.append(repere);
        attentes.push({ repere, sortie: message.content });
        placerJets();
      }
      details.classList.toggle("echec", /^(code de sortie [1-9]|Erreur|Interrompu)/.test(message.content));
    }
  }
}

// Un personnage prêt à jouer, présenté avant d'être choisi. Valider envoie la demande à Hemji.
function presenterPretire(j, p, fermer) {
  const jouer = el("button", { type: "button", class: "jouer" }, `Jouer ${p.nom}`);
  jouer.onclick = () => {
    if (enCours) return;
    saisie.value = "";
    fil.replaceChildren();
    envoyer(`Je veux commencer une nouvelle partie de ${j.nom} avec ${p.nom}, le personnage prêt à jouer.`);
  };
  const autre = el("button", { type: "button" }, "Voir les autres");
  autre.onclick = fermer;
  return el("div", { class: "presentation", role: "group", "aria-label": p.nom, tabindex: "-1" },
    p.portrait ? el("img", { src: p.portrait, alt: "" }) : null,
    el("div", {}, el("h4", {}, p.nom), p.identite ? el("p", { class: "discret" }, p.identite) : null,
      p.description ? el("p", {}, p.description) : null),
    p.histoire ? el("details", {}, el("summary", {}, "Son histoire"),
      ...p.histoire.split(/\n{2,}/).map(t => el("p", {}, t))) : null,
    el("div", { class: "actions" }, jouer, autre));
}

/** Une liste qui se déplie, ouverte au départ. */
const depliant = (titre, liste) => el("details", { class: "depliant", open: "" }, el("summary", {}, el("h3", {}, titre)), liste);

/** Conversation vide sur la page d'une campagne : en ouvrir une neuve, ou en reprendre une. */
async function accueilCampagne(id) {
  const la = () => !conversation.length && !listeOuverte && campagneOuverte() === id;
  const neuve = el("button", { type: "button", class: "neuve" }, "Nouvelle conversation");
  neuve.onclick = () => { if (!enCours) { fil.replaceChildren(); envoyer("Je reprends la partie."); } };
  const titre = el("h3", {}, "Reprendre la partie"), attente = el("p", { class: "discret" }, "Recherche des conversations…");
  suivre = false;
  fil.replaceChildren(titre, neuve,
    el("p", { class: "discret" }, "Hemji repart du résumé, des notes et des faits de la campagne : c'est plus léger, et la partie ne change pas."), attente);
  fil.scrollTop = 0;
  try {
    await pret;
    const nom = JSON.parse(await shell.readFile(`${await dossierCampagne(id)}/campagne.json`)).titre;
    if (!la()) return;
    titre.textContent = nom;
    const cartes = (await archives(id)).map(carteArchive);
    if (!la()) return;
    if (cartes.length) attente.replaceWith(depliant("Ou reprendre une conversation", el("ul", { class: "conversations" }, ...cartes)));
    else attente.remove();
  } catch { attente.remove(); }
}
// Conversation vide : les conversations gardées, puis les jeux disponibles et leurs personnages prêts à jouer.
async function accueil() {
  if (campagneOuverte()) return accueilCampagne(campagneOuverte());
  const intro = el("p", { class: "discret" },
    "Dis bonjour à Hemji pour reprendre une partie, ou choisis un jeu pour en commencer une.");
  fil.replaceChildren(intro);
  let jeux = [];
  try { ({ jeux } = await json("/api/jeux")); } catch { return; }
  if (conversation.length || listeOuverte || campagneOuverte() || !jeux.length) return;
  const liste = el("div", { class: "jeux" });
  for (const j of jeux) {
    // Même « name » : ouvrir un jeu referme l'autre.
    const carte = teindreCadre(el("details", { class: "jeu", name: "jeux" }, el("summary", {}, el("h4", {}, j.nom)),
      j.description ? el("p", {}, j.description) : null), j.theme);
    const bouton = el("button", { type: "button", class: "jouer" }, `Jouer à ${j.nom}`);
    bouton.onclick = () => {
      if (enCours) return;
      fil.replaceChildren();
      envoyer(`Je veux commencer une nouvelle partie de ${j.nom}.`);
    };
    if (j.pretires.length) {
      const pretires = el("ul", { class: "pretires", "aria-label": "Personnages prêts à jouer" });
      for (const p of j.pretires) {
        const choix = el("button", { type: "button", "aria-expanded": "false" },
          p.portrait ? el("img", { src: p.portrait, alt: "", loading: "lazy" }) : null, el("span", {}, p.nom));
        choix.onclick = () => {
          const ouverte = carte.querySelector(".presentation"), dejaLa = choix.getAttribute("aria-expanded") === "true";
          ouverte?.remove();
          pretires.querySelectorAll("button").forEach(b => b.setAttribute("aria-expanded", "false"));
          if (dejaLa) return;
          choix.setAttribute("aria-expanded", "true");
          const vue = presenterPretire(j, p, () => { choix.click(); choix.focus(); });
          pretires.after(vue);
          vue.focus({ preventScroll: true });
          vue.scrollIntoView({ block: "nearest" });
        };
        pretires.append(el("li", {}, choix));
      }
      carte.append(el("p", { class: "discret" }, "Ou directement avec un personnage prêt à jouer :"), pretires);
    }
    carte.append(bouton);
    liste.append(carte);
  }
  suivre = false;  // la liste des jeux se lit depuis le haut
  fil.append(depliant("Commencer une partie", liste));
  fil.scrollTop = 0;
  const gardees = await listeArchives().catch(() => null);
  if (gardees && intro.isConnected) intro.replaceWith(depliant("Reprendre une conversation", gardees));
}

formulaire.onsubmit = e => {
  e.preventDefault();
  if (enCours) { enCours.abort(); return; }
  const texte = saisie.value.trim();
  if (!texte) return;
  saisie.value = "";
  if (listeOuverte) afficherConversation();
  if (!conversation.length) fil.replaceChildren();
  if (!souris.matches) saisie.blur();   // le clavier se range, pour lire la réponse
  suivre = true;
  envoyer(parleHorsJeu() ? enHorsJeu(texte) : texte);
};
saisie.onkeydown = e => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); formulaire.requestSubmit(); }
};
nouvelle.onclick = () => {
  if (enCours) return;
  reglages.open = false;
  conversation = [];
  garder();
  afficherConversation();
};

/* ---------- Reprendre une conversation ---------- */
let listeOuverte = false;
function afficherConversation() {
  listeOuverte = false;
  appels.clear();
  oublierJets();
  coulisses = null;
  suivre = true;
  if (!conversation.length) return accueil();
  toutMontrer();
  enBas();
}
function toutMontrer() {
  // Hors de la page d'une campagne, dire de quelle partie il s'agit.
  fil.replaceChildren(...(conversation[0].titre ? [el("p", { class: "discret" }, `Campagne : ${conversation[0].titre}`)] : []));
  conversation.forEach(m => { montrer(m); if (m.mesure) montrerMesure(m.mesure); });
  const dernier = conversation.at(-1);
  if (dernier.role === "assistant" && !dernier.tool_calls && !parleHorsJeu()) proposer(dernier.propositions || suggestions(dernier.content));
  if (!enCours) proposerReprise();
}
addEventListener("hashchange", () => {
  // Changer de campagne, ou en quitter une sans conversation : l'accueil n'est plus le même.
  const id = campagneOuverte(), change = id !== derniereOuverte;
  derniereOuverte = id;
  if (accorder() || (change && !conversation.length && !enCours && !listeOuverte)) afficherConversation();
});
let derniereOuverte = campagneOuverte();
async function reprendre(archive) {
  if (enCours) return;
  if (archive.campagne && archive.campagne !== await campagneActive()) {
    const r = await executer(`python3 -B outils/partie.py reprendre ${guillemets(archive.campagne)}`);
    if (r.exit_code) { statut(`Campagne non reprise : ${r.stderr.trim()}`, true); return; }
  }
  if (enCours) return;
  conversation = archive.messages;
  Object.assign(conversation[0], { campagne: archive.campagne, session: archive.session, ...(archive.campagne ? { titre: archive.titre, archivee: true } : {}) });
  if (campagneOuverte() !== archive.campagne) location.hash = archive.campagne;
  // Une autre conversation a fait avancer la partie depuis : Hemji relira la situation avant de répondre.
  if (!archive.derniere) conversation[0].depassee = true;
  garder();
  if (!archive.campagne) oublierCote(archive.session);  // redevenue la conversation en cours
  afficherConversation();
  chargerGlossaire();
  donnerFocus();
}
const DATE = new Intl.DateTimeFormat("fr", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const extrait = (t, n) => t.length > n ? `${t.slice(0, n).replace(/\s+\S*$/, "")}…` : t;
function carteArchive(a) {
  const affichee = a.session === conversation[0]?.session;
  const dits = a.messages.filter(m => m.role === "user");
  const chapitre = a.messages.flatMap(m => m.role === "assistant" ? [...(m.content || "").matchAll(/^##\s+(.+)$/gm)] : []).at(-1)?.[1];
  const bouton = el("button", { type: "button", class: "conversation" },
    el("strong", {}, a.jeu ? `${a.jeu} : ${a.titre}` : a.titre), affichee ? el("span", {}, "Conversation affichée") : null,
    el("span", { class: "discret" }, `${DATE.format(a.fin)}, ${dits.length} message${dits.length > 1 ? "s" : ""}`),
    chapitre ? el("span", {}, chapitre.replace(/[*_]/g, "")) : null,
    el("span", { class: "discret" }, `Ton dernier message : « ${extrait(dits.at(-1)?.content.replace(/\s+/g, " ") || "", 110)} »`));
  bouton.onclick = () => affichee ? afficherConversation() : reprendre(a);
  const oter = el("button", { type: "button", class: "oter", title: "Supprimer cette conversation",
    "aria-label": `Supprimer la conversation « ${a.titre} »${a.jeu ? ` (${a.jeu})` : ""}, ${DATE.format(a.fin)}` }, "Supprimer");
  const carte = teindreCadre(el("li", {}, bouton, oter), a.theme);
  oter.onclick = () => {
    const non = el("button", { type: "button" }, "Annuler"), oui = el("button", { type: "button", class: "danger" }, "Supprimer");
    const question = el("div", { class: "question", role: "group", "aria-label": "Confirmer la suppression" },
      el("p", {}, "Supprimer cette conversation pour de bon ? La partie, elle, ne change pas."), el("div", { class: "actions" }, oui, non));
    non.onclick = () => { question.replaceWith(oter); oter.focus(); };
    oui.onclick = async () => {
      if (enCours) return;
      oui.disabled = non.disabled = true;
      try {
        await supprimerArchive(a);
        statut("");
        const liste = carte.parentElement;
        carte.remove();
        // Dans la page « Reprendre » : le bouton de retour suit ce qui reste affichable.
        if (listeOuverte) await ouvrirListe(); else if (!liste.children.length) accueil();
      } catch (e) {
        statut(`Conversation non supprimée : ${e.message}`, true);
        oui.disabled = non.disabled = false;
      }
    };
    oter.replaceWith(question);
    non.focus();
  };
  return carte;
}
async function listeArchives() {
  const cartes = (await archives()).map(carteArchive);
  return cartes.length ? el("ul", { class: "conversations" }, ...cartes) : null;
}
historique.onclick = () => {
  if (enCours) return;
  if (listeOuverte) afficherConversation(); else ouvrirListe();
};
async function ouvrirListe() {
  listeOuverte = true;
  reglages.open = false;
  suivre = false;
  const retour = el("button", { type: "button" }, conversation.length ? "Revenir à la conversation" : "Retour");
  retour.onclick = afficherConversation;
  const attente = el("p", { class: "discret" }, "Recherche des conversations…");
  const titre = el("h3", {}, "Reprendre une conversation");
  fil.replaceChildren(titre, attente, retour);
  fil.scrollTop = 0;
  const liste = await listeArchives().catch(() => null);
  if (!listeOuverte || !attente.isConnected) return;
  if (liste) { titre.remove(); attente.replaceWith(depliant(titre.textContent, liste)); }
  else attente.replaceWith(el("p", { class: "discret" }, "Aucune conversation gardée. Elles le sont dès qu'une campagne est commencée."));
}
voirErreurs.onclick = async () => {
  if (enCours) return;
  listeOuverte = true;
  reglages.open = false;
  suivre = false;
  const retour = el("button", { type: "button" }, conversation.length ? "Revenir à la conversation" : "Retour");
  retour.onclick = afficherConversation;
  const attente = el("p", { class: "discret" }, "Lecture du journal…");
  fil.replaceChildren(el("h3", {}, "Journal des erreurs"), attente, retour);
  fil.scrollTop = 0;
  await pret;
  const campagne = campagneOuverte() || conversation[0]?.campagne || await campagneActive();
  const lignes = (campagne ? await lireErreurs(campagne).catch(() => []) : []).reverse()
    .flatMap(l => { try { return [JSON.parse(l)]; } catch { return []; } })
    .map(e => `${new Date(`${e.date}Z`).toLocaleString("fr-FR")}  ${e.outil}${e.commandes ? `, ${e.commandes.join(", ")}` : ""}\n  ${e.erreur}`);
  if (!attente.isConnected) return;
  if (lignes.length) attente.replaceWith(el("p", { class: "discret" }, "La plus récente d'abord."), el("pre", { class: "journal" }, lignes.join("\n")));
  else attente.textContent = "Aucune erreur notée pour cette campagne.";
};
choixStockage.onchange = () => {
  if (enCours) return;
  localStorage[CLE + "stockage"] = choixStockage.value;
  location.reload();
};
function montrerCommandes(oui) {
  caseCoulisses.checked = oui;
  panneau.classList.toggle("commandes", oui);
  localStorage[CLE + "coulisses"] = oui ? "1" : "";
}
caseAction.checked = localStorage[CLE + "action"] !== "0";
caseAction.onchange = () => { localStorage[CLE + "action"] = caseAction.checked ? "1" : "0"; };
caseCoulisses.onchange = () => montrerCommandes(caseCoulisses.checked);
montrerCommandes((localStorage[CLE + "coulisses"] ?? localStorage[CLE + "debug"]) === "1");  // « debug » : ancien nom
choixModele.onchange = () => { localStorage[CLE + "modele"] = choixModele.value; };

const ailleurs = accorder();  // le navigateur gardait la conversation d'une autre campagne
if (conversation.length) toutMontrer();

// Sans IA configurée, « Jouer » montre sur téléphone le plan ou la scène en entier (partie menée dans Claude Code).
function sansIA(oui) {
  document.body.classList.toggle("sans-ia", oui);
  localStorage[CLE + "sans-ia"] = oui ? "1" : "";
}
document.body.classList.toggle("sans-ia", localStorage[CLE + "sans-ia"] === "1" && !conversation.length);
json("/api/ia/modeles").then(({ modeles, defaut }) => {
  const garde = localStorage[CLE + "modele"];
  choixModele.replaceChildren(...modeles.map(m => el("option", { value: m }, m)));
  choixModele.value = modeles.includes(garde) ? garde : defaut;
  sansIA(false);
  // Une fois le shell prêt : son démarrage efface la ligne de statut, et l'erreur (clé d'IA absente) avec.
}).catch(e => {
  if (!conversation.length) sansIA(true);
  pret.then(() => statut(e.message, true), () => {});
});
pret = demarrer();
if (!conversation.length) accueil();
if (ailleurs || lireCote().length) rangerConversations();
chargerGlossaire();
// La même conversation a pu continuer sur un autre appareil : la version la plus longue l'emporte.
pret.then(async () => {
  if (!conversation.length || enCours) return;
  const campagne = rattacher(conversation);
  if (!campagne) return;
  const gardee = (await archives(campagne)).find(a => a.session === conversation[0]?.session);
  if (enCours || listeOuverte || !conversation.length) return;
  if (gardee && gardee.messages.length > conversation.length) {
    conversation = gardee.messages;
    garder();
    afficherConversation();
  } else if (!gardee && !conversation[0].archivee) {  // conversation d'avant cette sauvegarde
    await ecrireArchive(conversation, campagne, Number(conversation[0].session) || Date.now());
    garder();
  }
}).catch(() => {});
pret.catch(e => statut(`Le shell n'a pas démarré : ${e.message}`, true));
