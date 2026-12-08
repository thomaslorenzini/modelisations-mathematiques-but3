"""Outils d'analyse de la SVD des commentaires (phases 2 à 4 et 6). Utilisés par projet.ipynb."""
from collections import Counter

import numpy as np

from corpus import tfidf


def orienter(v):
    """Le signe d'un vecteur singulier est arbitraire : on oriente vers son coefficient le plus grand."""
    return v if v[np.argmax(np.abs(v))] > 0 else -v


def mots_du_theme(v, vocab, n=7):
    return [vocab[j] for j in np.argsort(-orienter(v))[:n]]


# ---------------------------------------------------------------- phase 2 : signal ou bruit ?

def melanger(X, rng):
    """Chaque colonne (chaque mot) permutée indépendamment : fréquences gardées, co-occurrences détruites."""
    return np.column_stack([rng.permutation(colonne) for colonne in X.T])


def ppmi(X):
    """Matrice mot × mot : information mutuelle ponctuelle positive des co-occurrences dans un commentaire."""
    B = (X > 0).astype(float)
    C = B.T @ B
    np.fill_diagonal(C, 0)
    total = C.sum()
    p = C.sum(axis=1) / total
    with np.errstate(divide="ignore", invalid="ignore"):
        pmi = np.log((C / total) / np.outer(p, p))
    return np.where(np.isfinite(pmi) & (pmi > 0), pmi, 0.0)


def analyse_parallele(X, construire=tfidf, n_nuls=20, k_max=60, graine=0):
    """Analyse parallèle (Horn, 1965) : σ_k réel comparé au 95ᵉ centile des σ_k de matrices mélangées.

    Renvoie (nombre de composantes au-dessus du bruit jusqu'au premier échec, σ réels, seuils)."""
    rng = np.random.default_rng(graine)
    S = np.linalg.svd(construire(X), compute_uv=False)[:k_max]
    nuls = np.array([np.linalg.svd(construire(melanger(X, rng)), compute_uv=False)[:k_max]
                     for _ in range(n_nuls)])
    seuil = np.percentile(nuls, 95, axis=0)
    dessus = S > seuil
    return (int(np.argmin(dessus)) if not dessus.all() else len(S)), S, seuil


# ---------------------------------------------------------------- phase 4.1 : combien de thèmes ?

def moities(n, rng):
    ordre = rng.permutation(n)
    return ordre[: n // 2], ordre[n // 2:]


def stabilites(M, k_max=40, n_tirages=10, graine=0):
    """Sur des paires de moitiés tirées au hasard, pour k = 1 … k_max :
    - individuelle[k] : meilleur |cos| entre le thème k d'une moitié et un thème de l'autre ;
    - sous_espace[k] : moyenne des cos² des angles principaux entre les sous-espaces des k premiers thèmes
      (valeurs singulières de V_A V_Bᵀ) ;
    - cos_min[k] : plus petit de ces cosinus (la direction la moins bien retrouvée)."""
    rng = np.random.default_rng(graine)
    individuelle, sous_espace, cos_min = (np.zeros((n_tirages, k_max)) for _ in range(3))
    for t in range(n_tirages):
        A, B = moities(M.shape[0], rng)
        Va = np.linalg.svd(M[A], full_matrices=False)[2][:k_max + 10]
        Vb = np.linalg.svd(M[B], full_matrices=False)[2][:k_max + 10]
        individuelle[t] = np.abs(Va[:k_max] @ Vb.T).max(axis=1)
        for k in range(1, k_max + 1):
            cos = np.linalg.svd(Va[:k] @ Vb[:k].T, compute_uv=False)
            sous_espace[t, k - 1] = np.mean(cos ** 2)
            cos_min[t, k - 1] = cos.min()
    return individuelle, sous_espace, cos_min


def plus_proche_centroide(Z, y):
    """Exactitude du classement au plus proche centroïde, en validation « un contre tous » :
    chaque commentaire est classé avec des centroïdes calculés sans lui. Ne dépend que du sous-espace
    engendré par les colonnes de Z (les distances sont invariantes par rotation des axes)."""
    y = np.array(y)
    classes = sorted(set(y))
    sommes = {c: Z[y == c].sum(axis=0) for c in classes}
    effectifs = {c: (y == c).sum() for c in classes}
    bons = 0
    for i in range(len(y)):
        distances = {}
        for c in classes:
            n = effectifs[c] - (y[i] == c)
            if n:
                centre = (sommes[c] - (Z[i] if y[i] == c else 0)) / n
                distances[c] = np.linalg.norm(Z[i] - centre)
        bons += min(distances, key=distances.get) == y[i]
    return bons / len(y)


def reference_majoritaire(y):
    return Counter(y).most_common(1)[0][1] / len(y)


# ---------------------------------------------------------------- phase 4.2 : doublons

def lignes_uniques(X):
    """Indices d'un représentant par vecteur de comptes distinct."""
    vus = {}
    for i, ligne in enumerate(X):
        vus.setdefault(ligne.tobytes(), i)
    return np.array(sorted(vus.values()))


def poids_likes(likes):
    """1 + ln(1 + likes) : un like compte, mais un commentaire viral n'écrase pas tout."""
    return 1 + np.log1p(likes)


# ---------------------------------------------------------------- phase 3 : accord entre annotateurs

def kappa_cohen(a, b):
    """κ = (p_o − p_e) / (1 − p_e) : accord observé corrigé de l'accord attendu par hasard."""
    a, b = list(a), list(b)
    n = len(a)
    p_o = sum(x == y for x, y in zip(a, b)) / n
    fa, fb = Counter(a), Counter(b)
    p_e = sum(fa[c] * fb[c] for c in set(fa) | set(fb)) / n ** 2
    return p_o, p_e, (p_o - p_e) / (1 - p_e)


# ---------------------------------------------------------------- phase 6 : autres vidéos

def part_expliquee(T, V):
    """Part de chaque ligne (de norme 1) captée par le sous-espace engendré par les lignes orthonormées de V."""
    return np.sum((T @ V.T) ** 2, axis=1)


def tfidf_avec_idf(X, idf):
    """TF-IDF d'une autre vidéo avec l'idf de la vidéo principale, pour projeter sur les mêmes thèmes."""
    T = np.log1p(X) * idf
    return T / np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-12)
