# Modélisations mathématiques (BUT3)

Rendu du module *Modélisations mathématiques*. Le dépôt contient deux parties séparées.

| Dossier | Contenu |
|---|---|
| [`tp/`](tp/) | Solutions des TP, un notebook par TP, exécuté avec ses sorties |
| [`projet/`](projet/) | Projet personnel, voir [`projet/README.md`](projet/README.md), [`ROADMAP.md`](projet/ROADMAP.md) et [`JOURNAL.md`](projet/JOURNAL.md) |

## Les TP

| TP | Notebook | Sujet |
|---|---|---|
| TP1 | [`tp/tp1-svd/tp1_svd.ipynb`](tp/tp1-svd/tp1_svd.ipynb) | SVD, approximation de rang faible, rang effectif, puissance itérée |
| TP2 | [`tp/tp2-marche-aleatoire/tp2_marche_aleatoire.ipynb`](tp/tp2-marche-aleatoire/tp2_marche_aleatoire.ipynb) | Matrices de transition, PageRank, modèle de bigrammes, entropie |
| TP3 | [`tp/tp3-gradient-bifurcation/tp3_gradient_bifurcation.ipynb`](tp/tp3-gradient-bifurcation/tp3_gradient_bifurcation.ipynb) | Différences finies, nombres duaux, descente de gradient, bifurcations |

Chaque exercice comporte le code, sa sortie et une réponse rédigée. Les essais faits au-delà de l'énoncé
(trouvés avec Claude, voir « Usage de l'intelligence artificielle ») :

- **TP2** : distribution stationnaire calculée comme vecteur propre à gauche, et vitesse d'oubli reliée à |λ₂| ;
  explication de pourquoi le PageRank normalisé par colonnes somme quand même à 1 (le test « somme = 1 » ne
  détecte pas l'erreur) ; changement de classement à d = 0,99 ; l'énoncé annonce 17 liens, la liste en contient 16.
- **TP3** : le pas 2e-3, présenté comme le meilleur sur Rosenbrock après 5000 itérations, ne converge jamais
  (il dépasse 2/L ≈ 0,001997 au minimum ; démontré sur 50 000 itérations, alors que 1,9e-3 atteint 1e-27) ;
  pas maximal tiré de la hessienne ; pas optimal 2/(L+μ) et nombre d'itérations proportionnel à κ ;
  sensibilité au point de départ dans le régime de bifurcation.

## Le projet

**Que me demandent vraiment mes abonnés ?** J'ai développé un mod Minecraft présenté dans des vidéos TikTok
qui ont dépassé le million de vues : des milliers de commentaires, impossibles à tous lire. Le projet fait
la SVD des commentaires de la vidéo la plus commentée : thèmes,
rang effectif face au bruit, choix du rang, conditionnement, puissance itérée et PageRank écrits à la main,
comparés aux bibliothèques et confrontés à mon propre étiquetage. Tout est dans
[`projet/projet.ipynb`](projet/projet.ipynb) ; présentation, lancement et résultats attendus dans
[`projet/README.md`](projet/README.md).

## Lancer

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/jupyter nbconvert --to notebook --execute --inplace tp/*/*.ipynb projet/projet.ipynb
```

## Usage de l'intelligence artificielle

J'ai utilisé l'assistant Claude (Claude Code, modèle Claude Opus 5.5) tout au long du module, pour les TP
comme pour le projet, comme un outil de travail : il écrivait le code, l'exécutait et proposait une première
rédaction ; je relisais ce qu'il produisait, je prenais les décisions et je revenais dessus quand un résultat
ne me paraissait pas juste.

- **TP1, TP2 et TP3** : réalisés avec Claude à partir des énoncés (code, exécution, première rédaction des
  réponses), relus par moi.
- **Projet** : le partage des rôles est détaillé dans
  [`projet/README.md`](projet/README.md#usage-de-lintelligence-artificielle), et étape par étape dans le JOURNAL.
- **Ce que j'ai vérifié moi-même** : voir la même section de [`projet/README.md`](projet/README.md#usage-de-lintelligence-artificielle).
