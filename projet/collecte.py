"""Collecte des commentaires publics d'une vidéo TikTok, avec pseudonymisation immédiate.

Usage : python collecte.py <URL ou identifiant de la vidéo> [--sans-reponses]
Sortie : data/comments_<id>.json (le dossier data/ n'est pas versionné).

Aucun pseudo n'est enregistré : chaque auteur devient un identifiant opaque
(hachage salé), seul le compte du créateur est marqué `auteur_video`.

La collecte est reprise là où elle s'est arrêtée : l'avancement est sauvegardé
régulièrement dans data/comments_<id>.partiel.json (coupure réseau, mise en veille…).
"""
import hashlib
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

# Pseudo du compte créateur (pour marquer ses propres réponses), lu dans data/config.json, hors dépôt.
CONFIG = Path(__file__).parent / "data" / "config.json"
CREATEUR = json.loads(CONFIG.read_text())["createur"] if CONFIG.exists() else None
API = "https://www.tiktok.com/api"
ENTETES = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Referer": "https://www.tiktok.com/",
}
PAUSE = 0.6  # secondes entre deux requêtes
SEL = "modelisation-projet"  # le hachage n'est pas réversible sans connaître la liste des pseudos
SAUVEGARDE_TOUS = 100  # fils de discussion entre deux sauvegardes intermédiaires


def appeler(chemin, **params):
    """Renvoie la page JSON, ou None si les trois essais ont échoué."""
    url = f"{API}/{chemin}/?" + urllib.parse.urlencode({"aid": 1988, **params})
    for essai in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=ENTETES), timeout=20) as r:
                return json.loads(r.read() or b"{}")
        except Exception as erreur:  # réseau ou JSON invalide : on réessaie un peu plus tard
            print(f"  essai {essai + 1} échoué : {erreur}", file=sys.stderr, flush=True)
            time.sleep(5 * (essai + 1))
    return None


def pseudonyme(utilisateur):
    nom = (utilisateur or {}).get("unique_id", "")
    return hashlib.sha256((SEL + nom).encode()).hexdigest()[:12]


def convertir(c):
    return {
        "cid": c["cid"],
        "texte": c.get("text", ""),
        "likes": c.get("digg_count", 0),
        "date": c.get("create_time"),
        "auteur": pseudonyme(c.get("user")),
        "auteur_video": (c.get("user") or {}).get("unique_id") == CREATEUR,
    }


def paginer(chemin, pages_vides_max, cible=None, **params):
    """Parcourt les pages d'une liste de commentaires.

    Piège constaté : l'API renvoie parfois `has_more = 0` en plein milieu de la liste
    (ex. au curseur 400 d'une vidéo qui a encore des milliers de commentaires après).
    On ne s'arrête donc qu'après `pages_vides_max` pages consécutives sans commentaire
    nouveau, ou dès que `cible` commentaires ont été vus.

    Renvoie (commentaires, plus grand total annoncé, complet) ; complet est faux
    si une page n'a pas pu être lue malgré les essais.
    """
    vus, curseur, vides, total, complet = {}, 0, 0, 0, True
    while vides < pages_vides_max and (cible is None or len(vus) < cible):
        page = appeler(chemin, **params, count=50, cursor=curseur)
        if page is None:
            complet = False
            page = {}
        total = max(total, page.get("total") or 0)
        nouveaux = 0
        for c in page.get("comments") or []:
            if c["cid"] not in vus:
                vus[c["cid"]] = c
                nouveaux += 1
        vides = vides + 1 if nouveaux == 0 else 0
        curseur = max(page.get("cursor") or 0, curseur + 50)
        time.sleep(PAUSE)
    return list(vus.values()), total, complet


def sauver(chemin, contenu):
    temporaire = chemin.with_suffix(".tmp")
    temporaire.write_text(json.dumps(contenu, ensure_ascii=False, indent=1))
    temporaire.replace(chemin)  # écriture atomique : jamais de fichier à moitié écrit


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    video = re.search(r"(\d{15,})", sys.argv[1]).group(1)
    avec_reponses = "--sans-reponses" not in sys.argv
    dossier = Path(__file__).parent / "data"
    dossier.mkdir(exist_ok=True)
    partiel = dossier / f"comments_{video}.partiel.json"

    if partiel.exists():
        etat = json.loads(partiel.read_text())
        # fichier de reprise écrit par une ancienne version (réponses brutes) : on le nettoie
        etat["racine"] = [c if "auteur" in c else convertir(c) | {"n_reponses": c.get("reply_comment_total", 0)}
                          for c in etat["racine"]]
        print(f"reprise : {len(etat['traites'])}/{len(etat['racine'])} fils déjà traités", flush=True)
    else:
        racine, total, complet = paginer("comment/list", pages_vides_max=3, aweme_id=video)
        # On ne garde que les champs utiles : la réponse brute contient les pseudos, avatars, etc.,
        # qui ne doivent jamais être écrits sur le disque, même dans un fichier temporaire.
        racine = [convertir(c) | {"n_reponses": c.get("reply_comment_total", 0)} for c in racine]
        etat = {"video": video, "total_annonce": total, "racine_complete": complet,
                "racine": racine, "traites": [], "fils_incomplets": 0}
        sauver(partiel, etat)
    print(f"{len(etat['racine'])} commentaires de premier niveau "
          f"({etat['total_annonce']} annoncés, réponses comprises)", flush=True)

    for i, c in enumerate(etat["racine"][len(etat["traites"]):], len(etat["traites"]) + 1):
        entree = c | {"reponses": []}
        if avec_reponses and entree["n_reponses"]:
            # Les fils sont courts et leur taille est connue : on s'arrête dès qu'on l'a atteinte,
            # ou à la première page sans nouveauté (et non après trois, ce qui triplait le temps).
            reponses, _, complet = paginer("comment/list/reply", pages_vides_max=1,
                                           cible=entree["n_reponses"],
                                           comment_id=c["cid"], item_id=video, aweme_id=video)
            entree["reponses"] = [convertir(r) for r in reponses]
            etat["fils_incomplets"] += not complet
        etat["traites"].append(entree)
        if i % SAUVEGARDE_TOUS == 0:
            sauver(partiel, etat)
            print(f"  {i}/{len(etat['racine'])} fils traités", flush=True)

    commentaires = etat["traites"]
    n_rep = sum(len(c["reponses"]) for c in commentaires)
    n_rep_annoncees = sum(c["n_reponses"] for c in commentaires)
    sortie = dossier / f"comments_{video}.json"
    sauver(sortie, {"video": video, "total_annonce": etat["total_annonce"],
                    "racine_complete": etat["racine_complete"], "fils_incomplets": etat["fils_incomplets"],
                    "collecte": int(time.time()), "commentaires": commentaires})
    partiel.unlink()
    print(f"écrit {sortie.name} : {len(commentaires)} commentaires + {n_rep} réponses "
          f"(sur {n_rep_annoncees} réponses annoncées) = {len(commentaires) + n_rep} "
          f"/ {etat['total_annonce']} annoncés ; fils incomplets : {etat['fils_incomplets']}", flush=True)


if __name__ == "__main__":
    main()
