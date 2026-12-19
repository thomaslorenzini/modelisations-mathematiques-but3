"""Chargement du corpus : commentaires → matrice commentaires × mots.

Deux sources possibles, mêmes résultats :
- `data/` (privé, hors dépôt) : les commentaires collectés par `collecte.py` et mes étiquettes ;
- `donnees_publiques/corpus.npz` (dans le dépôt) : seulement la matrice des comptes de mots, le
  vocabulaire, les likes et les étiquettes, sans aucun texte, pseudo, identifiant de commentaire ni
  identifiant de vidéo (les vidéos y sont nommées video_2 … video_5).
  Elle est produite par `python corpus.py --exporter` et suffit à relancer toutes les analyses.

Choix de prétraitement (justifiés dans projet.ipynb) :
- commentaires de premier niveau de la vidéo principale, hors mes propres réponses ;
- mots = suites de lettres a–z de plus de 2 lettres, hors mots vides anglais ;
- vocabulaire = mots présents dans au moins 5 commentaires ;
- commentaires vides après ce filtre retirés (emojis, tags, autres langues, mots rares).
"""
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ICI = Path(__file__).parent
PRIVE = ICI / "data"
PUBLIC = ICI / "donnees_publiques" / "corpus.npz"
CONFIG = PRIVE / "config.json"  # privé : pseudo du compte et identifiants des vidéos, jamais publiés
AUTRES = ["video_2", "video_3", "video_4", "video_5"]  # noms neutres des 4 autres vidéos


def config():
    """Identifiants réels des vidéos, lus dans data/config.json (hors dépôt)."""
    return json.load(open(CONFIG))
FREQ_MIN = 5
NON_TRANCHES = ("Ambigu / illisible", "Autre")

MOTS_VIDES = set("""
a about after again all also am an and any are as at be because been before being but by can could
did do does doing don dont down even for from get got had has have having he her here him his how i if
im in into is it its itself just know like ll make me more most much my no not now of off on once one
only or other our out over own really same say see she should so some such than that the their them
then there these they thing think this those through to too up us very want was way we were what when
where which while who why will with would yeah yes you your yours ve re
""".split())


@dataclass
class Corpus:
    X: np.ndarray                      # comptes, commentaires (non vides) × mots
    vocab: list                        # mots, dans l'ordre des colonnes
    likes: np.ndarray                  # likes de chaque ligne de X
    categories: list                   # noms des catégories d'étiquetage
    # échantillon étiqueté (200 commentaires) : ligne dans X (-1 si vide après nettoyage),
    # étiquette humaine et étiquette de Claude (indices dans `categories`)
    ech_ligne: np.ndarray
    ech_humain: np.ndarray
    ech_claude: np.ndarray
    autres: dict = field(default_factory=dict)  # vidéo → matrice de comptes sur le même vocabulaire

    def tranches(self):
        """Lignes de X et étiquettes humaines des commentaires classés dans une catégorie précise."""
        non = {self.categories.index(c) for c in NON_TRANCHES}
        garder = (self.ech_ligne >= 0) & ~np.isin(self.ech_humain, list(non))
        return self.ech_ligne[garder], [self.categories[i] for i in self.ech_humain[garder]]


def tokeniser(texte):
    return [m for m in re.findall(r"[a-z]+", texte.lower()) if len(m) > 2 and m not in MOTS_VIDES]


def tfidf(X, normaliser_lignes=True):
    """log(1 + compte) × log(N / nb de commentaires contenant le mot), lignes ramenées à la norme 1."""
    idf = np.log(X.shape[0] / np.maximum((X > 0).sum(axis=0), 1))
    T = np.log1p(X) * idf
    if normaliser_lignes:
        T = T / np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
    return T


def _comptes(docs, index):
    X = np.zeros((len(docs), len(index)))
    for i, d in enumerate(docs):
        for m in d:
            if m in index:
                X[i, index[m]] += 1
    return X


def _premier_niveau(video):
    return [c for c in json.load(open(PRIVE / f"comments_{video}.json"))["commentaires"] if not c["auteur_video"]]


def depuis_prive():
    cfg = config()
    commentaires = _premier_niveau(cfg["video_principale"])
    docs = [tokeniser(c["texte"]) for c in commentaires]
    presence = Counter(m for d in docs for m in set(d))
    vocab = sorted(m for m, n in presence.items() if n >= FREQ_MIN)
    index = {m: j for j, m in enumerate(vocab)}
    X = _comptes(docs, index)
    garder = X.sum(axis=1) > 0
    lignes = np.cumsum(garder) - 1
    ligne_de = {c["cid"]: int(lignes[i]) for i, c in enumerate(commentaires) if garder[i]}

    categories = [c["nom"] for c in json.load(open(ICI / "categories.json"))]
    echantillon = json.load(open(PRIVE / "echantillon.json"))
    humain = json.load(open(PRIVE / "etiquettes.json"))
    claude = json.load(open(PRIVE / "etiquettes_claude.json"))
    autres = {}
    for nom, video in zip(AUTRES, cfg["autres_videos"]):
        if (PRIVE / f"comments_{video}.json").exists():
            M = _comptes([tokeniser(c["texte"]) for c in _premier_niveau(video)], index)
            autres[nom] = M[M.sum(axis=1) > 0]
    return Corpus(
        X=X[garder], vocab=vocab,
        likes=np.array([c["likes"] for c, g in zip(commentaires, garder) if g], dtype=float),
        categories=categories,
        ech_ligne=np.array([ligne_de.get(c["cid"], -1) for c in echantillon]),
        ech_humain=np.array([categories.index(humain[c["cid"]]["categorie"]) for c in echantillon]),
        ech_claude=np.array([categories.index(claude[c["cid"]]["categorie"]) for c in echantillon]),
        autres=autres,
    )


def depuis_public():
    d = np.load(PUBLIC, allow_pickle=False)
    return Corpus(
        X=d["X"].astype(float), vocab=list(d["vocab"]), likes=d["likes"].astype(float),
        categories=list(d["categories"]), ech_ligne=d["ech_ligne"], ech_humain=d["ech_humain"],
        ech_claude=d["ech_claude"],
        autres={v: d[v].astype(float) for v in AUTRES if v in d.files},
    )


def charger():
    """Toujours les données publiques quand elles existent : ainsi le correcteur obtient exactement les
    mêmes chiffres que moi (les tirages aléatoires portent sur les mêmes lignes, dans le même ordre)."""
    return depuis_public() if PUBLIC.exists() else depuis_prive()


def exporter():
    """Écrit donnees_publiques/corpus.npz, sans texte, pseudo ni identifiant.

    L'ordre des lignes est mélangé (graine fixe) pour qu'aucune ligne ne puisse être rapprochée de la
    position d'un commentaire sur TikTok ; les indices de l'échantillon sont renumérotés en conséquence.
    """
    c = depuis_prive()
    ordre = np.random.default_rng(7).permutation(c.X.shape[0])
    nouvelle = np.empty_like(ordre)
    nouvelle[ordre] = np.arange(len(ordre))
    ech_ligne = np.where(c.ech_ligne >= 0, nouvelle[np.maximum(c.ech_ligne, 0)], -1)
    melange = np.random.default_rng(8).permutation(len(ech_ligne))
    contenu = dict(
        X=c.X[ordre].astype(np.uint8), vocab=np.array(c.vocab), likes=c.likes[ordre].astype(np.int64),
        categories=np.array(c.categories), ech_ligne=ech_ligne[melange],
        ech_humain=c.ech_humain[melange], ech_claude=c.ech_claude[melange],
    )
    for nom, M in c.autres.items():
        contenu[nom] = M[np.random.default_rng(9).permutation(len(M))].astype(np.uint8)
    assert c.X.max() < 256
    PUBLIC.parent.mkdir(exist_ok=True)
    np.savez_compressed(PUBLIC, **contenu)
    print(f"écrit {PUBLIC} ({PUBLIC.stat().st_size / 1024:.0f} Ko) : {c.X.shape[0]} commentaires × "
          f"{len(c.vocab)} mots, {len(c.autres)} autres vidéos, 200 étiquettes humaines et 200 de Claude")


if __name__ == "__main__":
    if "--exporter" in sys.argv:
        exporter()
    else:
        c = charger()
        print(f"{c.X.shape[0]} commentaires × {len(c.vocab)} mots")
