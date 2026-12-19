"""Phase 5b — PageRank sur le graphe des mots, réimplémenté sans bibliothèque (TP2) et comparé à networkx.

Graphe : un nœud par mot du vocabulaire ; une arête pondérée entre deux mots = nombre de commentaires
où ils apparaissent ensemble. Marche aléatoire : depuis un mot, on passe à un mot voisin avec une
probabilité proportionnelle au poids de l'arête (matrice de transition P, lignes qui somment à 1).
Avec probabilité 1 − d, on se « téléporte » selon un vecteur de personnalisation (uniforme par défaut).

Question posée : quels mots sont *centraux* dans la conversation, au-delà de leur simple fréquence ?
Un mot fréquent mais isolé (dit seul, « knack ») peut être moins central qu'un mot moins fréquent qui
relie beaucoup de sujets.
"""
import numpy as np


def cooccurrences(X):
    """W[a, b] = nombre de commentaires contenant à la fois a et b (diagonale nulle)."""
    B = (X > 0).astype(float)
    W = B.T @ B
    np.fill_diagonal(W, 0)
    return W


def matrice_transition(W):
    """Normalisation par LIGNES (le piège du TP2 : par colonnes, aucune erreur, résultat faux).
    Un mot sans voisin (ligne nulle) renvoie uniformément vers tous les mots, pour ne pas perdre de masse."""
    sommes = W.sum(axis=1, keepdims=True)
    n = W.shape[0]
    P = np.where(sommes > 0, W / np.where(sommes > 0, sommes, 1), 1 / n)
    assert np.allclose(P.sum(axis=1), 1)
    return P


def pagerank(P, d=0.85, personnalisation=None, tol=1e-12, max_iter=1000):
    """Itération v ← d·vP + (1 − d)·p, depuis v uniforme. Renvoie (v, nombre d'itérations)."""
    n = P.shape[0]
    p = np.full(n, 1 / n) if personnalisation is None else personnalisation / personnalisation.sum()
    v = np.full(n, 1 / n)
    for k in range(1, max_iter + 1):
        suivant = d * (v @ P) + (1 - d) * p
        if np.abs(suivant - v).max() < tol:
            return suivant, k
        v = suivant
    return v, max_iter


def spearman(a, b):
    """Corrélation de rang (sans gestion fine des ex æquo, suffisante ici)."""
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return np.corrcoef(ra, rb)[0, 1]
