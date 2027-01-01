// « Mon compte » : session, mot de passe, IA et Nextcloud du compte, et comptes pour les administrateurs.
// Rien ne s'affiche si le site n'a pas de comptes (site/comptes.py). Chargé avant le meneur.
(() => {
  // Session expirée ou fermée ailleurs : retour à la page de connexion.
  const fetchOriginal = window.fetch.bind(window);
  window.fetch = async (entree, init) => {
    const r = await fetchOriginal(entree, init);
    const url = new URL(typeof entree === "string" ? entree : entree.url, location.href);
    if (r.status === 401 && url.origin === location.origin && url.pathname.startsWith("/api/")
        && url.pathname !== "/api/connexion") location.replace("/");
    return r;
  };

  /** Les couleurs d'un jeu, dans un cadre seulement (listes de app.js et agent.js). Pas d'attribut style : la CSP le bloque.
      Un jeu clair sur une page sombre, ou l'inverse, jurerait : il n'y apporte que son accent, rapproché du texte pour rester lisible. */
  const estClair = couleur => {
    const [r, v, b] = (/^#([\da-f]{2})([\da-f]{2})([\da-f]{2})$/i.exec((couleur || "").trim()) || []).slice(1).map(x => parseInt(x, 16));
    return .3 * r + .59 * v + .11 * b > 128;
  };
  window.teindreCadre = (cadre, theme) => {
    if (!theme) return cadre;
    const page = getComputedStyle(document.documentElement), pose = (nom, valeur) => cadre.style.setProperty(`--${nom}`, valeur);
    if (estClair(theme.fond) === estClair(page.getPropertyValue("--fond"))) for (const [nom, couleur] of Object.entries(theme)) pose(nom, couleur);
    else pose("accent", `color-mix(in srgb, ${theme.accent} 60%, ${page.getPropertyValue("--texte")})`);
    pose("images", theme.noir_et_blanc ? "grayscale(1)" : "none");
    return cadre;
  };

  const el = (nom, attributs = {}, ...enfants) => {
    const e = document.createElement(nom);
    for (const [k, v] of Object.entries(attributs)) {
      if (v === false || v == null) continue;
      if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? "" : v);
    }
    e.append(...enfants.flat().filter(x => x != null));
    return e;
  };
  async function api(methode, chemin, corps) {
    const r = await fetchOriginal(chemin, corps === undefined ? { method: methode } : {
      method: methode, headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps),
    });
    const valeur = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(valeur.erreur || `Erreur ${r.status}.`);
    return valeur;
  }
  const champ = (etiquette, nom, attributs = {}) =>
    el("label", {}, etiquette, el("input", { name: nom, autocomplete: "off", spellcheck: "false", ...attributs }));
  const message = () => el("p", { class: "message", role: "status" });
  function dire(p, texte, erreur = false) {
    p.textContent = texte;
    p.classList.toggle("erreur", erreur);
  }
  // Envoie un formulaire, montre le résultat dans sa ligne de message.
  function soumettre(formulaire, action) {
    const ligne = formulaire.querySelector(".message");
    formulaire.addEventListener("submit", async e => {
      e.preventDefault();
      const bouton = formulaire.querySelector("button[type=submit]");
      bouton.disabled = true;
      try { dire(ligne, await action(formulaire) || "Enregistré."); } catch (x) { dire(ligne, x.message, true); }
      bouton.disabled = false;
    });
  }

  let moi = null;
  // La page « Mon compte » (#/compte), que app.js place dans le site : toujours le même élément, rempli à chaque visite.
  const page = el("div", { id: "compte" }, el("h1", {}, "Mon compte"));

  // Réglages : un secret déjà enregistré n'est jamais renvoyé ; champ vide = on le garde.
  function formulaireReglages(titre, explication, champs) {
    const f = el("form", { class: "bloc" }, el("h2", {}, titre), el("p", { class: "discret" }, explication));
    for (const [etiquette, nom, secret, aide] of champs) {
      const defini = moi.secrets_definis.includes(nom);
      f.append(champ(etiquette, nom, secret
        ? { type: "password", placeholder: defini ? "enregistré (laisser vide pour le garder)" : "", autocomplete: "new-password" }
        : { value: moi.reglages[nom] || "", placeholder: aide || "" }));
      if (secret && defini) {
        f.append(el("label", { class: "case" }, el("input", { type: "checkbox", name: `effacer_${nom}` }), " Effacer celui enregistré"));
      }
    }
    f.append(el("div", { class: "actions" }, el("button", { type: "submit" }, "Enregistrer")), message());
    soumettre(f, async form => {
      const corps = {};
      for (const [, nom, secret] of champs) {
        const v = form.elements[nom].value.trim();
        if (secret) {
          // Un nouveau secret tapé l'emporte ; la case ne sert qu'à effacer sans le remplacer.
          if (v) corps[nom] = v;
          else if (form.elements[`effacer_${nom}`]?.checked) corps[nom] = "";
        } else if (v !== (moi.reglages[nom] || "")) corps[nom] = v;
      }
      if (!Object.keys(corps).length) return "Rien n'a changé.";
      moi = { ...moi, ...(await api("PATCH", "/api/compte/reglages", corps)) };
      const neuf = formulaireReglages(titre, explication, champs);  // les secrets « enregistrés » ont pu changer
      f.replaceWith(neuf);
      dire(neuf.querySelector(".message"), "Enregistré. Recharge la page pour que Hemji en tienne compte.");
      neuf.querySelector("button[type=submit]").focus();
    });
    return f;
  }

  function formulaireMotDePasse() {
    const f = el("form", { class: "bloc" }, el("h2", {}, "Mot de passe"),
      champ("Mot de passe actuel", "actuel", { type: "password", autocomplete: "current-password", required: true }),
      champ("Nouveau (10 caractères au moins)", "nouveau", { type: "password", autocomplete: "new-password", minlength: "10", required: true }),
      champ("Encore", "encore", { type: "password", autocomplete: "new-password", required: true }),
      el("div", { class: "actions" }, el("button", { type: "submit" }, "Changer")), message());
    soumettre(f, async form => {
      if (form.nouveau.value !== form.encore.value) throw new Error("Les deux nouveaux mots de passe diffèrent.");
      await api("POST", "/api/compte/mot-de-passe", { actuel: form.actuel.value, nouveau: form.nouveau.value });
      form.reset();
      return "Changé. Tes autres appareils devront se reconnecter.";
    });
    return f;
  }

  async function blocAdministration() {
    const bloc = el("section", { class: "bloc" }, el("h2", {}, "Comptes"));
    const liste = el("ul", { class: "comptes" });
    const ligne = message();
    async function remplir() {
      const { comptes, jeux } = await api("GET", "/api/comptes");
      liste.replaceChildren(...comptes.map(c => el("li", {},
        el("div", { class: "nom-compte" }, el("span", {}, el("strong", {}, c.id), c.admin ? " · administrateur" : "",
          c.parties === "serveur" ? " · parties du serveur" : ""),
        c.id === moi.id ? el("span", { class: "discret" }, "toi") : el("span", { class: "actions" },
          el("a", { href: `/joueurs/${encodeURIComponent(c.id)}/`, "aria-label": `Voir les parties de ${c.id}` }, "Voir ses parties"), el("button", {
          type: "button", class: "discret",
          onclick: async () => {
            if (!confirm(`Supprimer le compte ${c.id} ? Ses parties restent sur le serveur.`)) return;
            try { await api("DELETE", `/api/comptes/${encodeURIComponent(c.id)}`, {}); dire(ligne, `Compte ${c.id} supprimé.`); remplir(); }
            catch (x) { dire(ligne, x.message, true); }
          },
        }, "Supprimer"))), choixJeux(c, jeux))));
    }
    // Un jeu réservé se coche compte par compte ; les autres sont visibles tant qu'on ne les décoche pas.
    function choixJeux(c, jeux) {
      const visible = (compte, j) => j.reserve ? compte.jeux.includes(j.id) : !compte.jeux_fermes.includes(j.id);
      return el("fieldset", { class: "jeux-visibles" }, el("legend", {}, `Jeux visibles par ${c.id}`), jeux.map(j => {
        const coche = el("input", { type: "checkbox", checked: visible(c, j) });
        coche.addEventListener("change", async () => {
          coche.disabled = true;
          try {
            const regle = await api("PATCH", `/api/comptes/${encodeURIComponent(c.id)}`, { jeux: { [j.id]: coche.checked } });
            coche.checked = visible(regle, j);
            dire(ligne, `${j.nom} : ${coche.checked ? "visible" : "caché"} pour ${c.id}, dès le prochain chargement de la page.`);
          } catch (x) { coche.checked = !coche.checked; dire(ligne, x.message, true); }
          coche.disabled = false;
          coche.focus();
        });
        return el("label", { class: "case" }, coche, ` ${j.nom}`, j.reserve ? el("span", { class: "discret" }, "réservé") : null);
      }));
    }
    const ajout = el("form", { class: "ajout" },
      champ("Identifiant", "id", { required: true, pattern: "[a-z0-9][a-z0-9\\-]{1,31}", placeholder: "minuscules, chiffres, tirets" }),
      champ("Mot de passe provisoire", "mot_de_passe", { type: "password", autocomplete: "new-password", minlength: "10", required: true }),
      el("label", { class: "case" }, el("input", { type: "checkbox", name: "admin" }), " Administrateur"),
      el("div", { class: "actions" }, el("button", { type: "submit" }, "Créer le compte")), message());
    soumettre(ajout, async form => {
      const c = await api("POST", "/api/comptes", { id: form.id.value.trim(), mot_de_passe: form.mot_de_passe.value, admin: form.admin.checked });
      form.reset();
      remplir();
      return `Compte ${c.id} créé : donne-lui son mot de passe, il pourra le changer.`;
    });
    bloc.append(el("p", { class: "discret" }, "Cacher un jeu à un joueur cache aussi ses campagnes de ce jeu, sans rien effacer."),
      el("p", { class: "discret" }, "« Voir ses parties » les ouvre en lecture seule, comme le joueur les voit, avec ses conversations avec Hemji, mais sans ses notes. "
        + "Les parties gardées dans son navigateur ou son Nextcloud ne sont pas accessibles d'ici."),
      liste, ligne, el("h3", {}, "Nouveau compte"), ajout);
    try { await remplir(); } catch (x) { dire(ligne, x.message, true); }
    return bloc;
  }

  async function construire() {
    const sortir = el("button", {
      type: "button", onclick: async () => { await api("POST", "/api/deconnexion", {}).catch(() => {}); location.replace("/"); },
    }, "Se déconnecter");
    const administration = moi.admin ? await blocAdministration() : null;
    // replaceChildren écrirait « null » : rien du tout pour un compte ordinaire.
    page.replaceChildren(el("h1", {}, "Mon compte"),
      el("section", { class: "bloc identite-compte" },
        el("p", {}, "Connecté en tant que ", el("strong", {}, moi.id), moi.admin ? " (administrateur)" : "", "."),
        el("p", { class: "discret" }, moi.parties === "serveur" ? "Tes parties sont celles du serveur (donnees/)."
          : "Tes parties sont à toi : les autres joueurs ne les voient pas. Un administrateur du site peut lire celles gardées sur le serveur, y compris tes conversations avec Hemji, sans rien y changer. Il ne voit pas tes notes."), sortir),
      ...(administration ? [administration] : []),
      formulaireMotDePasse(),
      formulaireReglages("Intelligence artificielle", moi.ia_personnelle
        ? "Hemji a besoin de ta propre clé d'IA pour jouer. " + (moi.ia_defaut.url
          ? "La clé suffit ; change l'adresse pour une autre API compatible OpenAI."
          : "Donne aussi l'adresse d'une API compatible OpenAI.")
        : "Ta propre IA, compatible OpenAI. Sans elle, Hemji utilise celle du serveur.", [
        ["Adresse de l'API", "ia_url", false, (moi.ia_personnelle && moi.ia_defaut.url) || "https://…/v1"], ["Clé", "ia_cle", true],
        ["Modèle par défaut", "ia_modele", false, moi.ia_personnelle ? moi.ia_defaut.modele : ""], ["Modèles proposés (séparés par des virgules)", "ia_modeles", false, "tous"]]),
      formulaireReglages("Nextcloud", "Pour garder tes parties dans ton Nextcloud. Crée un mot de passe d'application : Paramètres, Sécurité.", [
        ["Adresse", "nextcloud_url", false, "https://cloud.exemple.fr"], ["Identifiant", "nextcloud_utilisateur", false],
        ["Mot de passe d'application", "nextcloud_mot_de_passe", true], ["Dossier", "nextcloud_dossier", false, "Hemji"]]));
  }

  const chargement = (async () => {
    const etat = await api("GET", "/api/compte");
    if (!etat.comptes || !etat.connecte) return;
    moi = etat;
    document.querySelector("body > header")?.append(
      el("a", { href: document.body.dataset.joueur ? "/#/compte" : "#/compte", id: "ouvrir-compte", title: "Mon compte" }, moi.id));
  })().catch(() => {});
  window.Compte = {
    page() {
      const probleme = texte => page.replaceChildren(el("h1", {}, "Mon compte"), el("p", {}, texte));
      chargement.then(() => moi ? construire() : probleme("Ce site n'a pas de comptes : tes parties sont celles de cette machine."))
        .catch(x => probleme(x.message));
      return page;
    },
  };
})();
