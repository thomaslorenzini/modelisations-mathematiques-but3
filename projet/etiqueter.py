"""Outil d'étiquetage manuel des commentaires, dans le navigateur, sans rien envoyer en ligne.

Usage : python etiqueter.py [data/comments_<id>.json] [--n 200] [--port 8765]
Puis ouvrir http://127.0.0.1:8765

- Les catégories viennent de categories.json (touche, nom, aide) : à modifier AVANT de commencer.
- Une touche (ou un clic) enregistre la catégorie et passe au commentaire suivant.
- Retour arrière : revenir au précédent pour le corriger. N : ajouter une note (cas ambigus).
- L'échantillon (tiré au hasard, graine fixe) et les étiquettes sont sauvegardés dans data/,
  à chaque action : on peut fermer et reprendre plus tard.
"""
import argparse
import json
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ICI = Path(__file__).parent
DATA = ICI / "data"
GRAINE = 2026


def lire(chemin, defaut):
    return json.loads(chemin.read_text()) if chemin.exists() else defaut


def ecrire(chemin, contenu):
    temporaire = chemin.with_suffix(".tmp")
    temporaire.write_text(json.dumps(contenu, ensure_ascii=False, indent=1))
    temporaire.replace(chemin)


def preparer_echantillon(source, n):
    chemin = DATA / "echantillon.json"
    if chemin.exists():
        return lire(chemin, [])
    commentaires = json.loads(source.read_text())["commentaires"]
    candidats = [c for c in commentaires if not c["auteur_video"] and c["texte"].strip()]
    tirage = random.Random(GRAINE).sample(candidats, min(n, len(candidats)))
    echantillon = [{"cid": c["cid"], "texte": c["texte"]} for c in tirage]
    ecrire(chemin, echantillon)
    return echantillon


PAGE = r"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Étiquetage</title>
<style>
  :root { --fond:#f6f5f2; --carte:#fff; --texte:#1d1d1b; --doux:#6b6a66; --accent:#2f5bd3; --ok:#2e7d4f; }
  @media (prefers-color-scheme: dark) { :root { --fond:#181816; --carte:#24231f; --texte:#eceae4; --doux:#9b998f; } }
  * { box-sizing: border-box; }
  body { margin:0; font:16px/1.45 system-ui, sans-serif; background:var(--fond); color:var(--texte); }
  main { max-width: 920px; margin: 0 auto; padding: 28px 20px; }
  .haut { display:flex; justify-content:space-between; align-items:baseline; color:var(--doux); font-size:14px; }
  .barre { height:6px; background:#0001; border-radius:3px; margin:8px 0 22px; overflow:hidden; }
  .barre div { height:100%; background:var(--accent); transition: width .15s; }
  .commentaire { background:var(--carte); border-radius:14px; padding:28px 30px; min-height:150px;
                 font-size:22px; line-height:1.4; box-shadow: 0 1px 3px #0002; white-space:pre-wrap; word-break:break-word; }
  .deja { margin-top:10px; font-size:14px; color:var(--doux); min-height:20px; }
  .choix { display:grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap:10px; margin-top:20px; }
  button { all:unset; cursor:pointer; background:var(--carte); border-radius:10px; padding:10px 14px;
           box-shadow: 0 1px 2px #0002; display:flex; gap:12px; align-items:center; }
  button:hover { outline:2px solid var(--accent); }
  button.actif { outline:3px solid var(--ok); }
  kbd { font: 600 17px ui-monospace, monospace; min-width:30px; height:30px; display:grid; place-items:center;
        border-radius:6px; background:var(--accent); color:#fff; flex:none; }
  .nom { font-weight:600; } .aide { font-size:13px; color:var(--doux); }
  .pied { margin-top:22px; color:var(--doux); font-size:13px; }
  .fini { text-align:center; padding:60px 0; font-size:22px; }
  .flash { animation: flash .25s; } @keyframes flash { from { background:#2e7d4f33; } }
</style></head>
<body><main>
  <div class="haut"><span id="progres"></span><span id="vitesse"></span></div>
  <div class="barre"><div id="remplissage"></div></div>
  <div id="zone"></div>
  <div class="pied"><kbd style="display:inline-grid;min-width:48px">⌫</kbd> revenir au précédent ·
       <kbd style="display:inline-grid">N</kbd> ajouter une note · cliquer ou appuyer sur une touche valide et passe au suivant</div>
</main>
<script>
let etat, position = 0, debut = Date.now(), faitsAuDebut = 0;

async function api(chemin, corps) {
  const r = await fetch(chemin, corps ? {method: "POST", headers: {"Content-Type": "application/json"},
                                         body: JSON.stringify(corps)} : {});
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

function premierNonFait() {
  const i = etat.commentaires.findIndex(c => !(c.cid in etat.etiquettes));
  return i === -1 ? etat.commentaires.length : i;
}

function afficher() {
  const total = etat.commentaires.length, faits = Object.keys(etat.etiquettes).length;
  document.getElementById("progres").textContent = `${faits} / ${total} étiquetés`;
  document.getElementById("remplissage").style.width = `${100 * faits / total}%`;
  const minutes = (Date.now() - debut) / 60000, cadence = (faits - faitsAuDebut) / Math.max(minutes, 0.01);
  document.getElementById("vitesse").textContent = faits > faitsAuDebut
      ? `${cadence.toFixed(1)} / min · reste ≈ ${Math.ceil((total - faits) / Math.max(cadence, 0.1))} min` : "";
  const zone = document.getElementById("zone");
  if (position >= total) {
    zone.innerHTML = `<div class="fini">Terminé : ${faits} commentaires étiquetés. 🎉<br>
      <small>Retour arrière pour corriger le dernier.</small></div>`;
    return;
  }
  const c = etat.commentaires[position], deja = etat.etiquettes[c.cid];
  zone.innerHTML = "";
  const carte = document.createElement("div");
  carte.className = "commentaire";
  carte.textContent = c.texte;
  const info = document.createElement("div");
  info.className = "deja";
  info.textContent = `n° ${position + 1}` + (deja ? ` · déjà classé : ${deja.categorie}` : "")
                   + (deja && deja.note ? ` · note : ${deja.note}` : "");
  const grille = document.createElement("div");
  grille.className = "choix";
  for (const cat of etat.categories) {
    const b = document.createElement("button");
    if (deja && deja.categorie === cat.nom) b.classList.add("actif");
    b.innerHTML = `<kbd></kbd><span><div class="nom"></div><div class="aide"></div></span>`;
    b.querySelector("kbd").textContent = cat.touche.toUpperCase();
    b.querySelector(".nom").textContent = cat.nom;
    b.querySelector(".aide").textContent = cat.aide || "";
    b.onclick = () => classer(cat);
    grille.appendChild(b);
  }
  zone.append(carte, info, grille);
}

// Les enregistrements partent dans l'ordre, en arrière-plan : on n'attend jamais le serveur pour
// passer au suivant (sinon deux touches tapées très vite classaient deux fois le même commentaire).
let fileEnvoi = Promise.resolve();
function enregistrer(cid, valeur) {
  fileEnvoi = fileEnvoi.then(() => api("/api/etiquette", {cid, ...valeur}))
    .catch(e => alert("Échec de l'enregistrement (le serveur tourne-t-il ?) : " + e.message));
}

function classer(cat) {
  if (position >= etat.commentaires.length) return;
  const c = etat.commentaires[position];
  const ancienne = etat.etiquettes[c.cid];
  const valeur = {categorie: cat.nom, note: (ancienne && ancienne.note) || ""};
  etat.etiquettes[c.cid] = valeur;
  enregistrer(c.cid, valeur);
  // suivant ; après une correction en arrière, on saute directement au premier non étiqueté
  let suivant = position + 1;
  if (suivant < etat.commentaires.length && etat.commentaires[suivant].cid in etat.etiquettes) {
    suivant = premierNonFait();
  }
  position = suivant;
  afficher();
  const carte = document.querySelector(".commentaire");
  if (carte) carte.classList.add("flash");
}

document.addEventListener("keydown", async (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey || !etat) return;
  if (e.key === "Backspace") { e.preventDefault(); position = Math.max(0, position - 1); afficher(); return; }
  if (e.key.toLowerCase() === "n" && position < etat.commentaires.length) {
    const c = etat.commentaires[position], actuelle = etat.etiquettes[c.cid];
    const note = prompt("Note sur ce commentaire (cas ambigu, règle suivie…) :", actuelle ? actuelle.note : "");
    if (note === null) return;
    if (actuelle) {
      actuelle.note = note;
      enregistrer(c.cid, actuelle);
      afficher();
    } else {
      alert("Choisis d'abord une catégorie (la note s'ajoutera ensuite), ou appuie sur N après.");
    }
    return;
  }
  const cat = etat.categories.find(k => k.touche.toLowerCase() === e.key.toLowerCase());
  if (cat) { e.preventDefault(); classer(cat); }
});

api("/api/etat").then(d => {
  etat = d; position = premierNonFait(); faitsAuDebut = Object.keys(etat.etiquettes).length; afficher();
});
</script></body></html>
"""


def creer_gestionnaire(categories, echantillon, chemin_etiquettes):
    etiquettes = lire(chemin_etiquettes, {})
    cids = {c["cid"] for c in echantillon}

    class Gestionnaire(BaseHTTPRequestHandler):
        def repondre(self, code, contenu, type_="application/json"):
            corps = contenu if isinstance(contenu, bytes) else json.dumps(contenu, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", f"{type_}; charset=utf-8")
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)

        def do_GET(self):
            if self.path == "/":
                self.repondre(200, PAGE.encode(), "text/html")
            elif self.path == "/api/etat":
                self.repondre(200, {"categories": categories, "commentaires": echantillon,
                                    "etiquettes": etiquettes})
            else:
                self.repondre(404, {"erreur": "introuvable"})

        def do_POST(self):
            if self.path != "/api/etiquette":
                return self.repondre(404, {"erreur": "introuvable"})
            donnees = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            noms = {c["nom"] for c in categories}
            if donnees.get("cid") not in cids or donnees.get("categorie") not in noms:
                return self.repondre(400, {"erreur": "commentaire ou catégorie inconnus"})
            etiquettes[donnees["cid"]] = {"categorie": donnees["categorie"],
                                          "note": str(donnees.get("note", ""))[:500],
                                          "quand": int(time.time())}
            ecrire(chemin_etiquettes, etiquettes)
            self.repondre(200, {"ok": True, "faits": len(etiquettes)})

        def log_message(self, *args):  # pas de journal HTTP dans le terminal
            pass

    return Gestionnaire


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", nargs="?", default=None,
                        help="fichier de commentaires (par défaut : la vidéo principale de data/config.json)")
    parser.add_argument("--n", type=int, default=200)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    categories = json.loads((ICI / "categories.json").read_text())
    touches = [c["touche"].lower() for c in categories]
    if len(set(touches)) != len(touches) or {"n"} & set(touches):
        raise SystemExit("categories.json : chaque touche doit être unique, et N est réservée aux notes")
    if args.source is None:
        video = json.loads((DATA / "config.json").read_text())["video_principale"]
        args.source = str(DATA / f"comments_{video}.json")
    echantillon = preparer_echantillon(Path(args.source), args.n)

    serveur = ThreadingHTTPServer(("127.0.0.1", args.port), creer_gestionnaire(
        categories, echantillon, DATA / "etiquettes.json"))
    print(f"{len(echantillon)} commentaires à étiqueter · {len(categories)} catégories")
    print(f"ouvrir http://127.0.0.1:{args.port}   (Ctrl+C pour arrêter, tout est déjà sauvegardé)")
    serveur.serve_forever()


if __name__ == "__main__":
    main()
