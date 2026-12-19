"""Phase 5a — SVD tronquée réimplémentée sans bibliothèque (puissance itérée), à comparer à numpy et scipy.

Deux méthodes, toutes deux construites sur la puissance itérée du TP1 (étape 6) :

1. Puissance itérée avec déflation : on trouve v₁ en itérant v ← MᵀM v, puis v₂ en recommençant
   dans l'orthogonal de v₁, etc. À chaque itération l'erreur sur v_i est multipliée par
   (σ_{i+1}/σ_i)² : si deux valeurs singulières sont proches, la convergence est lente.
2. Itération de sous-espace (puissance itérée « par blocs ») : on itère k vecteurs à la fois en les
   réorthonormalisant par QR, puis on fait une petite SVD dans le sous-espace obtenu (Rayleigh-Ritz).
   Le sous-espace converge au taux (σ_{k+1}/σ_k)² : seul compte l'écart au bord du bloc,
   pas les écarts entre les valeurs singulières à l'intérieur.

Ces deux comportements sont la version « algorithme » du constat de la phase 4.1 : des valeurs
singulières proches rendent les vecteurs individuels difficiles à obtenir, pas le sous-espace.
"""
import numpy as np


def puissance_deflation(M, k, tol=1e-10, max_iter=20000, graine=0):
    """Renvoie (σ, V, nombre d'itérations par composante). V : k lignes orthonormées (vecteurs de mots)."""
    rng = np.random.default_rng(graine)
    d = M.shape[1]
    V = np.zeros((k, d))
    sigmas, iterations = np.zeros(k), np.zeros(k, dtype=int)
    for i in range(k):
        v = rng.normal(size=d)
        for n in range(1, max_iter + 1):
            v -= V[:i].T @ (V[:i] @ v)          # déflation : on reste orthogonal aux vecteurs trouvés
            v /= np.linalg.norm(v)
            w = M.T @ (M @ v)
            w -= V[:i].T @ (V[:i] @ w)
            w /= np.linalg.norm(w)
            ecart = np.linalg.norm(w - v)       # MᵀM est positive : pas de changement de signe
            v = w
            if ecart < tol:
                break
        V[i], sigmas[i], iterations[i] = v, np.linalg.norm(M @ v), n
    return sigmas, V, iterations


def iteration_sous_espace(M, k, tol=1e-10, max_iter=20000, graine=0):
    """Renvoie (σ, V, nombre d'itérations) ; convergence testée sur le sous-espace entier."""
    rng = np.random.default_rng(graine)
    Q, _ = np.linalg.qr(rng.normal(size=(M.shape[1], k)))
    for n in range(1, max_iter + 1):
        Q_suivant, _ = np.linalg.qr(M.T @ (M @ Q))
        # sinus du plus grand angle entre l'ancien et le nouveau sous-espace
        cos_min = np.linalg.svd(Q.T @ Q_suivant, compute_uv=False).min()
        Q = Q_suivant
        if np.sqrt(max(0.0, 1 - cos_min ** 2)) < tol:
            break
    # Rayleigh-Ritz : SVD de la petite matrice M Q (taille N × k)
    _, S, Wt = np.linalg.svd(M @ Q, full_matrices=False)
    return S, (Q @ Wt.T).T, n


def iterations_prevues(S, tol=1e-10):
    """Itérations attendues pour la composante i en déflation : tol = (σ_{i+1}/σ_i)^(2n)."""
    return np.log(tol) / (2 * np.log(S[1:] / S[:-1]))
