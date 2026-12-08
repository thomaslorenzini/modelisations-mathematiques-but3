# Que me demandent vraiment mes abonnés ? — SVD des commentaires TikTok

Projet du module *Modélisations mathématiques* (BUT3), réalisé seul.

## Ce que fait le projet

Sous une vidéo de mon mod Minecraft, environ 4 000 personnes ont commenté. Le projet cherche ce qu'elles
demandent vraiment, avec les outils du module, et mesure jusqu'où ces outils sont fiables :

- **SVD** de la matrice commentaires × mots : chaque vecteur singulier est un « thème » ;
- **rang effectif face au bruit** : quels thèmes dépassent ce que produirait le hasard (matrices
  mélangées, bord de Marchenko-Pastur, transition BBP) ;
- **choix du rang de la troncature** : énergie, stabilité entre deux moitiés, accord avec mon propre
  étiquetage de 200 commentaires ;
- **conditionnement** : pourquoi les thèmes dont les valeurs singulières sont proches sont instables ;
- **puissance itérée** (déflation et itération de sous-espace) écrite à la main, comparée à numpy et scipy ;
- **PageRank** sur le graphe des mots, écrit à la main, comparé à networkx et à la simple fréquence ;
- généralisation aux commentaires de 4 autres vidéos.

## Comment le lancer

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/jupyter nbconvert --to notebook --execute --inplace projet/projet.ipynb
```

(depuis la racine du dépôt ; ou ouvrir `projet/projet.ipynb` dans Jupyter et tout exécuter, environ 15 s).

Le notebook lit `donnees_publiques/corpus.npz` et redonne exactement les chiffres affichés. Ce fichier ne
contient **aucun texte, pseudo ni identifiant de commentaire** : seulement la matrice des comptes de mots
(lignes mélangées), le vocabulaire de 411 mots, les likes et les étiquettes. Les commentaires eux-mêmes,
écrits par d'autres personnes, ne sont pas publiés (voir « Données personnelles »).

## Ce qu'on doit observer

| partie du notebook | à regarder | ce qu'on doit y voir |
|---|---|---|
| 2. Spectre face au bruit | `figures/1_spectre_bruit.png` | 3 valeurs singulières au-dessus du bord du bruit ; l'analyse parallèle en compte 33 et se trompe |
| 3. Mon étiquetage et celui d'une IA | `figures/2_accord_humain_ia.png` | 62 % d'accord (κ = 0,56), 83 % quand je tranche ; désaccord concentré dans « Ambigu » / « Autre » |
| 4. Combien de thèmes | `figures/3_nombre_themes.png`, `4_conditionnement.png` | énergie sans coude ; rupture de stabilité entre 4 et 5 ; thèmes instables = valeurs singulières proches |
| 5. Doublons | `figures/5_doublons.png` | 37 % de doublons ; les thèmes stables sont faits de répétitions ; les likes mesurent la viralité |
| 6. Taille critique | `figures/6_seuil_detection.png` | ~100 commentaires pour voir 2 thèmes, ~250 pour 3 ; le modèle théorique colle pour 3 thèmes sur 4 |
| 7a. SVD à la main | `figures/7_puissance_iteree.png` | précision 10⁻¹⁵ ; itérations mesurées ≈ prévues par σ_{i+1}/σ_i |
| 7b. PageRank | `figures/8_pagerank.png` | PageRank ≈ degré (graphe non orienté) ; il favorise les commentaires longs ; autour des demandes : *available, modrinth, download* |
| 8. Autres vidéos | `figures/9_autres_videos.png` | « mod name » et « Bedrock » reviennent sur les 5 vidéos ; Knack et Galvatron sont propres à une seule |

**Résultat principal.** Trois sujets dominent au-dessus du bruit (un mème, « c'est quoi le nom du mod ? »,
la version Bedrock), et les demandes récurrentes de mon audience portent surtout sur **où et quand obtenir
le mod**, plus que sur une fonctionnalité précise. Les limites sont détaillées à la fin du notebook.

### Trois figures clés

![Spectre des commentaires face au bruit](figures/1_spectre_bruit.png)

**Seules 3 valeurs singulières dépassent le bord du bruit** (ligne rouge, plus grande valeur singulière de
matrices où les mots ont été mélangés au hasard). Ce sont les 3 sujets que l'on peut affirmer : le mème
Knack, « c'est quoi le nom du mod ? » et la version Bedrock. Au-delà, les valeurs réelles suivent le bruit.

![Thèmes de la vidéo principale retrouvés sur les autres vidéos](figures/9_autres_videos.png)

**« mod name » et « Bedrock/Java » reviennent sous les 5 vidéos**, alors que Knack et Galvatron sont
propres à la vidéo principale : les deux premiers sont des demandes de mon audience, les deux autres des
effets de contexte.

![Itérations de la puissance itérée, mesurées contre prévues](figures/7_puissance_iteree.png)

**Ma SVD écrite à la main (puissance itérée avec déflation) retrouve numpy à 10⁻¹⁵ près**, et le nombre
d'itérations de chaque composante suit la théorie, ln(tol) / 2 ln(σ_{i+1}/σ_i) : deux valeurs singulières
proches donnent un vecteur lent à calculer, la même cause qui le rend instable (conditionnement).

## Organisation

| fichier | rôle |
|---|---|
| `projet.ipynb` | **le rendu** : toutes les analyses, figures et interprétations, dans l'ordre logique |
| `JOURNAL.md` | l'histoire du projet dans l'ordre chronologique : décisions, impasses, erreurs corrigées |
| `ROADMAP.md` | la feuille de route, avec les notions du module et la conformité aux consignes |
| `corpus.py` | commentaires → matrice commentaires × mots ; export des données publiques |
| `analyses.py` | test du bruit, stabilité, plus proche centroïde, doublons, kappa de Cohen |
| `svd_maison.py` | SVD tronquée par puissance itérée (déflation, itération de sous-espace) |
| `pagerank_maison.py` | graphe de co-occurrence, matrice de transition, PageRank |
| `collecte.py` | collecte des commentaires publics, pseudonymisés dès la collecte |
| `etiqueter.py`, `categories.json` | outil web local d'étiquetage manuel et mes 10 catégories |
| `figures/` | les figures produites par le notebook |
| `donnees_publiques/corpus.npz` | données suffisantes pour tout relancer, sans texte |

Pour refaire tout depuis zéro (sur ma machine uniquement) : `python collecte.py <URL>` pour chaque vidéo,
`python etiqueter.py` pour l'étiquetage, puis `python corpus.py --exporter`.

## Données personnelles

Les commentaires sont publics mais écrits par des tiers. Les pseudos ne sont jamais enregistrés (hachage dès
la collecte), les textes bruts restent dans `data/`, exclu du dépôt, et seules des données agrégées
(comptes de mots, lignes mélangées) sont publiées. Le notebook ne cite aucun commentaire en entier en
dehors de formules courtes et génériques (« mod name? », « Lava ??? »).

## Usage de l'intelligence artificielle

Ce projet a été réalisé avec l'assistant Claude (Claude Code, modèle Claude Opus 5.5).

- **Écrit par Claude** : le code (collecte, outil d'étiquetage, analyses, implémentations de la SVD et de
  PageRank, notebook), les analyses et la plupart des textes d'interprétation, ainsi qu'une proposition
  de catégories d'étiquetage.
- **Étiquetage par Claude** : Claude a aussi étiqueté les 200 commentaires, à l'aveugle, pour comparer son
  jugement au mien (partie 3) ; ces étiquettes ne servent pas de référence.
- **Fait par moi** : le choix du sujet et des données (mes vidéos), l'étiquetage manuel des
  200 commentaires, les règles d'étiquetage, les décisions de méthode (référence humaine non corrigée,
  versions A + B pour les doublons, k = 15 avec 4 thèmes nommés sur recommandation de Claude),
  la conclusion.
- **Ce que j'ai vérifié moi-même** : *(à compléter par moi)*

Le JOURNAL signale, étape par étape, ce qui a été décidé par moi et ce qui a été proposé par Claude, ainsi
que les erreurs de Claude repérées et corrigées en cours de route.
