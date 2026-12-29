// Page de connexion : servie à la place du site tant qu'il n'y a pas de session (site/comptes.py).
const formulaire = document.getElementById("connexion");
const erreur = document.getElementById("erreur");

formulaire.addEventListener("submit", async e => {
  e.preventDefault();
  const bouton = formulaire.querySelector("button");
  bouton.disabled = true;
  erreur.hidden = true;
  try {
    const r = await fetch("/api/connexion", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.fromEntries(new FormData(formulaire))),
    });
    if (r.ok) { location.replace("/"); return; }
    erreur.textContent = (await r.json().catch(() => ({}))).erreur || `Erreur ${r.status}.`;
  } catch {
    erreur.textContent = "Le serveur ne répond pas.";
  }
  erreur.hidden = false;
  bouton.disabled = false;
  formulaire.mot_de_passe.select();
});
