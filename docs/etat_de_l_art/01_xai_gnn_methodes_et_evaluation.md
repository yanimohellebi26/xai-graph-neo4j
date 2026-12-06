# État de l'art (1) — Explicabilité des GNN : méthodes et évaluation

Fiches de lecture **vérifiées** pour le projet « Peut-on expliquer une prédiction à partir d'un graphe ? »
(prédiction de liens *utilisateur – aime – film* sur un graphe MovieLens stocké dans Neo4j ; comparaison de stratégies d'explication par voisins immédiats, top-k chemins, sous-graphe contrefactuel glouton et résumés par méta-chemins).

- Date de lecture et de vérification : **3 décembre 2026**.
- Périmètre : méthodes d'explication pour GNN (fiches 1–3, 10–11), taxonomie et cadres d'évaluation (fiches 4–9), travaux courts sur le problème hors distribution et la validité de l'évaluation (fiche 12).

## Comment ces fiches ont été vérifiées

| Élément | Source réellement consultée |
|---|---|
| Métadonnées (titre, auteurs, version, commentaire de venue) | page `https://arxiv.org/abs/<id>` de chaque article |
| Texte intégral | PDF `https://arxiv.org/pdf/<id>` converti avec `pdftotext -layout` (numéros de sections, d'équations, de tables) **et** source LaTeX `https://arxiv.org/src/<id>` (formules exactes) |
| OAR (pas de version arXiv) | PDF des actes NeurIPS 2023 (`proceedings.neurips.cc`) |
| Faber et al. KDD 2021 (pas de version arXiv, ACM en accès fermé) | **résumé seulement** (API Semantic Scholar et OpenAlex) + ce qu'en disent les articles lus ici |
| DOI, volumes, pages | API Crossref et OpenAlex ; bibliographies des articles lus |
| Dépôts de code | API REST GitHub (licence, date du dernier *push*, archivage) et README, consultés le 2026-12-03 |

Conventions :

- Le marqueur littéral **`(non verifie)`** (sans accents, pour la recherche plein texte) signale tout élément qui n'a pas pu être confirmé dans une source consultée.
- « §4.2, Eq. 5, Table 2 » renvoient à la numérotation de la **version arXiv indiquée** dans la référence.
- Les citations sont reproduites mot pour mot en anglais (40 mots au plus). `[…]` remplace un appel de référence bibliographique ; les symboles mathématiques sont retranscrits en texte.
- Notation commune : $f$ ou $\Phi$ = GNN entraîné ; $G$ = graphe d'entrée ; $G_S$ = sous-graphe explicatif ; $G_{C\setminus S}$ = graphe de calcul privé de l'explication ; $y$ = étiquette réelle ; $\hat{y}$ = prédiction du modèle.

## Vérification des identifiants

| # | Article | Identifiant vérifié (version lue) | Venue vérifiée | Statut |
|---|---|---|---|---|
| 1 | GNNExplainer | arXiv:1903.03894 (v4, 13 nov. 2019) | NeurIPS 2019 (README du dépôt officiel) | correct |
| 2 | PGExplainer | arXiv:2011.04573 (v1, 9 nov. 2020) | NeurIPS 2020 (commentaire arXiv) | correct |
| 3 | SubgraphX | arXiv:2102.05152 (v2, 31 mai 2021) | ICML 2021 (commentaire arXiv) | correct |
| 4 | Survey taxonomique | arXiv:2012.15445 (v3, 1er juil. 2022) | IEEE TPAMI, DOI 10.1109/TPAMI.2022.3204236 | correct ; voir remarque ci-dessous |
| 5 | GraphFramEx | arXiv:2206.09677 (v5, 22 mai 2024) | LoG 2022, PMLR 198 (pied de page du PDF) | correct |
| 6 | GraphXAI / ShapeGGen | arXiv:2208.09339 (v2, 16 janv. 2023) | Scientific Data 10(1), article n° 144, 18 mars 2023, DOI 10.1038/s41597-023-01974-x (OpenAlex ; numéro d'article concordant avec le BibTeX du README) | correct |
| 7 | Robust Fidelity | arXiv:2310.01820 (v2, 17 mars 2024) | ICLR 2024 (en-tête du PDF) | correct |
| 8 | GInX-Eval | arXiv:2309.16223 (v2, 5 nov. 2023) | prépublication ; voir remarque | correct |
| 9 | GNNX-Bench | arXiv:2310.01794 (v3, 14 mars 2024) | ICLR 2024 (commentaire arXiv) | correct |
| 10 | CF-GNNExplainer | arXiv:2102.03322 (v4, 22 févr. 2022) | AISTATS 2022 (commentaire arXiv) | correct |
| 11 | CF² | arXiv:2202.08816 (v3, 10 mai 2022) | WWW 2022, DOI 10.1145/3485447.3511948, p. 1018–1027 | correct |
| 12a | ROAR | arXiv:1806.10758 (v3, 5 nov. 2019) | NeurIPS 2019 | correct |
| 12b | Hase et al. | arXiv:2106.00786 (v2, 27 oct. 2021) | NeurIPS 2021 | correct |
| 12c | Probing GNN Explainers | arXiv:2106.09078 (v2, 22 févr. 2022) | AISTATS 2022, PMLR 151 | correct |
| 12d | Faber et al. | **aucune version arXiv trouvée** | KDD 2021, DOI 10.1145/3447548.3467283, p. 332–341 | identifiant « arXiv:2103.xxxx » **à abandonner** |
| 12e | OAR (Fang et al.) | **aucune version arXiv trouvée** | NeurIPS 2023 (vol. 36), p. 72446–72463, DOI 10.52202/075280-3168 | à citer par DOI |

Remarques :

- **Survey (4)** : Crossref date le DOI de 2022 (pagination provisoire « 1-19 ») ; OpenAlex indique le volume 45, n° 5, mais toujours les pages 1–19. La bibliographie de GInX-Eval donne la référence définitive « IEEE Trans. Pattern Anal. Mach. Intell., 45(5):5782–5799, May 2023 » ; cette pagination et ce mois ne sont confirmés par aucune autre source consultée `(non verifie)`. « TPAMI 2022 » désigne donc la mise en ligne ; le fascicule est le n° 5 du volume 45.
- **GInX-Eval (8)** : le commentaire arXiv indique « Preprint, Submitted to ICLR2024 ». La bibliographie de Zheng et al. (fiche 7) le référence dans « XAI in Action: Past, Present, and Future Applications, 2023 » (OpenReview `w6Qnoy2RXG`). Le rattachement de cet atelier à NeurIPS 2023 est `(non verifie)` (OpenReview inaccessible : contrôle anti-robot). OpenAlex ne recense que la prépublication arXiv et un dépôt à l'ETH Research Collection (DOI 10.3929/ethz-b-000637562), sans venue publiée.
- **Faber et al. (12d)** : recherche par titre dans l'API arXiv = 0 résultat. Les deux seuls dépôts arXiv Faber + Wattenhofer portant sur l'explication sont arXiv:2010.13663 (« Contrastive Graph Neural Network Explanation », atelier GRL+ ICML 2020) et arXiv:2205.13234 (« DT+GNN »), qui sont **d'autres articles**. La page de l'auteur à l'ETH (`disco.ethz.ch/alumni/lfaber`) ne propose qu'un lien externe vers l'ACM ; Unpaywall indique « closed ».
- **OAR (12e)** : recherche par titre et par l'expression « OOD-resistant Adversarial Robustness » dans l'API arXiv = 0 résultat.

## Sommaire

1. [GNNExplainer](#f1) (Ying et al., NeurIPS 2019)
2. [PGExplainer](#f2) (Luo et al., NeurIPS 2020)
3. [SubgraphX](#f3) (Yuan et al., ICML 2021)
4. [Survey taxonomique](#f4) (Yuan, Yu, Gui, Ji, TPAMI)
5. [GraphFramEx](#f5) (Amara et al., LoG 2022)
6. [GraphXAI / ShapeGGen](#f6) (Agarwal et al., Scientific Data 2023)
7. [Robust Fidelity](#f7) (Zheng et al., ICLR 2024)
8. [GInX-Eval](#f8) (Amara, El-Assady, Ying, 2023)
9. [GNNX-Bench](#f9) (Kosan et al., ICLR 2024)
10. [CF-GNNExplainer](#f10) (Lucic et al., AISTATS 2022)
11. [CF²](#f11) (Tan et al., WWW 2022)
12. [Fiches courtes](#f12) : ROAR, Hase et al., Probing GNN Explainers, Faber et al., OAR
13. [Réponses directes aux questions Q1–Q8](#f13)
14. [Synthèse](#f14) : (a) méthodes, (b) métriques, (c) implications pour la prédiction de liens
15. [Éléments non vérifiés](#f15)

---

<a id="f1"></a>

### 1. GNNExplainer - GNNExplainer: Generating Explanations for Graph Neural Networks

- **Référence** : Rex Ying, Dylan Bourgeois, Jiaxuan You, Marinka Zitnik, Jure Leskovec. NeurIPS 2019. arXiv:1903.03894 (v4). <https://arxiv.org/abs/1903.03894>
- **Problème** : expliquer *a posteriori* la prédiction $\hat{y}$ de n'importe quel GNN à passage de messages, sans modifier ni réentraîner le modèle. Constat de départ (§3.2) : le graphe de calcul $G_c(v)$ du nœud $v$ (son voisinage à $L$ sauts) et les attributs $X_c(v)$ déterminent entièrement $\hat{y}$ ; il suffit donc de chercher l'explication dans $(G_c, X_c)$.
- **Idée / méthode** :
  - Une explication est un couple $(G_S, X_S^F)$ : un petit sous-graphe $G_S \subseteq G_c$ et un petit sous-ensemble d'attributs sélectionné par un masque $F$.
  - Objectif d'information mutuelle (Eq. 1), équivalent à minimiser l'entropie conditionnelle (Eq. 2) puisque $H(Y)$ est constant pour un modèle figé, sous la contrainte de taille $\lvert G_S\rvert \le K_M$ :

    $$\max_{G_S}\; MI\big(Y,(G_S,X_S)\big) = H(Y) - H(Y \mid G=G_S, X=X_S)$$

    $$H(Y \mid G=G_S, X=X_S) = -\,\mathbb{E}_{Y\mid G_S,X_S}\big[\log P_\Phi(Y \mid G=G_S, X=X_S)\big]$$

  - Relaxation continue : matrice d'adjacence fractionnaire $A_S \in [0,1]^{n\times n}$ avec $A_S[j,k] \le A_c[j,k]$, interprétée comme une approximation variationnelle en champ moyen de la distribution des sous-graphes, $P_{\mathcal{G}}(G_S)=\prod_{(j,k)\in G_c} A_S[j,k]$. L'inégalité de Jensen donne la borne $\min_{\mathcal{G}} H(Y \mid G=\mathbb{E}_{\mathcal{G}}[G_S], X=X_S)$ (Eq. 3–4), et $\mathbb{E}_{\mathcal{G}}[G_S]$ est remplacé par $A_c \odot \sigma(M)$ où $M \in \mathbb{R}^{n\times n}$ est le **masque appris**.
  - Variante effectivement optimisée par descente de gradient (Eq. 5, entropie croisée vers la classe à expliquer) :

    $$\min_{M}\; -\sum_{c=1}^{C} \mathbb{1}[y=c]\,\log P_\Phi\big(Y=y \mid G = A_c \odot \sigma(M),\, X = X_c\big)$$

  - Attributs (§4.2, Eq. 6–7) : $X_S^F = X_S \odot F$, appris conjointement ; reparamétrisation $X = Z + (X_S - Z)\odot F$ avec $\sum_j F_j \le K_F$, $Z$ tiré de la distribution empirique.
  - Régularisations : entropie élément par élément (pousse les masques vers 0/1), pénalité de taille (somme des éléments du masque), terme laplacien ; coefficients 0,005 (taille), 0,5 (laplacien), 0,1 (attributs) (Annexe C).
  - Extraction (Annexe C) : seuillage des poids, puis composante connexe contenant le nœud expliqué ; le seuil est le plus grand qui laisse au moins $K_M$ arêtes.
  - Extensions (§4.3–4.4) : explications multi-instances par alignement de graphes et prototype médian (Annexe A, Eq. 8) ; classification de graphes ; **prédiction de liens** : deux masques, un par extrémité du lien.
  - Coût : le nombre de paramètres à optimiser est la taille du masque, donc de $A_c(v)$ (§4.4, « Computational complexity ») ; 100 à 300 époques d'Adam (taux 0,001) **par explication**, sur un graphe de calcul de moins de 100 nœuds (Annexe C). L'article ne donne pas de complexité asymptotique ; PGExplainer (§4.3) lui attribue $O(T\lvert\mathcal{E}\rvert)$ avec $T$ époques.
- **Protocole d'évaluation** :
  - Synthétique (classification de nœuds) : BA-Shapes (graphe de Barabási-Albert de 300 nœuds + 80 motifs « maison » de 5 nœuds, $0{,}1N$ arêtes aléatoires ajoutées, 4 classes), BA-Community (union de deux BA-Shapes, 8 classes, attributs gaussiens), Tree-Cycles (arbre binaire équilibré à 8 niveaux + 80 cycles de 6 nœuds), Tree-Grid (motifs grille 3×3).
  - Réel (classification de graphes) : MUTAG (4 337 molécules), Reddit-Binary (2 000 graphes).
  - Références comparées : GRAD (gradient de la perte par rapport à l'adjacence et aux attributs) et ATT (poids d'attention d'un GAT).
  - Métrique : *explanation accuracy* = classification binaire des arêtes, les arêtes du motif servant de vérité terrain et les poids d'importance de scores (§5). $K_M$ = taille de la vérité terrain (synthétique) ou 10 (réel) ; $K_F=5$.
- **Résultats principaux** (Table 1) :

  | Méthode | BA-Shapes | BA-Community | Tree-Cycles | Tree-Grid |
  |---|---|---|---|---|
  | Att | 0,815 | 0,739 | 0,824 | 0,612 |
  | Grad | 0,882 | 0,750 | 0,905 | 0,667 |
  | GNNExplainer | 0,925 | 0,836 | 0,948 | 0,875 |

  Gain moyen annoncé : 17,1 % ; jusqu'à 43,0 % sur Tree-Grid (§5). Qualitativement (Fig. 3–5) : motifs retrouvés, groupes NO₂/NH₂ et cycle carboné sur MUTAG.
- **Limites** :
  - *Auteurs* : l'hypothèse de convexité qui justifie la relaxation ne tient pas pour un réseau de neurones (§4.1) ; $K_M$ et $K_F$ sont fixés par connaissance préalable du jeu de données (§5).
  - *Survey, §4.2.2* : les masques restent mous, d'où le problème d'« introduced evidence » ; chaque masque est optimisé isolément, sans vue globale. Table 3 du survey : Fidelity+ inférieure au hasard sur BBBP (0,1057 contre 0,1212) et proche du hasard en classification de graphes.
  - *PGExplainer* : coût par instance, pas d'usage inductif (résumé, §4.3) ; la connexité de l'explication n'est pas imposée explicitement (§4.4).
  - *SubgraphX, §3.1* : arêtes importantes non garanties connexes, interactions entre structures ignorées.
  - *CF-GNNExplainer, §6.2 et §7.3* : la taille $S$ doit être fournie ; inadapté à l'explication contrefactuelle.
  - *GNNX-Bench, Table 7* : explications les moins stables d'une graine à l'autre (Jaccard 0,46–0,47 sur Mutagenicity ; 0,28 sur Proteins ; 0,18–0,19 sur IMDB-B) ; méthode transductive donc lente (Annexe K).
  - *GraphXAI, Table 1* : exactitude (GEA) de 0,102, sous l'explication aléatoire (0,148), pour les masques de nœuds sur SG-Base.
  - *Faber et al. ; GraphFramEx, Annexe A.5* : l'évaluation par motifs synthétiques ne prouve pas que le GNN utilise ces motifs.
- **Code** : <https://github.com/RexYing/gnn-model-explainer> — Python, PyTorch (« tested with 1.3 », `INSTALLATION.md`), licence Apache-2.0, environ 1 060 étoiles, dernier *push* le 2024-08-30, non archivé (pas d'activité depuis plus de deux ans). Réimplémentations maintenues : `torch_geometric.explain.algorithm.GNNExplainer` (PyG, licence MIT, *push* du 2026-11-06) et la bibliothèque DIG.
- **Citations utiles** :
  > "We formulate GNNExplainer as an optimization task that maximizes the mutual information between a GNN's prediction and distribution of possible subgraph structures." — Abstract

  > "In practice, due to the complexity of neural networks, the convexity assumption does not hold." — §4.1

  > "When predicting a link (v_j, v_k), GNNExplainer learns two masks X_S(v_j) and X_S(v_k) for both endpoints of the link." — §4.4

---

<a id="f2"></a>

### 2. PGExplainer - Parameterized Explainer for Graph Neural Network

- **Référence** : Dongsheng Luo, Wei Cheng, Dongkuan Xu, Wenchao Yu, Bo Zong, Haifeng Chen, Xiang Zhang. NeurIPS 2020. arXiv:2011.04573 (v1). <https://arxiv.org/abs/2011.04573>
- **Problème** : GNNExplainer produit une explication optimisée séparément pour chaque instance : pas de compréhension globale du modèle, pas de généralisation à de nouvelles instances (cadre inductif), coût prohibitif sur de grands jeux de données (§1, §4.3).
- **Idée / méthode** :
  - Décomposition $G_o = G_s + \Delta G$ ($G_s$ : sous-graphe explicatif, $\Delta G$ : arêtes non pertinentes). Même objectif d'information mutuelle que GNNExplainer (Eq. 1) :

    $$\max_{G_s}\; MI(Y_o, G_s) = H(Y_o) - H(Y_o \mid G = G_s)$$

  - Hypothèse de graphe aléatoire de Gilbert : sélection des arêtes conditionnellement indépendante, $P(G)=\prod_{(i,j)\in\mathcal{E}}P(e_{ij})$ avec $e_{ij}\sim\mathrm{Bern}(\theta_{ij})$ (Eq. 2–3).
  - Astuce de reparamétrisation (*binary concrete*, Eq. 4), température $\tau$ :

    $$\epsilon \sim \mathrm{Uniform}(0,1),\qquad \hat{e}_{ij} = \sigma\big((\log\epsilon - \log(1-\epsilon) + \omega_{ij})/\tau\big)$$

  - Entropie conditionnelle remplacée par une entropie croisée, estimée par Monte-Carlo sur $K$ graphes échantillonnés (Eq. 6) :

    $$\min_{\Omega}\; -\frac{1}{K}\sum_{k=1}^{K}\sum_{c=1}^{C} P_\Phi(Y=c \mid G=G_o)\,\log P_\Phi\big(Y=c \mid G=\hat{G}_s^{(k)}\big)$$

  - **Explicateur paramétré partagé** : les logits $\Omega = g_\Psi(G_o, \mathbf{Z})$ sont produits par un MLP à partir des représentations de nœuds $\mathbf{Z}$ du GNN (Eq. 7–8) ; $\omega_{ij}=\mathrm{MLP}_\Psi([\mathbf{z}_i;\mathbf{z}_j;\mathbf{z}_v])$ pour expliquer le nœud $v$ (Eq. 10), $\omega_{ij}=\mathrm{MLP}_\Psi([\mathbf{z}_i;\mathbf{z}_j])$ pour un graphe (Eq. 11). Objectif collectif sur l'ensemble d'instances $\mathcal{I}$ (Eq. 9) :

    $$\min_{\Psi}\; -\sum_{i\in\mathcal{I}}\sum_{k=1}^{K}\sum_{c=1}^{C} P_\Phi\big(Y=c \mid G=G_o^{(i)}\big)\,\log P_\Phi\big(Y=c \mid G=\hat{G}_s^{(i,k)}\big)$$

  - Régularisations (§4.4) : norme $\ell_1$ sur $\Omega$ (taille) et entropie élément par élément ; en option, contrainte de budget $R_b=\mathrm{ReLU}(\sum_{(i,j)\in\mathcal{E}}\hat{e}_{ij}-B)$ (Eq. 12) et contrainte de connexité par entropie croisée entre arêtes adjacentes (Eq. 13), **non utilisées** dans les expériences.
  - Réglages (Annexe B) : MLP FC(#input, 64, ReLU) puis couche linéaire de sortie ; Adam, taux $3{,}0\times10^{-3}$ ; coefficient de taille 0,05, d'entropie 1,0 ; 30 époques ; température décroissant de 5,0 à 2,0.
  - Coût (§4.3) : expliquer une nouvelle instance de $\lvert\mathcal{E}\rvert$ arêtes coûte $O(\lvert\mathcal{E}\rvert)$ (une passe avant), contre $O(T\lvert\mathcal{E}\rvert)$ pour GNNExplainer ; le nombre de paramètres ne dépend pas de la taille du graphe.
- **Protocole d'évaluation** : mêmes jeux synthétiques que GNNExplainer (BA-Shapes, BA-Community, Tree-Cycles, Tree-Grid) + BA-2motifs (classification de graphes ; le texte du §5.1 annonce 800 graphes, la Table 1 en compte 1 000 — incohérence interne) + MUTAG (4 337 graphes, motifs NH₂/NO₂, graphes mutagènes seulement). GNN à trois couches. Métrique : **AUC** de la classification des arêtes (dans le motif ou non), moyenne et écart-type sur 10 répétitions ; temps d'inférence par instance (§5.3).
- **Résultats principaux** (Table 2) :

  | | BA-Shapes | BA-Community | Tree-Cycles | Tree-Grid | BA-2motifs | MUTAG |
  |---|---|---|---|---|---|---|
  | AUC GNNExplainer | 0,925 | 0,836 | 0,948 | 0,875 | 0,742 | 0,727 |
  | AUC PGExplainer | 0,963 ± 0,011 | 0,945 ± 0,019 | 0,987 ± 0,007 | 0,907 ± 0,014 | 0,926 ± 0,021 | 0,873 ± 0,013 |
  | Gain relatif | 4,1 % | 13,0 % | 4,1 % | 3,7 % | 24,7 % | 11,5 % |
  | Temps GNNExplainer (ms) | 650,60 | 696,61 | 690,13 | 713,40 | 934,72 | 409,98 |
  | Temps PGExplainer (ms) | 10,92 | 24,07 | 6,36 | 6,72 | 80,13 | 9,68 |
  | Accélération | 59× | 29× | 108× | 106× | 12× | 42× |

  Le temps de GNNExplainer inclut son réentraînement ; celui de PGExplainer exclut l'entraînement de l'explicateur (§5.3, Annexe C.1).
- **Limites** :
  - *Auteurs* : n'explique que la structure (les attributs sont écartés, §4) ; la tâche de prédiction de liens est mentionnée mais non traitée (§4.3).
  - *Survey* : n'est pas une boîte noire (colonne « Black-box » de la Table 1 : il faut les représentations internes) ; résultats originaux non reproduits — exactitude de 0,7147 (BA-Shapes) et 0,6843 (BA-Community) en Table 5, constat rapproché de l'étude de reproductibilité de Holdijk et al. (§8.3) ; Fidelity+ sous le hasard sur BA-2Motifs (0,1126 contre 0,4903, Table 3).
  - *SubgraphX, §4.5* : nécessite un entraînement sur tout le jeu de données (362 s sur BBBP).
  - *CF², §7.2* : écarté des comparaisons sur NCI1 et CiteSeer parce qu'il « requires explicit motif to generate explanations » (affirmation de ces auteurs).
  - *GInX-Eval, §4.3.2 et §4.3.4* : pas meilleur qu'une désignation aléatoire des arêtes et faible capacité d'ordonnancement.
  - *GNNX-Bench* : suffisance systématiquement inférieure aux autres méthodes (Annexe A.5), mais bonne stabilité au bruit (§4.2).
- **Code** : <https://github.com/flyingdoog/PGExplainer> — TensorFlow 2.0 (README ; l'article cite TensorFlow 2.0.0), **aucune licence déclarée** (API GitHub), 147 étoiles, dernier *push* le 2024-02-23. Le README renvoie vers l'implémentation PyTorch de PyG (`torch_geometric/explain/algorithm/pg_explainer.py`).
- **Citations utiles** :
  > "PGExplainer adopts a deep neural network to parameterize the generation process of explanations, which enables PGExplainer a natural approach to explaining multiple instances collectively." — Abstract

  > "To explain a new instance with |E| edges in the input graph, the time complexity of PGExplainer is O(|E|)." — §4.3

  > "Solutions for other tasks, such as link prediction, are similar and thus omitted." — §4.3

---

<a id="f3"></a>

### 3. SubgraphX - On Explainability of Graph Neural Networks via Subgraph Explorations

- **Référence** : Hao Yuan, Haiyang Yu, Jie Wang, Kang Li, Shuiwang Ji. ICML 2021. arXiv:2102.05152 (v2). <https://arxiv.org/abs/2102.05152>
- **Problème** : les méthodes existantes notent des nœuds ou des arêtes isolés ; les sous-graphes obtenus par post-traitement ne sont pas garantis connexes et les interactions entre structures sont ignorées. Or les sous-structures (motifs) sont l'unité naturelle et la plus intelligible (§3.1).
- **Idée / méthode** :
  - Explication = sous-graphe **connexe** de taille bornée qui maximise un score d'importance (Eq. 1) :

    $$\mathcal{G}^{*} = \arg\max_{\lvert\mathcal{G}_i\rvert \le N_{\min}} \mathrm{Score}\big(f(\cdot), \mathcal{G}, \mathcal{G}_i\big)$$

  - **Recherche arborescente Monte-Carlo (MCTS)** (§3.3) : la racine est le graphe d'entrée, chaque arête de l'arbre est une action d'élagage d'un nœud. Sélection de l'action (Eq. 2–3), avec $Q=W/C$ la récompense moyenne et $C$ le nombre de visites :

    $$a^{*} = \arg\max_{a_j} Q(\mathcal{N}_i,a_j) + U(\mathcal{N}_i,a_j),\qquad U(\mathcal{N}_i,a_j) = \lambda\,R(\mathcal{N}_i,a_j)\,\frac{\sqrt{\sum_k C(\mathcal{N}_i,a_k)}}{1+C(\mathcal{N}_i,a_j)}$$

    Mise à jour le long du chemin : $C \leftarrow C+1$, $W \leftarrow W + \mathrm{Score}(f,\mathcal{G},\mathcal{G}_\ell)$ (Eq. 4–5). L'explication est la feuille de meilleur score.
  - **Score = valeur de Shapley** du sous-graphe vu comme un seul joueur, avec $P=\{\mathcal{G}_i, v_{k+1},\dots,v_m\}$ (Eq. 6–7) :

    $$\phi(\mathcal{G}_i) = \sum_{S\subseteq P\setminus\{\mathcal{G}_i\}} \frac{\lvert S\rvert!\,(\lvert P\rvert-\lvert S\rvert-1)!}{\lvert P\rvert!}\; m(S,\mathcal{G}_i),\qquad m(S,\mathcal{G}_i) = f(S\cup\{\mathcal{G}_i\}) - f(S)$$

  - Deux approximations (§3.5) : (i) joueurs restreints au voisinage à $L$ sauts du sous-graphe, $P'$ (Eq. 8) ; (ii) échantillonnage Monte-Carlo de $T$ coalitions (Eq. 9) : $\phi(\mathcal{G}_i) \approx \frac{1}{T}\sum_{t=1}^{T}\big(f(S_t\cup\{\mathcal{G}_i\}) - f(S_t)\big)$.
  - Perturbation par **mise à zéro des attributs** des nœuds hors coalition, sans retirer les nœuds (pour ne pas bouleverser la structure).
  - Tâches (§3.6) : classification de nœuds (racine = graphe de calcul à $L$ sauts) ; **prédiction de liens** (racine = graphe de calcul à $L$ sauts des deux extrémités, qui ne sont jamais masquées).
  - Réglages (§4.1, §4.6) : $M=20$ itérations de MCTS, $T=100$ tirages, $\lambda\in\{5,10\}$, GNN à 3 couches ; élagage limité à $k=12$ nœuds candidats par ordre de degré (Low2high ou High2low).
- **Protocole d'évaluation** : MUTAG (188 graphes), BBBP (2 039), Graph-SST2 (70 042), BA-2Motifs (1 000), BA-Shape (1 graphe de 700 nœuds) (Table 1) ; modèles GCN, GAT, GIN. Références : GNNExplainer, PGExplainer, MCTS_GNN (MCTS noté directement par la prédiction du GNN). Métriques (Annexe A, Eq. 10–11), calculées avec un masque dur de nœuds $M_i$ et occlusion par attributs nuls :

  $$\mathrm{Fidelity} = \frac{1}{N}\sum_{i=1}^{N}\big(f(G_i)_{y_i} - f(\hat{G}_i)_{y_i}\big),\qquad \mathrm{Sparsity} = \frac{1}{N}\sum_{i=1}^{N}\Big(1-\frac{\lvert M_i\rvert}{\lvert G_i\rvert}\Big)$$

  Les méthodes sont comparées à niveaux de Sparsity voisins (§4.4).
- **Résultats principaux** :
  - Fidelity supérieure aux références dans cinq expériences sur six ; légèrement sous PGExplainer sur BA-Shape (GCN) (Fig. 5, §4.4).
  - Coût par graphe, 50 graphes de BBBP de 24,96 nœuds en moyenne (Table 2) :

    | | MCTS* (Shapley exact sur $P'$) | MCTS† (Monte-Carlo sur $P$) | SubgraphX | GNNExplainer | PGExplainer |
    |---|---|---|---|---|---|
    | Temps | > 10 heures | 865,4 ± 1,6 s | 77,8 ± 3,8 s | 16,2 ± 0,2 s | 0,02 s (entraînement 362 s) |
    | Fidelity | N/A | 0,53 | 0,55 | 0,19 | 0,18 |

  - Stratégies d'élagage (Table 3) : Low2high 107,24 s et Fidelity 0,66149 ; High2low 21,52 s et 0,61046.
- **Limites** :
  - *Auteurs* : plus lent que GNNExplainer et PGExplainer, coût jugé « reasonable and acceptable » (§4.5) ; la stratégie High2low peut manquer l'optimum (§4.6).
  - *Survey, §4.2.2* : coût de calcul élevé dû à l'exploration MCTS. Table 5 : ses explications ne se convertissent pas en masques d'arêtes mous, d'où son exclusion des mesures d'exactitude et de stabilité.
  - *GNNX-Bench, Annexe A.4* : passage à l'échelle limité (environ 26,5 heures pour 435 graphes de Mutagenicity), d'où une évaluation restreinte aux graphes de test.
  - *GraphXAI* : meilleur en exactitude et fidélité sur ShapeGGen (Table 1 : GEA 0,324, GEF 0,254) mais instable (GES 0,745) et très faible sur Fluoride-Carbonyl (GEA 0,008, Table 5).
- **Code** : intégré à DIG, <https://github.com/divelab/DIG> (dossier `dig/xgraph/SubgraphX` d'après la Table K de GNNX-Bench) — PyTorch + PyTorch Geometric, licence GPL-3.0, environ 2 000 étoiles, dernier *push* le 2024-07-15.
- **Citations utiles** :
  > "Our work represents the first attempt to explain GNNs via identifying subgraphs explicitly and directly." — Abstract

  > "It is noteworthy that we only perturb the node features instead of removing the nodes from the input graph because graphs are very sensitive to structural changes" — §3.5

  > "for link prediction tasks, the explanation target is the prediction of a single link (v_i, v_j). Then the root of the search tree corresponds to the L-hop computation graph of node v_i and v_j." — §3.6

---

<a id="f4"></a>

### 4. Survey - Explainability in Graph Neural Networks: A Taxonomic Survey

- **Référence** : Hao Yuan, Haiyang Yu, Shurui Gui, Shuiwang Ji. IEEE Transactions on Pattern Analysis and Machine Intelligence, DOI 10.1109/TPAMI.2022.3204236 (vol. 45, n° 5 d'après OpenAlex ; p. 5782–5799, mai 2023 d'après la seule bibliographie de GInX-Eval, `(non verifie)` par ailleurs). arXiv:2012.15445 (v3). <https://arxiv.org/abs/2012.15445>
- **Problème** : pas de traitement unifié des méthodes d'explication pour GNN, ni de banc d'essai standard (jeux de données, métriques) pour les comparer.
- **Idée / méthode** — une taxonomie, des jeux de données, des métriques, une bibliothèque :
  - **Deux niveaux** (§3) : *instance-level* (explication dépendante de l'entrée) et *model-level* (comportement général ; seul XGNN, par génération de graphes, §5).
  - **Quatre familles au niveau instance** (§4) :

    | Famille | Principe | Méthodes citées |
    |---|---|---|
    | Gradients / features (§4.1) | gradients ou cartes d'activation utilisés comme importance | SA, Guided BP, CAM, Grad-CAM |
    | Perturbation (§4.2) | un générateur de masque est guidé par la variation de la prédiction | GNNExplainer, PGExplainer, ZORRO, GraphMask, Causal Screening, SubgraphX |
    | Substitut (§4.3) | modèle simple ajusté sur un voisinage local de l'instance | GraphLime, RelEx, PGM-Explainer |
    | Décomposition (§4.4) | le score de sortie est redistribué couche par couche jusqu'à l'entrée | LRP, Excitation BP, GNN-LRP (importance de **marches**) |

  - Trois types de masques (§4.2.1) : mous (valeurs dans $[0,1]$, différentiables mais sujets au problème d'« introduced evidence »), discrets (0/1, non différentiables), discrets approchés (reparamétrisation de type Gumbel-Softmax).
  - Analyse comparative (§6, Table 1) selon sept critères : Type, Learning, Task, Target, Black-box, Flow, Design. Méthodes traitant le GNN en **boîte noire** (entrées/sorties seulement) : XGNN, GraphLime, PGM-Explainer, GNNExplainer, ZORRO, Causal Screening, RelEx — ainsi que SubgraphX dans la Table 1.
  - Jeux de données (§7.1) : synthétiques (BA-shapes, BA-Community, Tree-Cycle, Tree-Grids, BA-2Motifs) ; trois jeux de graphes de sentiment construits par les auteurs (Graph-SST2, Graph-SST5, Graph-Twitter : analyseur Biaffine, plongements BERT de dimension 768) ; molécules (MUTAG, BBBP, Tox21).
  - **Métriques (§7.2)**, avec $m_i$ un masque dur d'importance, $1-m_i$ son complément, $\hat{y}_i=\arg\max f(\mathcal{G}_i)$ :

    $$\mathrm{Fidelity}+^{acc} = \frac{1}{N}\sum_{i=1}^{N}\Big(\mathbb{1}(\hat{y}_i=y_i) - \mathbb{1}(\hat{y}_i^{\,1-m_i}=y_i)\Big)\quad(1)\qquad \mathrm{Fidelity}+^{prob} = \frac{1}{N}\sum_{i=1}^{N}\Big(f(\mathcal{G}_i)_{y_i} - f(\mathcal{G}_i^{\,1-m_i})_{y_i}\Big)\quad(2)$$

    $$\mathrm{Fidelity}-^{acc} = \frac{1}{N}\sum_{i=1}^{N}\Big(\mathbb{1}(\hat{y}_i=y_i) - \mathbb{1}(\hat{y}_i^{\,m_i}=y_i)\Big)\quad(3)\qquad \mathrm{Fidelity}-^{prob} = \frac{1}{N}\sum_{i=1}^{N}\Big(f(\mathcal{G}_i)_{y_i} - f(\mathcal{G}_i^{\,m_i})_{y_i}\Big)\quad(4)$$

    $$\mathrm{Sparsity} = \frac{1}{N}\sum_{i=1}^{N}\Big(1-\frac{\lvert m_i\rvert}{\lvert M_i\rvert}\Big)\quad(5)$$

    Fidelity+ : plus haut = mieux (retirer l'explication fait chuter la prédiction). Fidelity− : plus bas = mieux (l'explication seule suffit). Sparsity : plus haut = explication plus petite.
    Attention : le texte précise « $y_i$ is the original prediction of graph $i$ » ; la fidélité y est donc mesurée par rapport à la prédiction initiale du modèle, ambiguïté que GraphFramEx lève en distinguant deux « focus » (fiche 5).
  - *Stability* (§7.2.3) : perturber légèrement le graphe sans changer la prédiction, puis comparer les explications (plus bas = plus stable). *Accuracy* (§7.2.4) : comparaison à la vérité terrain des jeux synthétiques (exactitude, F1, ROC-AUC). *Contrastivity* et *Consistency* sont écartées des métriques recommandées (§7.2.5).
- **Protocole d'évaluation** (§8) : six jeux (Graph-SST2, Graph-SST5, Graph-Twitter, BBBP, BA-2Motifs, BA-Shapes) ; méthodes SubgraphX, Grad-CAM, GNN-GI, GNNExplainer, PGExplainer, GNN-LRP, DeepLift, et une **désignation aléatoire** d'importance des arêtes comme référence (inspirée de ROAR). Fidélité en version probabilité, à Sparsity fixée (0,7 ; 0,6 pour BA-Shapes). Exactitude = AUC-ROC entre importance des arêtes et masque du motif (BA-shapes, BA-Community). Stabilité (§8.4) : deux nœuds de bruit attachés au voisinage à $L$ sauts, 10 perturbations par nœud ; score = valeur absolue de la variation moyenne d'exactitude.
- **Résultats principaux** :
  - Tables 3 et 4 — Fidelity+ / Fidelity− (un astérisque = moins bon que l'aléatoire) :

    | Méthode | Graph-Twitter | Graph-SST2 | Graph-SST5 | BBBP | BA-2Motifs | BA-Shapes |
    |---|---|---|---|---|---|---|
    | Random | 0,1342 / 0,2825 | 0,0915 / 0,2745 | 0,1419 / 0,2961 | 0,1212 / 0,2168 | 0,4903 / 0,5394 | 0,1884 / 0,2567 |
    | SubgraphX | 0,2836 / −0,1085 | 0,3152 / −0,0288 | 0,2351 / −0,0298 | 0,4521 / −0,0169 | 0,8642 / 0,0686 | 0,3171 / −0,0792 |
    | Grad-CAM | 0,2418 / −0,0245 | 0,2414 / −0,0069 | 0,2118 / 0,0987 | 0,2036 / 0,0456 | 0,6112 / 0,2529 | N/A |
    | GNN-GI | 0,2593 / −0,0715 | 0,2571 / 0,0147 | 0,2031 / 0,0951 | 0,3051 / 0,0039 | 0,0466* / 0,5193 | 0,1723* / 0,1318 |
    | GNNExplainer | 0,1452 / 0,1848 | 0,0953 / 0,1992 | 0,1441 / 0,2471 | 0,1057* / 0,1647 | 0,4972 / 0,5337 | 0,2925 / −0,0017 |
    | PGExplainer | 0,1704 / 0,0887 | 0,1889 / 0,0852 | 0,1854 / 0,1543 | 0,1464 / 0,1183 | 0,1126* / 0,0227 | 0,2015 / 0,0658 |
    | GNN-LRP | 0,1931 / 0,2060 | 0,1363 / 0,1919 | 0,1813 / 0,2164 | 0,0860* / 0,1746 | 0,5125 / 0,4314 | 0,3386 / −0,0026 |
    | DeepLift | 0,2336 / −0,0382 | 0,2454 / −0,0183 | 0,1924 / 0,0674 | 0,3039 / −0,0002 | 0,2156* / 0,4179 | 0,0411* / 0,2790* |

  - Table 5 — Exactitude / Stabilité : BA-shapes : GNN-GI 0,8369 / 0,1361 ; GNNExplainer 0,8786 / 0,1721 ; PGExplainer 0,7147 / 0,0522 ; GNN-LRP 0,9243 / 0,1872 ; DeepLift 0,5698 / 0,0432. BA-Community : 0,8291 / 0,1723 ; 0,9194 / 0,1820 ; 0,6843 / 0,1177 ; 0,8357 / 0,1239 ; 0,4190 / 0,0842.
  - Lecture des auteurs (§8.1–8.4) : SubgraphX domine nettement ; les méthodes « à flux » (GNN-GI, GNN-LRP) font mieux que GNNExplainer et PGExplainer ; ces deux derniers ne sont bons qu'en classification de nœuds ; les méthodes à forte exactitude ont aussi une instabilité plus forte, le score de stabilité se lisant comme une barre d'erreur de l'exactitude. Recommandation : SubgraphX partout, GNNExplainer et PGExplainer seulement en classification de nœuds, GNN-GI et GNN-LRP seulement sur données réelles.
- **Limites** :
  - *Auteurs* : la vérité terrain synthétique n'est qu'une approximation (§8.3) ; l'exactitude est inapplicable aux données réelles (§7.2.4) ; le bon niveau de perturbation pour la stabilité est difficile à choisir (§7.2.3) ; Fidelity et Sparsity sont fortement corrélées, d'où la comparaison à Sparsity égale (§7.2.5). L'analyse comparative ne couvre que la classification de nœuds et de graphes (§6).
  - *Zheng et al. (fiche 7), GInX-Eval (fiche 8), OAR (fiche 12e)* : Fidelity+ et Fidelity− évaluent le modèle sur des sous-graphes hors distribution.
  - *GraphFramEx, §2* : les références simples (distance, PageRank) et les méthodes à gradient y sont omises ; seule la transformation par Sparsity est envisagée.
  - *GInX-Eval, §4.3.3 et §5* : ses auteurs présentent leurs résultats (méthodes à gradient peu informatives après réentraînement) comme contraires à ceux de ce survey.
- **Code** : bibliothèque DIG, <https://github.com/divelab/DIG> (banc d'essai dans `benchmarks/xgraph`) — PyTorch + PyTorch Geometric (versions 1.6.0 et 1.6.1 citées au §9), licence GPL-3.0, environ 2 000 étoiles, dernier *push* le 2024-07-15 ; fournit Fidelity+, Fidelity− et Sparsity.
- **Citations utiles** :
  > "Hence, to fairly compare different explanation methods, we suggest comparing their Fidelity+ scores with the same level of Sparsity scores." — §7.2.5

  > "However, soft masks are suffered from the “introduced evidence” problem […] that any non-zero or non-one value in the mask may introduce new semantic meaning or new noise to the input graph" — §4.2.1

  > "Finally, it is noteworthy that the ground truths in synthetic datasets are only reasonable approximations of the ground truths instead of real ground truths." — §8.3

---

<a id="f5"></a>

### 5. GraphFramEx - GraphFramEx: Towards Systematic Evaluation of Explainability Methods for Graph Neural Networks

- **Référence** : Kenza Amara, Rex Ying, Zitao Zhang, Zhihao Han (orthographié « Zhichao Han » dans le PDF), Yinan Shan, Ulrik Brandes, Sebastian Schemm, Ce Zhang. Learning on Graphs Conference (LoG 2022), PMLR 198 ; également atelier New Frontiers in Graph Learning (NeurIPS 2022) d'après le commentaire arXiv. arXiv:2206.09677 (v5). <https://arxiv.org/abs/2206.09677>
- **Problème** : les méthodes d'explication sont évaluées sur quelques jeux synthétiques inadaptés (« type 1 », ceux de GNNExplainer), avec des métriques différentes d'un article à l'autre, sans mesure du temps de calcul et presque toujours sur des GNN très précis ; les classements obtenus ne se transposent pas aux graphes réels (§1, Table 1).
- **Idée / méthode** — un protocole paramétré par trois « besoins utilisateur » et un score unique :
  - Cadre (§3) : classification de nœuds ; une explication est un masque d'arêtes $\mathbf{M}_E$ (parfois un masque d'attributs $\mathbf{M}_{NF}$) appliqué au graphe de calcul $G_C$ : $\mathbf{A}_S=\mathbf{M}_E\odot\mathbf{A}$. On note $\hat{y}^{G_S}$ la prédiction sur le sous-graphe explicatif et $\hat{y}^{G_{C\setminus S}}$ la prédiction sur son complément.
  - **Aspect 1, focus** (§4.1) : *phenomenon* = expliquer l'étiquette **réelle** $y$ (le phénomène dans les données, les prédictions du modèle étant ignorées) ; *model* = expliquer l'étiquette **prédite** $\hat{y}$ (la logique du GNN).
  - **Aspect 2, nature du masque** : masque **mou** $\mathbf{M}_E^{soft}\in[0,1]^{M\times M}$, utilisé tel quel (arêtes pondérées par leur importance) ; masque **dur** $\mathbf{M}_E^{hard}\in\{0,1\}^{M\times M}$, obtenu après transformation en mettant à 1 toute valeur positive.
  - **Aspect 3, transformation du masque** (Annexe A.7) :
    - *sparsity* : on retire au moins X % des arêtes, en gardant les (100 − X) % de plus fortes valeurs ; la taille de l'explication dépend du jeu de données ;
    - *threshold* : on garde les arêtes de valeur supérieure à $\tau\in[0,1]$ ; la taille dépend de la méthode ;
    - *topk* : on garde les $k$ plus fortes valeurs (variantes orientée et non orientée) ; taille absolue identique quels que soient le jeu et la méthode — **stratégie retenue**.
  - **Fidélité** (§4.2 ; quatre variantes en Annexe A.4) :

    | | Focus *phenomenon* | Focus *model* |
    |---|---|---|
    | $fid_+^{acc}$ | $\frac{1}{N}\sum_i \big\lvert \mathbb{1}(\hat{y}_i=y_i)-\mathbb{1}(\hat{y}_i^{G_{C\setminus S}}=y_i)\big\rvert$ | $1-\frac{1}{N}\sum_i \mathbb{1}(\hat{y}_i^{G_{C\setminus S}}=\hat{y}_i)$ |
    | $fid_-^{acc}$ | $\frac{1}{N}\sum_i \big\lvert \mathbb{1}(\hat{y}_i=y_i)-\mathbb{1}(\hat{y}_i^{G_S}=y_i)\big\rvert$ | $1-\frac{1}{N}\sum_i \mathbb{1}(\hat{y}_i^{G_S}=\hat{y}_i)$ |
    | $fid_+^{prob}$ | $\frac{1}{N}\sum_i \big(f(G_C)_{y_i}-f(G_{C\setminus S})_{y_i}\big)$ | $\frac{1}{N}\sum_i \big\lvert f(G_C)_{\hat{y}_i}-f(G_{C\setminus S})_{\hat{y}_i}\big\rvert$ |
    | $fid_-^{prob}$ | $\frac{1}{N}\sum_i \big(f(G_C)_{y_i}-f(G_S)_{y_i}\big)$ | $\frac{1}{N}\sum_i \big\lvert f(G_C)_{\hat{y}_i}-f(G_S)_{\hat{y}_i}\big\rvert$ |

    Les résultats de l'article utilisent la version à indicatrices (jugée adaptée à la classification ; la version probabiliste est dite plus appropriée à la régression).
  - **Typologie** : explication *suffisante* si $fid_-\approx 0$ (les auteurs rapportent $1-fid_-$) ; *nécessaire* si $fid_+\approx 1$ (proche du contrefactuel) ; *caractérisation* si les deux.
  - **Score de caractérisation** (Eq. 1), moyenne harmonique pondérée de $fid_+$ et $1-fid_-$, avec $w_+,w_-\in[0,1]$ et $w_++w_-=1$ ; poids égaux $w_+=w_-=0{,}5$ dans les expériences (§5.1, Fig. 2) :

    $$charact = \frac{w_+ + w_-}{\dfrac{w_+}{fid_+}+\dfrac{w_-}{1-fid_-}} = \frac{(w_+ + w_-)\times fid_+\times(1-fid_-)}{w_+\cdot(1-fid_-)+w_-\cdot fid_+}$$

  - Autres agrégats évoqués : aire sous la courbe Fid+ / (1 − Fid−), Fid+@K et (1 − Fid−)@K. *Efficiency* : score de caractérisation rapporté au temps moyen de calcul d'un masque.
- **Protocole d'évaluation** (§5.1, Annexe B) :
  - Jeux : synthétiques de type 1 (BA-House, BA-Grid, Tree-Cycle, Tree-Grid, BA-Bottle) ; dix graphes réels (Cora, CiteSeer, PubMed, Chameleon, Squirrel, Actor, Facebook, Cornell, Texas, Wisconsin) ; graphe de transactions eBay (288 853 nœuds, 1 225 808 arêtes, 3 081 transactions frauduleuses).
  - Modèle : GCN par défaut ; GAT et GIN en annexe.
  - Douze explicateurs : Random, Distance, PageRank personnalisé, Saliency (SA), Integrated Gradient (IG), Grad-CAM, Occlusion, GNNExplainer, Basic GNNExplainer (arêtes seules), PGExplainer, PGM-Explainer, SubgraphX.
  - 100 nœuds de test expliqués, 5 graines ; topk avec $k\in\{1,5,10,15,20,25,50,100\}$, $k=10$ par défaut ; quatre configurations (phenomenon ou model × masque dur ou mou). Les masques de nœuds sont convertis en masques d'arêtes (moyenne de l'importance des deux extrémités).
- **Résultats principaux** (présentés sous forme de figures ; pas de table de valeurs) :
  - Graphes réels (§5.2.1, Fig. 3) : Saliency a le meilleur score de caractérisation global et est aussi la plus efficiente (rapport entre ce score et le temps de calcul d'un masque) ; plus généralement, les méthodes gradient/feature devancent les méthodes par perturbation. Pour expliquer le modèle avec un masque dur, Occlusion obtient le meilleur score mais est $10^4$ fois plus lente que Saliency.
  - Type d'explication : la plupart des méthodes fournissent de bonnes explications suffisantes ; très peu en fournissent de nécessaires — seules Saliency, Distance et Occlusion dépassent un $fid_+$ de 0,6 dans au moins une configuration. Pour la suffisance, Occlusion, Grad-CAM et PageRank sont de meilleurs choix.
  - Prédictions erronées (§5.2.2, Fig. 4) : baisse générale des scores ; Saliency est la seule méthode capable d'expliquer la logique du modèle quand il se trompe.
  - Compromis (§5.2.4, Fig. 6) : Saliency est inférieure à Occlusion sur Wisconsin, Actor et Facebook en focus *model* ; aucune méthode ne domine sur toutes les dimensions.
  - Jeux synthétiques (§5.2.4, Fig. 7–8) : le **PageRank personnalisé** donne les explications les plus exactes, le meilleur compromis temps/performance et le meilleur score de caractérisation, mais échoue sur les graphes réels ; à l'inverse Saliency a l'une des exactitudes les plus faibles sur tous les jeux synthétiques.
  - eBay (§5.3, Fig. 9) : GNNExplainer est de loin la plus efficace, avec des explications à la fois suffisantes et nécessaires ; dans ce cas les méthodes par perturbation devancent les méthodes structurelles et à gradient.
  - Autres architectures (Annexe C.3, Fig. 13, Cora) : les écarts les plus forts concernent Fidelity− ; les résultats sont plus cohérents pour Fidelity+.
  - Variance faible sur les 5 graines (Annexe C.1).
- **Limites** :
  - *Auteurs* : périmètre restreint à la classification de nœuds, aux arêtes et à des poids positifs sur des entités existantes (§3, §6) ; l'étude des propriétés des masques est préliminaire, aucune règle générale n'est établie (Annexe C.2) ; stabilité et équité sont laissées en critères optionnels (§2).
  - *Constat de lecture* : l'article justifie la transformation topk mais ne commente pas quantitativement l'effet de $k$ ; seule la Fig. 13 trace la fidélité en fonction de $k$.
  - *Zheng et al., §4* : le problème hors distribution des sous-graphes explicatifs y est ignoré. *GInX-Eval* (même première autrice) : la fidélité classe les méthodes de façon incohérente et, après réentraînement, les méthodes à gradient ne sont plus informatives.
  - *GNNX-Bench, Annexe J* : aucun explicateur contrefactuel ; avec GraphXAI, seuls GNNExplainer, PGExplainer et SubgraphX sont couverts parmi les méthodes par perturbation.
- **Code** : <https://github.com/GraphFramEx/graphframex> — PyTorch (≥ 1.5.0) + PyTorch Geometric (README), **aucune licence déclarée**, 50 étoiles, dernier *push* le 2024-04-08. Site cité par l'article : <https://graphframex.ivia.ch/>, inaccessible le 2026-12-03 depuis le poste de consultation (en HTTPS, certificat ne correspondant pas au nom d'hôte ; en HTTP, réponse 404). Le module `torch_geometric.explain` de PyG (licence MIT, maintenu) reprend explicitement ce cadre : `explanation_type` ∈ {`model`, `phenomenon`}, seuillage `hard` / `topk` / `topk_hard`, métriques `fidelity`, `characterization_score` (poids par défaut 0,5 / 0,5) et `fidelity_curve_auc`.
- **Citations utiles** :
  > "We found that personalized PageRank has the best performance for synthetic benchmarks, but gradient-based methods outperform for tasks with complex graph structure. However, none dominates the others on all evaluation dimensions and there is always a trade-off." — Abstract (PDF v5)

  > "Too small explanations omit important elements and will not be sufficient, while too big explanations contain irrelevant nodes and edges and will not be necessary." — §4.1

  > "we claim here that accuracy is not the right evaluation metric as it is limited to datasets where we have ground-truth explanations and in these very rare cases, we strongly question their "ground-truth" quality." — Annexe A.5

---

<a id="f6"></a>

### 6. GraphXAI / ShapeGGen - Evaluating Explainability for Graph Neural Networks

- **Référence** : Chirag Agarwal, Owen Queen, Himabindu Lakkaraju, Marinka Zitnik. Scientific Data 10(1), article n° 144 (2023), DOI 10.1038/s41597-023-01974-x. arXiv:2208.09339 (v2). <https://arxiv.org/abs/2208.09339>
- **Problème** : les jeux de données existants n'ont pas de vérité terrain d'explication, ou une vérité terrain peu fiable : explications redondantes ou non uniques, GNN faible qui utilise une autre logique, explications triviales retrouvées par une référence aléatoire (Introduction, en s'appuyant sur Faber et al.).
- **Idée / méthode** :
  - **ShapeGGen**, générateur de graphes synthétiques avec vérité terrain : $\mathcal{G}=\mathrm{ShapeGGen}(\mathcal{S}, N_s, p, n_s, K, n_f, n_i, s_f, c_f, \phi, \eta, L)$ (section Methods). Ce que chaque paramètre fait varier :

    | Paramètre | Propriété contrôlée |
    |---|---|
    | $\mathcal{S}$ | motif planté (« house », « triangle ») = forme et taille de l'explication de référence |
    | $N_s$, $n_s$ | nombre et taille attendue des sous-graphes, donc taille du graphe ; un grand $n_s$ donne une distribution de degrés à queue longue |
    | $p$ | probabilité de connexion entre sous-graphes, donc longueur moyenne des plus courts chemins |
    | $K$ | nombre de classes |
    | $n_f$, $n_i$ | nombre d'attributs et nombre d'attributs informatifs (masque de référence sur les attributs) |
    | $s_f$, $c_f$ | séparation des classes et nombre de grappes par classe (difficulté de la tâche sur les attributs) |
    | $\phi\in[0,1]$ | bruit sur l'attribut protégé = corrélation attribut protégé / étiquette (équité) ; $\phi=0{,}5$ : corrélation nulle |
    | $\eta$ | coefficient d'homophilie ($\eta>0$ homophile, $\eta<0$ hétérophile) |
    | $L$ | nombre de couches du GNN = rayon du voisinage sur lequel l'explication de référence est définie |

  - Génération : $N_s$ sous-graphes construits par attachement préférentiel autour d'un motif (tailles tirées selon une loi de Poisson), reliés entre eux de sorte que chaque nœud ait de 1 à $K$ motifs dans son voisinage ; étiquette = nombre de motifs dans le voisinage à 1 saut, moins un (Eq. 7) ; attributs par modèle à variables latentes (`make_classification`) ; optimisation de l'homophilie (Algorithme 3).
  - Vérité terrain triple, sur le voisinage à $L$ sauts : masque de nœuds, masque d'attributs, masque d'arêtes (Eq. 8).
  - **GraphXAI** : bibliothèque regroupant chargeurs de données, explicateurs, métriques et visualisation. Jeux fournis : SG-Base, SG-Heterophilic, SG-Unfair, SG-SmallEx, SG-MoreInform, SG-LessInform, BA-Shapes ; MUTAG (1 768 graphes), Benzene (12 000), Fluoride-Carbonyl (8 671), Alkane-Carbonyl (1 125 dans le texte, 4 326 dans la Table 7 — incohérence interne) ; German credit, Recidivism, Credit defaulter (sans vérité terrain).
- **Protocole d'évaluation** : huit explicateurs — Grad, GradCAM, GuidedBP, Integrated Gradients, GNNExplainer, PGExplainer, SubgraphX, PGMExplainer — plus trois explications aléatoires de référence. GIN à trois couches (dimension cachée 16) et GCN. Sélection des top-$k$ éléments avec $k=25\,\%$. Métriques (section Results, Eq. 1–6), $\mathbf{M}^g$ = masque de référence, $\mathbf{M}^p$ = masque prédit :

  $$\mathrm{JAC}(\mathbf{M}^g,\mathbf{M}^p)=\frac{TP}{TP+FP+FN},\qquad \mathrm{GEA}(\zeta,\mathbf{M}^p)=\max_{\mathbf{M}^g\in\zeta}\mathrm{JAC}(\mathbf{M}^g,\mathbf{M}^p)$$

  $$\mathrm{GEF}(f,\mathcal{S}_u,\mathcal{S}_{u'}) = 1-\exp\big(-\mathrm{KL}(f(\mathcal{S}_u)\,\Vert\,f(\mathcal{S}_{u'}))\big)$$

  $$\mathrm{GES}(\mathbf{M}^p_{\mathcal{S}_u},\mathbf{M}^p_{\mathcal{S}_{u'}})=\max_{\mathcal{S}_{u'}\in\mathcal{B}(\mathcal{S}_u)} D(\mathbf{M}^p_{\mathcal{S}_u},\mathbf{M}^p_{\mathcal{S}_{u'}})$$

  $$\mathrm{GECF}(\mathbf{M}^p,\mathbf{M}^p_s)=D(\mathbf{M}^p,\mathbf{M}^p_s),\qquad \mathrm{GEGF}=\big\lvert \mathrm{SP}(\hat{\mathbf{y}}_{\mathcal{K}})-\mathrm{SP}(\hat{\mathbf{y}}_{\mathcal{K}}^{\mathbf{E}_u})\big\rvert$$

  - **GEA** (exactitude, ↑) : indice de Jaccard, maximisé sur l'ensemble $\zeta$ des explications de référence valides.
  - **GEF** (*in*fidélité, ↓) : $\mathcal{S}_{u'}$ est le sous-graphe masqué qui ne garde que les top-$k$ éléments de l'explication.
  - **GES** (*in*stabilité, ↓) : $D$ = distance cosinus ; $\mathcal{B}(\mathcal{S}_u)$ = voisinage de perturbations pour lesquelles le comportement du modèle est inchangé (même étiquette et $\lVert\mathcal{L}_{\mathcal{S}_u}-\mathcal{L}_{\mathcal{S}_{u'}}\rVert_p\le\delta$).
  - **GECF** : écart entre l'explication et celle du contrefactuel où l'attribut protégé est modifié. **GEGF** : écart de parité statistique (SP) entre les prédictions du modèle et celles obtenues avec les seuls éléments de l'explication.
- **Résultats principaux** :
  - SG-Base, masques de nœuds, GIN (Table 1) :

    | Méthode | GEA ↑ | GEF ↓ | GES ↓ | GECF ↓ | GEGF ↓ |
    |---|---|---|---|---|---|
    | Random | 0,148 | 0,579 | 0,920 | 0,763 | 0,023 |
    | Grad | 0,193 | 0,392 | 0,806 | 0,159 | 0,039 |
    | GradCAM | 0,222 | 0,452 | 0,263 | 0,010 | 0,020 |
    | GuidedBP | 0,194 | 0,557 | 0,432 | 0,067 | 0,021 |
    | IG | 0,142 | 0,545 | 0,727 | 0,110 | 0,021 |
    | GNNExplainer | 0,102 | 0,534 | 0,431 | 0,233 | 0,027 |
    | PGMExplainer | 0,133 | 0,541 | 0,984 | 0,791 | 0,096 |
    | PGExplainer | 0,194 | 0,557 | 0,217 | 0,009 | 0,029 |
    | SubgraphX | 0,324 | 0,254 | 0,745 | 0,241 | 0,035 |

  - SubgraphX : explications 145,95 % plus exactes et 64,80 % moins infidèles que les autres méthodes ; PGExplainer : 35,35 % moins instable que la moyenne ; les masques de nœuds sont plus fiables que les masques d'arêtes et d'attributs ; la fidélité est meilleure sur graphes synthétiques que réels (Results, Tables 1–5).
  - Homophilie (Fig. 4) : explications 55,98 % plus fidèles quand la vérité terrain est homophile plutôt qu'hétérophile.
  - Taille de l'explication de référence (Fig. 5) : GEF moyen de 0,7476 sur les grandes explications (« house ») ; les explications sur motif « triangle » sont 59,98 % moins infidèles.
  - Équité (Fig. 6) : les explicateurs ne préservent pas l'équité contrefactuelle.
  - Attributs (Table 4, Fig. 7) : l'explicateur Gradient a la meilleure fidélité, à 0,001 seulement de l'aléatoire ; l'infidélité augmente quand les attributs informatifs se raréfient.
  - Molécules réelles (Table 5) : Integrated Gradients a l'infidélité la plus basse sur les trois jeux (0,443 ; 0,182 ; 0,174) ; les GEA restent très bas (au mieux 0,371 pour SubgraphX sur Benzene).
- **Limites** :
  - *Auteurs* : données réelles surtout moléculaires ; un seul modèle génératif (sans échelle), d'autres générateurs aléatoires étant annoncés (Discussion) ; stabilité et équité non applicables aux molécules (légende de la Table 5).
  - *Zheng et al., §4 ; OAR, §4* : GEF nourrit le modèle avec un sous-graphe masqué sans quantifier le décalage de distribution.
  - *GInX-Eval* : conclusions sur les méthodes à gradient contredites après réentraînement.
  - *GNNX-Bench, Annexe J* : pas d'explicateurs contrefactuels.
- **Code** : <https://github.com/mims-harvard/GraphXAI> — paquet Python `graphxai`, PyTorch (`torch==1.10.2` dans `requirements.txt`), licence MIT, 214 étoiles, dernier *push* le 2024-05-22. Données : Harvard Dataverse, DOI 10.7910/DVN/KULOS8. La métrique GEF est aussi disponible dans PyG (`torch_geometric.explain.metric.unfaithfulness`).
- **Citations utiles** :
  > "We find that GNN explainers produce 55.98% more faithful explanations when ground-truth explanations are homophilic than when ground-truth explanations are heterophilic" — Results, « Analyzing homophilic vs. heterophilic ground-truth explanations »

  > "existing GNN explanation methods fail on graphs with larger ground-truth explanations and cannot generate explanations that preserve the fairness properties of the underlying GNN model." — Discussion

  > "node explanation masks are more reliable than edge- and node feature explanation masks" — Results, « Benchmarking GNN explainers on synthetic and real-world graphs »

---

<a id="f7"></a>

### 7. Robust Fidelity - Towards Robust Fidelity for Evaluating Explainability of Graph Neural Networks

- **Référence** : Xu Zheng, Farhad Shirani, Tianchun Wang, Wei Cheng, Zhuomin Chen, Haifeng Chen, Hua Wei, Dongsheng Luo. ICLR 2024. arXiv:2310.01820 (v2). <https://arxiv.org/abs/2310.01820> ; page du projet <https://trustai4s-lab.github.io/fidelity>
- **Problème** : $Fid_+$, $Fid_-$ et $Fid_\Delta$ supposent que le modèle prédit correctement sur le sous-graphe explicatif seul et sur son complément. Or ces graphes tronqués sont hors de la distribution d'entraînement (sur MUTAG, l'explication NO₂ ne compte que 2 arêtes) : on ne sait plus si la chute de prédiction vient de l'information retirée ou du décalage de distribution (§1).
- **Idée / méthode** :
  - **Cadre informationnel** (§2.1) : une fonction d'explication $\Psi$ associe à un graphe $\overline{G}$ un sous-graphe ; une bonne explication est une statistique (presque) suffisante, $I(Y;\overline{G}\mid \mathbb{1}_{\Psi(\overline{G})})\approx 0$, et petite. Tâche $(s,\kappa)$-explicable (Déf. 2) et classifieur $(s,\zeta)$-explicable (Déf. 3, avec $\widehat{Y}$ à la place de $Y$) ; le Théorème 1 relie les deux notions, par exemple $\kappa' \le \zeta + h_b(\epsilon)+\epsilon\log(\lvert\mathcal{Y}\rvert-1)$ pour un classifieur $\epsilon$-précis.
  - Une mesure de fidélité de substitution est **bien comportée** si elle ordonne les explications comme l'information mutuelle (Déf. 4, Eq. 3).
  - Mesures usuelles (Eq. 4), où $\widehat{P}$, $\widehat{P}^+$, $\widehat{P}^-$ sont les distributions données par $f(\overline{G})$, $f(\overline{G}-\Psi(\overline{G}))$ et $f(\Psi(\overline{G}))$ :

    $$Fid_+ \triangleq \mathbb{E}\big(\widehat{P}(Y)-\widehat{P}^{+}(Y)\big),\qquad Fid_- \triangleq \mathbb{E}\big(\widehat{P}(Y)-\widehat{P}^{-}(Y)\big),\qquad Fid_\Delta \triangleq Fid_+ - Fid_-$$

  - **Argument théorique sur le décalage de distribution** (§3.2.1) : un classifieur de faible erreur n'est proche de $P_{Y\mid\overline{G}}$ que sur les réalisations *typiques* de $\overline{G}$ ; $\overline{G}-\Psi(\overline{G})$ et $\Psi(\overline{G})$ ne sont pas typiques (on n'observe presque jamais l'explication isolée), donc $\widehat{P}^{+}$ et $\widehat{P}^{-}$ approchent mal les vraies lois conditionnelles et $Fid_+$, $Fid_-$, $Fid_\Delta$ ne sont pas bien comportées. $Fid_\Delta$ ne l'est que dans un cas particulier (tâche déterministe, classifieur parfaitement explicable : Proposition 2). Contre-exemple analytique (Annexe B) : une explication asymptotiquement optimale obtient $Fid_\Delta\to 0$ alors qu'une explication aléatoire obtient $2q-1>0$ dès que $q>1/2$.
  - **Fidélité robuste** (§3.2.2, Eq. 5–6). Fonction d'échantillonnage $E_\alpha$ : chaque arête est conservée indépendamment avec probabilité $\alpha$ et effacée avec probabilité $1-\alpha$.

    $$Fid_{\alpha_1,+} \triangleq \mathbb{E}\big(\widehat{P}(Y)-\widehat{P}^{\alpha_1,+}(Y)\big),\qquad \widehat{P}^{\alpha_1,+}\ \text{donnée par}\ f\big(\overline{G}-E_{\alpha_1}(\Psi(\overline{G}))\big)$$

    $$Fid_{\alpha_2,-} \triangleq \mathbb{E}\big(\widehat{P}(Y)-\widehat{P}^{\alpha_2,-}(Y)\big),\qquad \widehat{P}^{\alpha_2,-}\ \text{donnée par}\ f\big(E_{\alpha_2}(\overline{G}-\Psi(\overline{G}))+\Psi(\overline{G})\big)$$

    $$Fid_{\alpha_1,\alpha_2,\Delta} \triangleq Fid_{\alpha_1,+}-Fid_{\alpha_2,-}$$

    Lecture : pour $Fid_{\alpha_1,+}$ on ne retire du graphe qu'une fraction $\alpha_1$ des arêtes de l'explication ; pour $Fid_{\alpha_2,-}$ on garde l'explication et on lui rajoute une fraction $\alpha_2$ des arêtes hors explication. $(\alpha_1,\alpha_2)=(1,0)$ redonne les mesures d'origine ; $(0,1)$ supprime le problème hors distribution mais la mesure vaut toujours 0.
  - **Échantillonnage en pratique** (Annexe C, Algorithmes 1–2) : pour chaque graphe, $M$ tirages aléatoires i.i.d. d'un sous-ensemble d'arêtes (de l'explication pour $Fid_{\alpha_1,+}$, du complément pour $Fid_{\alpha_2,-}$) ; on moyenne $f(\overline{G}_i)_{y_i}-f(\cdot)_{y_i}$ sur les $M$ tirages puis sur les graphes. Valeurs utilisées : $\alpha_1 = 1-\alpha_2 = 0{,}1$, soit $\alpha_1=0{,}1$ et $\alpha_2=0{,}9$ (§5.1), et $M=50$ (« default setting », Annexe F.4).
  - Garantie (Proposition 3) : dans un modèle à motifs où la précision du classifieur décroît avec la distance à l'ensemble typique, $Fid_{\alpha_1,\alpha_2,\Delta}$ est bien comportée avec $\alpha_1 = k/(2n^2)$ et $\alpha_2 = 1-k/(2n^2)$, sous des conditions asymptotiques.
  - Variante à base d'exactitude (Annexe F.7) : l'article écrit les formules classiques $Fid_+^{(acc)}$ et $Fid_-^{(acc)}$ puis indique que les versions robustes se construisent « in a similar way », sans les écrire ; elles ne sont donc pas retranscrites ici `(non verifie)`.
- **Protocole d'évaluation** — c'est la **métrique** qui est validée, pas un explicateur (§5.1) :
  - Jeux avec motifs de référence : Tree-Cycles, Tree-Grid (nœuds), BA-2motifs, MUTAG (graphes) ; modèles GCN et GIN.
  - Explications candidates de qualité contrôlée $\Psi_{\beta_1,\beta_2}$ : on retire une proportion $\beta_1$ des arêtes du motif de référence et on ajoute une proportion $\beta_2$ d'arêtes hors motif, $\beta_1,\beta_2\in\{0;\,0{,}1;\,0{,}3;\,0{,}5;\,0{,}7;\,0{,}9\}$, 10 candidats par combinaison.
  - Étalon : **distance d'édition** au motif de référence. Pour chaque $\beta_2$, coefficient de **Spearman** entre la métrique et la distance d'édition, puis moyenne.
- **Résultats principaux** :
  - Table 1 — corrélation de Spearman avec la distance d'édition (idéal : −1 pour les mesures « + » et « Δ », +1 pour les mesures « − ») :

    | Modèle | Jeu | $Fid_+$ | $Fid_{\alpha_1,+}$ | $Fid_-$ | $Fid_{\alpha_2,-}$ | $Fid_\Delta$ | $Fid_{\alpha_1,\alpha_2,\Delta}$ | AUC |
    |---|---|---|---|---|---|---|---|---|
    | GCN | Tree-Cycles | 0,229 | −0,990 | −0,210 | 0,990 | 0,105 | −0,990 | −1,000 |
    | GCN | Tree-Grid | 0,095 | −1,000 | 0,457 | 1,000 | −0,781 | −1,000 | −1,000 |
    | GCN | BA-2motifs | −0,924 | −1,000 | 0,819 | 1,000 | −0,990 | −1,000 | −1,000 |
    | GCN | MUTAG | −0,190 | −1,000 | −0,276 | 1,000 | −0,105 | −1,000 | −1,000 |
    | GIN | Tree-Cycles | 0,200 | −1,000 | −0,229 | 1,000 | −0,286 | −1,000 | −1,000 |
    | GIN | Tree-Grid | 1,000 | 1,000 | −1,000 | −0,993 | 1,000 | 1,000 | −1,000 |
    | GIN | BA-2motifs | −0,838 | −1,000 | 0,905 | 1,000 | −1,000 | −1,000 | −1,000 |
    | GIN | MUTAG | −1,000 | −1,000 | 0,886 | 1,000 | −0,990 | −1,000 | −1,000 |

    Les mesures d'origine ont des corrélations de signe variable ; les mesures robustes sont presque parfaitement alignées, sauf pour GIN sur Tree-Grid où toutes échouent.
  - Effet de $\alpha$ (Annexe F.1) : $\alpha_1$ et $\alpha_2$ balayés dans $\{0{,}1;\,0{,}3;\,0{,}5;\,0{,}7;\,0{,}9\}$ ; l'alignement est fort pour $(0{,}1;\,0{,}9)$ et se dégrade quand $\alpha_1$ augmente ou $\alpha_2$ diminue ; sur Tree-Cycles la corrélation de $Fid_{\alpha_1,+}$ devient positive dès $\alpha_1>0{,}2$.
  - Analyse de distribution (Annexe F.3, BA-2motifs) : dans l'espace latent d'un auto-encodeur, sous-graphes explicatifs et compléments sont nettement décalés par rapport aux graphes d'origine ; la divergence KL est faible pour $\alpha_1$ petit et $\alpha_2$ grand.
  - Stabilité de l'estimateur (Annexe F.4) : scores moyens stables pour $M$ de 10 à 100. Surcoût (Table 3, GCN, en secondes) : 1,06 → 13,34 (Tree-Cycles) ; 3,77 → 64,44 (Tree-Grid) ; 2,98 → 48,97 (BA-2motifs) ; 56,91 → 302,38 (MUTAG).
  - Étude de cas (Annexe F.6, Table 4, BA-2motifs) : explication de référence contre explication adverse à distance d'édition 10. Mesures d'origine : $Fid_\Delta$ = 0,024 contre 0,042 (l'adverse est préférée à tort). Mesures robustes : 0,167 contre −0,095.
- **Limites** :
  - *Auteurs* : la fidélité ignore la taille de l'explication (le graphe entier obtient le score optimal trivial), défaut que la métrique robuste ne corrige pas (§5.1) ; échec avec GIN sur Tree-Grid ; cadre propre aux explications par sous-graphe, extension à d'autres domaines non triviale (Annexe D) ; analyse menée sous la Condition 1 (§3.1).
  - *Constats de lecture* : surcoût d'un facteur 4 à 17 environ (rapports calculés à partir de la Table 3, GCN et GIN) ; validation sur quatre jeux à motifs seulement ; $\alpha_1$, $\alpha_2$ et $M$ sont des hyperparamètres à choisir. Choix de conception assumé (§1) : le modèle expliqué est traité en boîte noire et n'est jamais réentraîné, à l'inverse de ROAR et de GInX-Eval.
  - Travaux concurrents cités (§4) : OAR (fiche 12e) et GInX-Eval (fiche 8) ; aucun des articles lus ici ne critique cette métrique.
- **Code** : <https://github.com/AslanDing/Fidelity>, redirigé vers `AslanDing/Robust-Fidelity` — Python, PyTorch (1.12.1 d'après l'Annexe E), **aucune licence déclarée**, 12 étoiles, dernier *push* le 2025-06-03 ; le dossier `tools` contient la métrique seule (README).
- **Citations utiles** :
  > "The reason is due to potential distribution shifts when subgraphs are removed in computing these fidelity measures." — Abstract

  > "For instance, in many applications, it is very unlikely or impossible to observe the explanation graph in isolation" — §3.2.1

  > "In the extreme case, with the whole input graph as the explanation, fidelity measures achieve the trivial optimal scores. This limitation is inherent and cannot not solved with the proposed metrics." — §5.1 (*sic*)

---

<a id="f8"></a>

### 8. GInX-Eval - GInX-Eval: Towards In-Distribution Evaluation of Graph Neural Network Explanations

- **Référence** : Kenza Amara, Mennatallah El-Assady, Rex Ying. Prépublication arXiv:2309.16223 (v2, 5 nov. 2023), « Submitted to ICLR2024 » ; référencée dans l'atelier « XAI in Action: Past, Present, and Future Applications » (2023) par la bibliographie de Zheng et al. ; rattachement de l'atelier à NeurIPS 2023 `(non verifie)`. <https://arxiv.org/abs/2309.16223>
- **Problème** : les scores de fidélité (*faithfulness*) évaluent des explications hors distribution ; on ne peut pas distinguer l'effet de l'importance réelle des arêtes de celui du décalage introduit par leur retrait (§1, §3.2).
- **Idée / méthode** — transposer ROAR (fiche 12a) aux graphes :
  - Fidélité critiquée (Eq. 1–2), présentée comme la forme $fid_-^{prob}$ :

    $$fid = \big\lvert p(f(h(G))=y)-p(f(G)=y)\big\rvert,\qquad \mathrm{Faithfulness} = 1-\frac{1}{N}\sum_{i=1}^{N}\big\lvert p(f(h(G_i))=y_i)-p(h(G_i)=y_i)\big\rvert$$

    (le second terme de l'Eq. 2 est imprimé $p(h(G_i)=y_i)$ ; d'après l'Eq. 1 il s'agit vraisemblablement de $p(f(G_i)=y_i)$).
  - **Deux modes de retrait des arêtes** (§3.1) : sélection **dure** (les arêtes sont réellement retirées, le nombre d'arêtes et de nœuds diminue, la connexité peut être rompue) ; sélection **molle** (le poids de l'arête est mis à zéro, la structure et les indices sont conservés).
  - **Protocole de réentraînement** (§3.3, Annexe B.3) : (1) générer les explications de l'explicateur $h$ pour tous les graphes ; (2) ordonner les arêtes par poids ; (3) pour chaque niveau de dégradation $t$, retirer la fraction $t$ des arêtes les mieux classées dans les graphes d'entraînement **et** de test ; (4) **affiner** (*fine-tune*) le GNN pré-entraîné sur le nouveau jeu d'entraînement ; (5) l'évaluer sur le nouveau jeu de test.
  - **Score GInX** (Eq. 3), $\chi$ étant la fonction de retrait (dure ou molle) des top-$t$ arêtes :

    $$\mathrm{GInX}(t) = 1-\mathrm{TestAcc}(t) = 1-\frac{1}{N_{test}}\sum_{i=0}^{N_{test}} \mathbb{1}\big(f(G_i\setminus\chi(h(G_i),t))=y_i\big)$$

    Plus il est proche de 1, plus les arêtes retirées étaient informatives pour le modèle.
  - **Métrique d'ordonnancement : EdgeRank** (Eq. 4) :

    $$\mathrm{EdgeRank} = \sum_{t=0;\,0{,}1;\,\dots;\,0{,}8} (1-t)\times\big(\mathrm{GInX}(t+0{,}1)-\mathrm{GInX}(t)\big)$$

    Élevé quand les gains d'information surviennent tôt, c'est-à-dire quand les arêtes les plus informatives sont classées en tête.
  - Fractions de retrait : pas de 0,1. Le texte du §3.3 et l'Algorithme annoncent $t\in[0{,}1;\,\dots;\,1]$, la Fig. 1 $t\in[0{,}1;\,\dots;\,0{,}9]$, l'Annexe B.4 dix affinages pour $t\in[0;\,0{,}1;\,\dots;\,0{,}9]$ (formulations non concordantes). Affinage : 200 époques avec arrêt anticipé, cinq graines (Annexe B.4).
  - Seuil de comparaison (§4.3.3) : seuil *critique* d'une méthode = proportion de valeurs non nulles de ses masques ; seuil *optimal* du jeu $t^*=\min_m t^c_m$, pris au plus près de la parcimonie des explications de référence (Table 1 : 0,3 pour BA-2Motifs, 0,1 pour BA-HouseGrid, 0,2 pour Benzene, 0,3 pour MNISTbin, 0,1 pour MUTAG ; 0,3 fixé arbitrairement pour BBBP).
- **Protocole d'évaluation** (§4) : classification de graphes sur BA-2Motifs, BA-HouseGrid (nouveau, 2 000 graphes), MUTAG, Benzene, BBBP (sans vérité terrain), MNISTbin ; modèles GIN et GAT (GAT écarté sur les deux jeux synthétiques : exactitude 0,428 et 0,512, Table 3). Explicateurs non génératifs : Occlusion, Saliency, Integrated Gradient, Grad-CAM, GNNExplainer, PGMExplainer, SubgraphX ; génératifs : PGExplainer, GSAT, GraphCFE (CLEAR), D4Explainer, RCExplainer. Estimateurs de base : **Random** (importance uniforme), **Truth** (explication de référence), **Inverse** (poids $1-w_{ij}$, pire cas).
- **Résultats principaux** :
  - **Fidélité contre exactitude** (§4.1, Fig. 3) — trois observations : la fidélité n'est pas cohérente (1) avec l'exactitude (AUC) : Truth n'obtient qu'environ 0,5 de fidélité sur tous les jeux sauf Benzene, Inverse est le meilleur sur MNISTbin, Random le meilleur sur BA-2Motifs ; (2) d'un jeu de données à l'autre ; (3) entre retrait dur et retrait mou.
  - **Validation du protocole** (§4.2, Fig. 4, BA-HouseGrid) : sans affinage, même l'estimateur Inverse dégrade le modèle ; avec GInX-Eval, Inverse ne dégrade pas, Truth chute dès 10 % d'arêtes retirées, Random à partir de 20 %.
  - Ampleur (§4.3.1) : dégradation de l'ordre de $10^{-1}$ en retrait dur contre $10^{-2}$ en retrait mou ; les modèles sont remarquablement robustes sur données réelles (hausse maximale du score GInX de 30 %, sur Benzene).
  - **Méthodes pas meilleures que l'aléatoire** (§4.3.2) : GradCAM, Integrated Gradient, Occlusion, RCExplainer et PGExplainer. Sur tous les jeux sauf Benzene, Random dégrade le modèle presque autant que Truth.
  - Au seuil optimal (§4.3.3, Fig. 7) : sauf sur Benzene, les méthodes à gradient et Occlusion ont les plus petits scores GInX ; GNNExplainer, PGMExplainer, GSAT et D4Explainer sont au niveau de Random et Truth.
  - **EdgeRank** (§4.3.4, Fig. 8) : méthodes à gradient et Occlusion mauvaises ; RCExplainer et PGExplainer ordonnent mal (sauf sur BA-HouseGrid) ; PGMExplainer, GNNExplainer, GraphCFE et D4Explainer sont bonnes sur les deux scores.
  - **Relation fidélité ↔ GInX** : les deux classements se contredisent. La fidélité place toujours les méthodes à gradient et Occlusion devant GNNExplainer et PGMExplainer (Fig. 3) ; GInX fait l'inverse (§4.3.3), à rebours du survey (fiche 4) et de GraphXAI (fiche 6).
  - Retrait mou (Annexes A.3, C.2) : après 90 % d'arêtes retirées sur MUTAG, l'exactitude avec Truth baisse de 10 % en mou contre 28 % en dur ; le retrait dur est donc préféré.
  - Coût (Table 4) : un affinage dure de 23,9 s à 290,7 s selon le jeu et le modèle.
- **Limites** :
  - *Auteurs* : coût du réentraînement ; l'outil n'est pas proposé comme métrique systématique mais comme outil de validation (§1, §5). La hausse du score n'est pas linéaire car les arêtes sont redondantes ou corrélées (§3.3, Annexe C.1).
  - *Héritées de ROAR* (ROAR §3 ; Hase et al. §4 ; Zheng et al. §1) : le modèle évalué après affinage n'est plus exactement le modèle expliqué ; l'évaluation est agrégée sur un jeu entier et ne note pas une explication individuelle ; elle suppose de pouvoir réentraîner le modèle.
  - *Constats de lecture* : classification de graphes uniquement ; Random étant souvent aussi dégradant que Truth, le pouvoir discriminant est limité ; l'Annexe B.5 affirme que seules les méthodes génératives font mieux que l'aléatoire, ce qui contredit les §4.3.2–4.3.4.
- **Code** : <https://github.com/k-amara/GInX-Eval> — PyTorch + PyTorch Geometric (torch-geometric 2.3.0 et Torch 1.9.1 d'après l'Annexe B.6), licence GPL-2.0, 2 étoiles, dernier *push* le 2023-10-31 (aucune activité depuis trois ans). Le PDF arXiv renvoie encore à un dépôt anonymisé.
- **Citations utiles** :
  > "it is unclear if a high faithfulness score comes from the fact that the edge is important or from the distribution shift induced by the edge removal" — §1

  > "We observe that a random edge modification removes more informative edges than GradCAM, Integrated Gradient, Occlusion, RCExplainer, and PGExplainer. Therefore, those methods are not better than Random." — §4.3.2

  > "Due to the computation cost of re-training, GInX-Eval is not meant to be used systematically but is designed as a validation tool for new metrics." — §5

---

<a id="f9"></a>

### 9. GNNX-Bench - GNNX-BENCH: Unravelling the Utility of Perturbation-based GNN Explainers through In-depth Benchmarking

- **Référence** : Mert Kosan, Samidha Verma, Burouj Armgaan, Khushbu Pahwa, Ambuj Singh, Sourav Medya, Sayan Ranu. ICLR 2024. arXiv:2310.01794 (v3). <https://arxiv.org/abs/2310.01794>
- **Problème** : les évaluations publiées manquent de diversité ; aucune étude ne compare les explicateurs contrefactuels, ni ne mesure la stabilité au bruit, à l'aléa d'optimisation et à l'architecture du GNN, ni la faisabilité des contrefactuels (§1).
- **Idée / méthode** — banc d'essai des méthodes **par perturbation**, sept factuelles et quatre contrefactuelles :
  - Raisonnement factuel (Déf. 1, Eq. 1) et contrefactuel (Déf. 2, Eq. 2) :

    $$\mathcal{G}_S = \arg\min_{\mathcal{G}'\subseteq\mathcal{G},\ \Phi(\mathcal{G})=\Phi(\mathcal{G}')} \lVert\mathcal{A}(\mathcal{G}')\rVert,\qquad \mathcal{G}^{*} = \arg\min_{\mathcal{G}'\in\mathbb{G},\ \Phi(\mathcal{G})\neq\Phi(\mathcal{G}')} dist(\mathcal{G},\mathcal{G}')$$

  - **Explicateurs évalués** : factuels — GNNExplainer, PGExplainer, TAGExplainer, GEM, SubgraphX (Table 1), plus CF² et RCExplainer réglés en mode purement factuel (paramètre de compromis à 1) ; contrefactuels — RCExplainer, CF² ($\alpha=0$), CF-GNNExplainer (classification de nœuds seulement), CLEAR (Table 2).
  - **Métriques** (Table 3), $\mathcal{R}^i=\mathcal{G}-\mathcal{G}_S^i$ étant le graphe résiduel, $\Phi_S$ et $\Phi_R$ des modèles réentraînés sur les explications seules et sur les résidus :

    $$\mathrm{Sufficiency} = \frac{\sum_{i=1}^{\lvert\mathbb{G}\rvert}\mathbb{1}\big(\Phi(\mathcal{G}_S^i)=\Phi(\mathcal{G}^i)\big)}{\lvert\mathbb{G}\rvert},\qquad \mathrm{Necessity} = \frac{\sum_{i=1}^{\lvert\mathbb{G}\rvert}\mathbb{1}\big(\Phi(\mathcal{R}^i)\neq\Phi(\mathcal{G}^i)\big)}{\lvert\mathbb{G}\rvert}$$

    $$\mathrm{Stability}(\mathcal{E}_X,\mathcal{E}'_X) = \frac{\lvert\mathcal{E}_X\cap\mathcal{E}'_X\rvert}{\lvert\mathcal{E}_X\cup\mathcal{E}'_X\rvert},\qquad \mathrm{Reproducibility}^{+} = \frac{ACC(\Phi_S)}{ACC(\Phi)},\qquad \mathrm{Reproducibility}^{-} = \frac{ACC(\Phi_R)}{ACC(\Phi)}$$

    La suffisance doit être haute pour une explication factuelle et **basse** pour un contrefactuel (§3). S'y ajoutent la taille de l'explication, la parcimonie (Annexe G) et la **faisabilité**.
- **Protocole d'évaluation** :
  - Jeux (Table 4) — classification de graphes : Mutagenicity, Proteins, IMDB-B, AIDS, MUTAG, NCI1, Graph-SST2, DD, REDDIT-B, ogbg-molhiv ; classification de nœuds (contrefactuel) : Tree-Cycles, Tree-Grid, BA-Shapes. GNN de base : GCN à 3 couches, 20 dimensions cachées ; découpage 80/10/10 (Annexe A).
  - Taille contrôlée en gardant les arêtes de plus fort score (tailles 1 à 10).
  - **Protocoles de stabilité** — similarité = **indice de Jaccard entre ensembles d'arêtes** de l'explication d'origine et de l'explication obtenue après variation :

    | Variation | Modalités |
    |---|---|
    | Bruit topologique (§4.2, Fig. 3) | ajout de $X\in\{1,\dots,5\}$ arêtes « négatives » tirées au hasard (paires de nœuds auparavant non reliées) ; jeux Mutagenicity, Proteins, IMDB-B, AIDS |
    | Aléa d'optimisation (Table 7) | trois instances de l'explicateur (graines 1, 2, 3) sur le même GNN ; taille fixée à 10 |
    | Architecture (Table 8) | GAT, GIN, GraphSAGE comparés à l'explication obtenue sur GCN ; taille fixée à 10 |
    | Bruit sur les attributs (Annexe C) | $X\,\%\in\{10,20,30,40,50\}$ de nœuds perturbés ; attributs continus (Proteins) : $f_x+\Delta\times\sigma_f$ avec $\Delta\sim[-0{,}1;\,0{,}1]$ ; attributs discrets : remplacement par un attribut tiré au hasard |
    | Attaque adverse topologique (Annexe C, Fig. H) | bascules d'arêtes (*flip count* de 1 à 5) visant toute paire de nœuds, et non les seules arêtes absentes |

    Pour les contrefactuels, les méthodes inductives (RCExplainer, CLEAR) sont entraînées sans bruit et appliquées aux graphes bruités ; la méthode transductive CF² est réoptimisée (Annexe C.2).
  - **Faisabilité** (§4.4, Annexe A.7) : sur molécules, comparaison du nombre de graphes connexes dans le jeu de test et parmi les contrefactuels proposés, avec test de significativité.
- **Résultats principaux** :
  - Suffisance factuelle (§4.1, Fig. 2) : aucune méthode ne domine sur tous les jeux ; RCExplainer et GNNExplainer sont recommandés. La suffisance n'est pas monotone avec la taille (nature combinatoire du problème).
  - Contrefactuel, classification de graphes (Table 5) : RCExplainer est le meilleur mais sa suffisance reste élevée — 0,91 sur AIDS (aucun contrefactuel trouvé pour environ 90 % des graphes), 0,96 sur Proteins, 0,4 sur Mutag et Mutagenicity — pour une taille d'environ 1 arête. CLEAR atteint 0,84 sur AIDS mais avec 164,9 modifications en moyenne.
  - Contrefactuel, classification de nœuds (Table 6) : CF-GNNExplainer — suffisance 0,5 / 0,09 / 0,37, taille 1,03 / 1,42 / 1,37, exactitude 100 / 92,70 / 91,5 % (Tree-Cycles / Tree-Grid / BA-Shapes) — devance CF² ($\alpha=0$) sauf en suffisance sur BA-Shapes (0,25), ce qui contredit l'article CF².
  - **Stabilité au bruit** (§4.2, Fig. 3) : les méthodes inductives sont plus stables que les transductives (CF², GNNExplainer) ; la stabilité est plus mauvaise sur le jeu le plus dense, IMDB-B ; RCExplainer et PGExplainer sont les plus stables. L'attaque adverse dégrade davantage que le bruit aléatoire.
  - **Stabilité entre graines** (Table 7) : RCExplainer de 0,70 à 0,97 ; GNNExplainer de 0,18 à 0,80 (environ 0,46 sur Mutagenicity). La qualité reste pourtant stable : plusieurs explications de qualité comparable coexistent.
  - **Stabilité entre architectures** (Table 8) : coefficients de Jaccard systématiquement bas — c'est l'objectif le plus difficile ; le meilleur explicateur change selon le jeu.
  - **Nécessité et reproductibilité** (§4.3, Annexes D–E) : nécessité faible, croissante avec la taille, plus basse sur les grands graphes (Proteins, IMDB-B). Reproducibility⁺ n'atteint pas 1 avec peu d'arêtes ; Reproducibility⁻ reste proche de 1 même après retrait des arêtes jugées cruciales.
  - **Faisabilité** (Table L) : nombre de contrefactuels connexes attendu / observé — Mutagenicity : 233,05 / 70 pour RCExplainer et 206,65 / 0 pour CF² ($p<0{,}00001$) ; AIDS : 17,6 / 8 ($p<0{,}00001$) et 1,76 / 0 ($p=0{,}0001$) ; Mutag : écarts non significatifs ($p=0{,}55$ et $0{,}13$).
  - Analyse visuelle (Annexe F) : une bonne performance statistique ne coïncide pas toujours avec le jugement d'experts (des chimistes préfèrent l'explication de CF², plus grande, à celle de RCExplainer).
  - Recommandations (Annexe K) : contrefactuel — RCExplainer (graphes), CF-GNNExplainer (nœuds) ; factuel — RCExplainer en inductif, GNNExplainer en transductif ; les méthodes transductives sont lentes.
- **Limites** :
  - *Auteurs* : SubgraphX n'est évalué que sur les graphes de test faute de passage à l'échelle (Annexe A.4) ; CLEAR sort en erreur mémoire sur plusieurs jeux ; besoin de jeux réels annotés (§4.5).
  - *Zheng et al., §4* : suffisance et nécessité sont calculées en soumettant au GNN le sous-graphe explicatif ou le résidu, sans traitement du problème hors distribution.
  - *Constat de lecture* : périmètre limité aux méthodes par perturbation et aux tâches de classification de nœuds et de graphes.
- **Code** : <https://github.com/Armagaan/gnn-x-bench>, redirigé vers `idea-iitd/gnn-x-bench` — PyTorch 1.11.0 + PyTorch Geometric 2.1.0 (README), licence GPL-3.0, 13 étoiles, dernier *push* le 2024-04-19.
- **Citations utiles** :
  > "Nonetheless, our study reveals that all algorithms are affected by stability issues when faced with noisy data." — Abstract

  > "Furthermore, the stability is worse on denser datasets of IMDB-B since due to the presence of more edges, the search space of explanation is larger." — §4.2

  > "even without the factual explanation, the GNN model predicted accurately on the residual graph. This suggests that explainers only capture specific signals learned by the GNN and do not encompass all underlying data signals." — §5

---

<a id="f10"></a>

### 10. CF-GNNExplainer - CF-GNNExplainer: Counterfactual Explanations for Graph Neural Networks

- **Référence** : Ana Lucic, Maartje ter Hoeve, Gabriele Tolomei, Maarten de Rijke, Fabrizio Silvestri. AISTATS 2022. arXiv:2102.03322 (v4). <https://arxiv.org/abs/2102.03322>
- **Problème** : les explicateurs existants renvoient un sous-graphe pertinent pour la prédiction, mais ne disent pas **comment la prédiction pourrait changer**. On cherche la perturbation minimale du graphe qui fait basculer la prédiction (§1).
- **Idée / méthode** :
  - **Définition formelle du contrefactuel** (§4) : pour une instance $x$ et un classifieur $f$, un exemple contrefactuel $\bar{x}$ vérifie $f(x)\neq f(\bar{x})$ ; l'exemple optimal $\bar{x}^{*}$ minimise une distance $d(x,\bar{x})$ et l'**explication contrefactuelle** optimale est $\Delta^{*}_x=\bar{x}^{*}-x$. Sur un graphe : $\bar{v}=(\bar{A}_v,x)$, où $\bar{A}_v$ est obtenue en **supprimant des arêtes** de $A_v$, matrice d'adjacence du voisinage à $\ell$ sauts du nœud $v$, de sorte que $f(v)\neq f(\bar{v})$.
  - Fonction objectif (Eq. 1), $\beta$ réglant le compromis :

    $$\mathcal{L} = \mathcal{L}_{pred}(v,\bar{v}\mid f,g) + \beta\,\mathcal{L}_{dist}(v,\bar{v}\mid d)$$

  - Perturbation (§5.1–5.2) : $\bar{A}_v = P\odot A_v$ avec $P$ binaire, obtenu en seuillant à 0,5 la sigmoïde d'une matrice réelle $\hat{P}$ (initialisée à des 1 : toutes les arêtes sont gardées). Le modèle générateur $g$ reprend les poids $W$ de $f$ et n'a pour paramètre que $P$ (Eq. 4, cas d'un GCN à une couche) :

    $$g(A_v,X_v,W;P) = \mathrm{softmax}\Big[\bar{D}_v^{-1/2}\,(P\odot A_v+I)\,\bar{D}_v^{-1/2}\,X_v W\Big]$$

  - Pertes (§5.3, Eq. 5) : log-vraisemblance négative, active tant que la prédiction n'a pas changé ; $\mathcal{L}_{dist}$ = nombre d'arêtes supprimées (divisé par 2 pour un graphe non orienté). Le gradient est pris par rapport à $\hat{P}$.

    $$\mathcal{L}_{pred}(v,\bar{v}\mid f,g) = -\,\mathbb{1}\big[f(v)=f(\bar{v})\big]\cdot\mathcal{L}_{NLL}\big(f(v),g(\bar{v})\big)$$

  - Algorithme 1 : $K$ itérations ; à chaque itération, on teste le candidat seuillé sur $f$ et on conserve le contrefactuel valide de plus petite distance.
  - **Complexité** (§5.5) : $O(KN^2)$, $N$ = nombre de nœuds du voisinage, $K$ = nombre d'itérations. Réglages retenus (§6.4) : SGD, $K=500$, $\beta=0{,}5$, taux 0,1.
- **Protocole d'évaluation** (§6) : Tree-Cycles, Tree-Grid, BA-Shapes (Table 1 : degré moyen 2,27 / 2,77 / 5,87 ; nombre moyen d'arêtes du voisinage 18,99 / 33,94 / 1 106,24) ; GCN à 3 couches (exactitude d'au moins 87 %). Références : `random` (perturbation aléatoire, meilleur de $K$ essais), `1hop` (on ne garde que l'ego-graphe), `rm-1hop` (on retire l'ego-graphe), GNNExplainer (on retire les $S$ arêtes les plus importantes). Quatre métriques (§6.3) :
  - **Fidelity** : proportion de nœuds dont la prédiction est *inchangée* par l'explication — ici plus bas = mieux ;
  - **Explanation Size** : nombre d'arêtes supprimées (↓) ;
  - **Sparsity** : présentée comme la proportion d'arêtes de $A_v$ supprimées, mais avec la convention « 0 = toutes les arêtes supprimées » et une valeur proche de 1 souhaitée (↑) — c'est donc en pratique la part d'arêtes conservées, lecture confirmée par GNNX-Bench (Annexe G) ;
  - **Accuracy** : proportion d'explications « correctes », c'est-à-dire ne supprimant *que* des arêtes du motif (calculée sur les nœuds des motifs).
- **Résultats principaux** (Tables 2 et 3) — Fidelity ↓ / Taille ↓ / Sparsity ↑ / Accuracy ↑ :

  | Méthode | Tree-Cycles | Tree-Grid | BA-Shapes |
  |---|---|---|---|
  | random | 0,00 / 4,70 / 0,79 / 0,63 | 0,00 / 9,06 / 0,75 / 0,77 | 0,00 / 503,31 / 0,58 / 0,17 |
  | 1hop | 0,32 / 15,64 / 0,13 / 0,45 | 0,32 / 29,30 / 0,09 / 0,72 | 0,60 / 504,18 / 0,05 / 0,18 |
  | rm-1hop | 0,46 / 2,11 / 0,89 / — | 0,61 / 2,27 / 0,92 / — | 0,21 / 10,56 / 0,97 / 0,99 |
  | GNNExplainer ($S$ = taille de la vérité terrain, « S = GT ») | 0,55 / 6,00 / 0,57 / 0,46 | 0,35 / 11,83 / 0,53 / 0,74 | 0,82 / 6,00 / 0,79 / 0,24 |
  | CF-GNNExplainer | 0,21 / 2,09 / 0,90 / 0,94 | 0,07 / 1,47 / 0,94 / 0,96 | 0,39 / 2,39 / 0,99 / 0,96 |

  Un contrefactuel est trouvé pour la majorité des nœuds en retirant moins de 3 arêtes en moyenne, avec au moins 94 % d'exactitude (§7.3). Sur le graphe le plus dense (BA-Shapes), les perturbations aléatoires retirent des centaines d'arêtes inutiles (§7.1). Pour GNNExplainer, la taille est imposée par $S$ : taille et Sparsity ne sont pas comparables équitablement (§7.2).
- **Limites** :
  - *Auteurs* : suppressions d'arêtes seulement, classification de nœuds seulement (§9) ; pas de jeu réel avec vérité terrain pour cette tâche (§6.1) ; un contrefactuel n'est pas une garantie de recours actionnable (§8) ; coût élevé, commun aux méthodes locales (§5.5).
  - *CF², §7.4 et Table 5* : le raisonnement purement contrefactuel donne des explications précises mais peu couvrantes (PS de 41,10 %, 31,94 % et 7,48 % sur BA-Shapes, Tree-Cycles et Mutag₀).
  - *GNNX-Bench* : méthode transductive, donc lente (Annexe K) ; reste la meilleure en contrefactuel pour la classification de nœuds (Table 6) ; les contrefactuels du domaine sont souvent infaisables (§4.4).
  - *Constat de lecture* : une Fidelity de 0,39 sur BA-Shapes signifie que la prédiction reste inchangée pour 39 % des nœuds du graphe le plus dense.
- **Code** : <https://github.com/a-lucic/cf-gnnexplainer> (« official implementation » d'après le README ; l'article cite l'adresse `https://github.com/cf-gnnexplainer`) — PyTorch 1.6.0 + PyTorch Geometric 1.6.1 sous Python 3.7 (fichier `environment.yml`, environnement conda `pytorch-geo`), scripts et notebooks, licence MIT, 71 étoiles, dernier *push* le 2025-12-19.
- **Citations utiles** :
  > "In this work, we propose a method for generating CF explanations for GNNs: the minimal perturbation to the input (graph) data such that the prediction changes." — Abstract

  > "In its current form, CF-GNNExplainer is limited to performing edge deletions in the context of node classification tasks." — §9

---

<a id="f11"></a>

### 11. CF² - Learning and Evaluating Graph Neural Network Explanations based on Counterfactual and Factual Reasoning

- **Référence** : Juntao Tan, Shijie Geng, Zuohui Fu, Yingqiang Ge, Shuyuan Xu, Yunqi Li, Yongfeng Zhang. The Web Conference (WWW) 2022, p. 1018–1027, DOI 10.1145/3485447.3511948. arXiv:2202.08816 (v3, catégorie cs.IR). <https://arxiv.org/abs/2202.08816>
- **Problème** : une explication purement factuelle est suffisante mais peut contenir des arêtes redondantes ; une explication purement contrefactuelle est nécessaire mais peut être incomplète. Par ailleurs, l'évaluation sans vérité terrain reste un obstacle (§1, §6).
- **Idée / méthode** :
  - Explication = masque d'arêtes $M_k\in\{0,1\}^{\lvert\mathcal{V}_k\rvert\times\lvert\mathcal{V}_k\rvert}$ et masque d'attributs $F_k\in\{0,1\}^{\lvert\mathcal{V}_k\rvert\times d}$ ; sous-graphe explicatif $A_k\odot M_k$ avec attributs $X_k\odot F_k$ (§4.1).
  - **Définitions formelles** (§4.2, Eq. 3–4) :

    $$\text{Condition factuelle :}\quad \arg\max_{c\in\mathcal{C}} P_\Phi(c\mid A_k\odot M_k,\ X_k\odot F_k) = \hat{y}_k$$

    $$\text{Condition contrefactuelle :}\quad \arg\max_{c\in\mathcal{C}} P_\Phi(c\mid A_k - A_k\odot M_k,\ X_k - X_k\odot F_k) \neq \hat{y}_k$$

    Le factuel cherche un ensemble **suffisant** (le garder conserve la prédiction) ; le contrefactuel un ensemble **nécessaire** (le retirer change la prédiction).
  - Complexité et force (§4.3, Eq. 5–7) : $C(M,F)=\lVert M\rVert_0+\lVert F\rVert_0$ ; $S_f(M,F)=P_\Phi(\hat{y}_k\mid A_k\odot M_k, X_k\odot F_k)$ ; $S_c(M,F)=-P_\Phi(\hat{y}_k\mid A_k-A_k\odot M_k, X_k-X_k\odot F_k)$.
  - Problème contraint (Eq. 9) : minimiser $C(M_k,F_k)$ sous les contraintes que $\hat{y}_k$ reste plus probable que la deuxième classe $\hat{y}_{k,s}$ sur l'explication seule, et devienne moins probable qu'elle une fois l'explication retirée.
  - **Objectif relaxé effectivement optimisé** (§5.2, Eq. 10–12), masques réels $M_k^{*}$, $F_k^{*}$, marge $\gamma=0{,}5$ :

    $$L_f = \mathrm{ReLU}\big(\gamma + P_\Phi(\hat{y}_{k,s}\mid A_k\odot M_k^{*}, X_k\odot F_k^{*}) - S_f(M_k^{*},F_k^{*})\big)$$

    $$L_c = \mathrm{ReLU}\big(\gamma - S_c(M_k^{*},F_k^{*}) - P_\Phi(\hat{y}_{k,s}\mid A_k - A_k\odot M_k^{*}, X_k - X_k\odot F_k^{*})\big)$$

    $$\min\ \lVert M_k^{*}\rVert_1 + \lVert F_k^{*}\rVert_1 + \lambda\big(\alpha L_f + (1-\alpha)L_c\big)$$

    $\lambda$ arbitre complexité contre force (500, 500, 1 000, 20 et 100 selon le jeu) ; $\alpha$ arbitre suffisance contre nécessité ($\alpha=0{,}6$) ; les masques sont seuillés à 0,5. La taille de l'explication n'est pas fixée à l'avance.
  - **Métriques proposées** (§6, Eq. 13–14), empruntées à l'inférence causale :

    $$\mathrm{PS} = \frac{\sum_{G_k\in\mathcal{G}} ps_k}{\lvert\mathcal{G}\rvert},\quad ps_k = \mathbb{1}\big[\hat{y}'_k=\hat{y}_k\big],\quad \hat{y}'_k=\arg\max_{c} P_\Phi(c\mid A_k\odot M_k, X_k\odot F_k)$$

    $$\mathrm{PN} = \frac{\sum_{G_k\in\mathcal{G}} pn_k}{\lvert\mathcal{G}\rvert},\quad pn_k = \mathbb{1}\big[\hat{y}'_k\neq\hat{y}_k\big],\quad \hat{y}'_k=\arg\max_{c} P_\Phi(c\mid A_k-A_k\odot M_k, X_k-X_k\odot F_k)$$

    $$F_{NS} = \frac{2\cdot\mathrm{PN}\cdot\mathrm{PS}}{\mathrm{PN}+\mathrm{PS}}$$

    PS (*Probability of Sufficiency*) : part des instances dont l'explication **seule** conserve la prédiction. PN (*Probability of Necessity*) : part des instances dont le **retrait** de l'explication change la prédiction. Les deux sont à maximiser.
- **Protocole d'évaluation** (§7) : BA-Shapes et Tree-Cycles (nœuds, vérité terrain) ; Mutag₀ (2 301 molécules extraites de Mutag, pour lesquelles benzène-NO₂ est le seul motif discriminant ; vérité terrain) ; NCI1 (graphes) ; CiteSeer (nœuds, explications par arêtes et par attributs). GCN à trois couches. Références : GNNExplainer, CF-GNNExplainer, Gem. Mesures : exactitude, précision, rappel, F1 par rapport à la vérité terrain ; PN, PS, $F_{NS}$ ; taille. Validation de la métrique : corrélations de Kendall $\tau$ et de Spearman $\rho$ entre $F_{NS}$ et F1 / exactitude (§7.7).
- **Résultats principaux** :
  - Table 4 (F1, %) : CF² 66,61 / 75,69 / 72,56 (BA-Shapes / Tree-Cycles / Mutag₀), contre GNNExplainer 60,08 / 68,06 / 68,85, CF-GNNExplainer 56,79 / 59,10 / 47,39, Gem 64,16 / 57,23 / 54,68. Comparés entre eux, CF-GNNExplainer est plus précis et GNNExplainer a un meilleur rappel (§7.4).
  - Table 5 (PN / PS / $F_{NS}$, %) :

    | Méthode | BA-Shapes | Tree-Cycles | Mutag₀ | NCI1 | CiteSeer (arêtes) |
    |---|---|---|---|---|---|
    | GNNExplainer | 72,19 / 45,62 / 55,91 | 100,00 / 59,72 / 74,78 | 71,79 / 97,44 / 82,67 | 92,13 / 62,16 / 74,24 | 66,67 / 90,05 / 76,61 |
    | CF-GNNExplainer | 75,34 / 41,10 / 53,18 | 100,00 / 31,94 / 48,42 | 96,26 / 7,48 / 13,88 | 97,14 / 31,43 / 47,49 | 69,50 / 82,00 / 75,23 |
    | Gem | 61,36 / 52,27 / 56,45 | 100,00 / 29,89 / 46,02 | 83,01 / 76,42 / 79,58 | 99,03 / 52,15 / 68,32 | 61,05 / 72,67 / 66,36 |
    | CF² | 76,73 / 68,22 / 72,07 | 100,00 / 81,94 / 90,08 | 97,44 / 100,00 / 98,70 | 100,00 / 63,81 / 77,91 | 71,00 / 94,50 / 81,08 |

    CF² est meilleur en PN dans 100 % des cas, en PS dans 83 %, en $F_{NS}$ dans 100 % ; gain moyen de 13,57 % en $F_{NS}$ sur la meilleure référence (§7.4). Les méthodes contrefactuelles sont meilleures en PN, les factuelles en PS.
  - Table 7 : $F_{NS}$ et F1 parfaitement corrélés ($\tau=\rho=1{,}00$ sur les trois jeux) ; $F_{NS}$ et exactitude : $\tau=0{,}66$, $\rho=0{,}79$ (BA-Shapes, Mutag₀) et 1,00 (Tree-Cycles).
  - Influence de $\alpha$ (§7.6, Fig. 3) : toute valeur dans $]0,1[$ fait mieux que $\alpha=0$ ou $\alpha=1$.
- **Limites** :
  - *Auteurs* : aucune limite explicite ; généralisation hors graphes renvoyée aux travaux futurs (§8).
  - *GNNX-Bench* : en mode contrefactuel ($\alpha=0$), CF² est devancé par CF-GNNExplainer, contrairement à ce que rapporte l'article ; l'effet de $\alpha$ serait écrasé par le terme de complexité (§4.1). Contrefactuels infaisables : 0 graphe connexe observé contre 206,65 attendus sur Mutagenicity (Table L). Méthode transductive, peu stable au bruit (§4.2).
  - *Constats de lecture* : $\lambda$ doit être recalé pour chaque jeu (§7.3) ; les modèles expliqués sur NCI1 et CiteSeer n'ont que 69,03 % et 71,04 % d'exactitude (Table 6). PN et PS s'obtiennent en soumettant au GNN le sous-graphe explicatif ou son complément ; elles sont donc exposées au même problème hors distribution que la fidélité (fiches 7 et 8). Les corrélations de la Table 7 sont vraisemblablement calculées sur les seules quatre méthodes comparées `(non verifie)`.
- **Code** : <https://github.com/chrisjtan/gnn_cff> — PyTorch 1.9.0 + DGL (le README demande de remplacer un fichier de la bibliothèque DGL), **aucune licence déclarée**, 19 étoiles, dernier *push* le 2022-04-30 (non maintenu).
- **Citations utiles** :
  > "factual reasoning seeks a sufficient set of edges/features that produce the same prediction as using the whole graph, while counterfactual reasoning seeks a necessary set of edges/features that if removed will lead to different predictions." — §4.2

  > "Intuitively, PN measures the percentage of graphs whose explanation sub-graph, if removed, will change the GNN prediction, and thus it is necessary." — §6.2

  > "we note that the counterfactual-based methods perform better in PN and factual-based methods perform better in PS." — §7.4

---

<a id="f12"></a>

## 12. Fiches courtes

### 12a. ROAR - A Benchmark for Interpretability Methods in Deep Neural Networks

- **Référence** : Sara Hooker, Dumitru Erhan, Pieter-Jan Kindermans, Been Kim. NeurIPS 2019. arXiv:1806.10758 (v3). <https://arxiv.org/abs/1806.10758>
- **Idée** : *RemOve And Retrain*. Pour chaque estimateur d'importance, on remplace dans les jeux d'entraînement **et** de test la fraction $t$ des pixels jugés les plus importants par la moyenne du canal ($t$ de 0 à 100 % par pas de 10), puis on **réentraîne le modèle depuis une initialisation aléatoire** (5 répétitions) et on mesure l'exactitude. Un bon estimateur provoque la chute la plus rapide. Références : classement aléatoire et filtre de Sobel (§3).
- **Argument** : sans réentraînement, on ne peut pas séparer l'effet du décalage de distribution de celui de l'information retirée (§1, §3).
- **Résultats** : ImageNet, Food 101, Birdsnap. Avec 90 % des entrées retirées au hasard, ResNet-50 atteint encore 63,53 % contre 76,68 % (§1). Les estimateurs de base (gradients, Integrated Gradients, Guided Backprop) ne font pas mieux que l'aléatoire ; seuls VarGrad et SmoothGrad-Squared le dépassent (résumé, §4.3). La variante KAR (*Keep And Retrain*) discrimine beaucoup moins bien les méthodes (§6.3).
- **Limites (auteurs)** : le modèle réentraîné n'est pas le modèle expliqué ; la redondance entre variables peut masquer leur importance (§3, §6.5) ; coût du réentraînement.
- **Pour le projet** : modèle direct de GInX-Eval (fiche 8) ; principe de la référence aléatoire repris par le survey (§8.2).
  > "Without re-training, it is unclear whether the degradation in model performance comes from the distribution shift or because the features that were removed are truly informative" — §1

### 12b. Hase et al. - The Out-of-Distribution Problem in Explainability and Search Methods for Feature Importance Explanations

- **Référence** : Peter Hase, Harry Xie, Mohit Bansal. NeurIPS 2021. arXiv:2106.00786 (v2). <https://arxiv.org/abs/2106.00786>. Code : <https://github.com/peterbhase/ExplanationSearch> (licence MIT, dernier *push* le 2022-10-17).
- **Métriques étudiées** (§3, Eq. 1) : $\mathrm{Suff}(f_\theta,x,e,s)=f_\theta(x)_{\hat{y}}-f_\theta(\mathrm{Replace}_s(x,e))_{\hat{y}}$ (on garde une proportion $s$ de variables ; plus bas = mieux) et *Comprehensiveness* (même formule quand on retire les variables importantes ; plus haut = mieux). Ce sont les analogues, pour le texte, de Fidelity− et Fidelity+.
- **Argument** (§4) : les entrées contrefactuelles obtenues par retrait de variables sont hors distribution ; la sortie du modèle y dépend de l'a priori du modèle, de la graine aléatoire et des hyperparamètres plutôt que de ce qu'il a appris. Explications **et métriques** sont alors « socially misaligned ».
- **Remède** : *Counterfactual Training* — doubler chaque lot avec une version $\mathrm{Replace}(x,e)$ de chaque entrée pour une explication aléatoire (parcimonie tirée dans {0,05 ; 0,1 ; 0,2 ; 0,5}) ; perte d'exactitude de 0,7 point en moyenne sur six jeux (§4).
- **Résultats** (§6.3) : la recherche locale parallèle (PLS) est la seule méthode qui bat régulièrement la recherche aléatoire ; LIME est battue par la recherche aléatoire en suffisance dans 9 comparaisons sur 10 ; les scores sont souvent bien moins bons sur les modèles entraînés avec contrefactuels, signe que le hors-distribution gonfle les métriques.
- **Limites** : l'influence de l'a priori et de la graine n'est pas éliminée avec certitude (auteurs, §8) ; l'étude porte sur la classification de texte, pas sur des graphes (constat de lecture).
  > "When metrics are computed using OOD counterfactuals, the scores are influenced by unexpected factors like the model prior and random seed, rather than the removal of features that a model has learned to rely on." — §4

### 12c. Probing GNN Explainers - Probing GNN Explainers: A Rigorous Theoretical and Empirical Analysis of GNN Explanation Methods

- **Référence** : Chirag Agarwal, Marinka Zitnik, Himabindu Lakkaraju. AISTATS 2022, PMLR 151. arXiv:2106.09078 (v2). <https://arxiv.org/abs/2106.09078>
- **Idée** : définir, **sans vérité terrain**, trois propriétés et en borner la violation (Théorèmes 1–8, constantes de Lipschitz) :
  - *infidélité* (Déf. 1), sur un ensemble $\mathcal{K}$ formé du nœud $u$ et de ses perturbations, $t$ appliquant le masque : $\frac{1}{\lvert\mathcal{K}\rvert}\sum_{u'\in\mathcal{K}}\lVert f(\mathcal{G}_{u'})-f(t(\mathbf{E}_u,\mathcal{G}_{u'}))\rVert_2\le\delta$ ;
  - *instabilité* (Déf. 2) : $\mathcal{D}(\mathbf{E}_u,\mathbf{E}_{u'})\le\delta$ pour une perturbation $u'$ (arêtes recâblées avec une faible probabilité, attributs légèrement modifiés) ;
  - *écarts d'équité* contrefactuelle (Déf. 3) et de groupe (Déf. 4, parité statistique).
- **Expériences** : neuf stratégies (deux références aléatoires, VanillaGrad, Integrated Gradients, GraphLIME, PGMExplainer, GraphMASK, GNNExplainer, PGExplainer), neuf jeux, trois tâches dont la **prédiction de liens sur Cora** (auto-encodeur de graphe : deux couches GraphSAGE et décodeur à produit scalaire, Annexe C).
- **Résultats** : aucune méthode ne préserve toutes les propriétés ; la référence « arêtes aléatoires » obtient l'infidélité la plus basse sur la plupart des jeux (§4) ; infidélité et écart d'équité de groupe sont corrélés ($r=0{,}87$), instabilité et écart d'équité contrefactuelle aussi ($r=0{,}85$). Prédiction de liens (Table 5) — infidélité / instabilité : attributs aléatoires 0,037 / 0,375 ; VanillaGrad 0,046 / 0,310 ; Integrated Gradients 0,069 / 0,747 ; GNNExplainer 0,040 / 0,376 : les références aléatoires font au moins jeu égal.
- **Limite (constat de lecture)** : l'infidélité repose sur des prédictions du modèle sur sous-graphes masqués (même réserve hors distribution que les fiches 7 et 8).
  > "Random baselines (particularly random edge baseline) perform either on par or sometimes even better than state-of-the-art GNN explanation methods" — §1

### 12d. Faber et al. - When Comparing to Ground Truth is Wrong: On Evaluating GNN Explanation Methods

- **Référence** : Lukas Faber, Amin K. Moghaddam, Roger Wattenhofer. KDD 2021, p. 332–341, DOI 10.1145/3447548.3467283. **Pas de version arXiv ; texte intégral non consulté** (accès fermé). Fiche établie à partir du résumé et de sources secondaires.
- **Thèse** (résumé) : la chaîne d'évaluation usuelle — entraîner un GNN, produire des explications, les comparer à la vérité terrain — est sabotée par **cinq écueils**, car rien ne garantit que le GNN utilise les arêtes de la vérité terrain ; l'explicateur ne peut alors pas les retrouver.
- **Proposition** (résumé) : trois nouveaux bancs d'essai — (i) détection de motifs, (ii) détection de communautés, (iii) prise en compte de preuves négatives et saturation du gradient — et une réévaluation des méthodes de l'état de l'art.
- **Ce qu'en disent les articles lus** : GraphXAI (Introduction) cite parmi ces écueils les explications redondantes, les GNN faibles et les explications trivialement correctes ; GraphFramEx (§1–2, Annexe A.6) classe ces trois bancs d'essai en « type 2 », note qu'ils n'y sont évalués que par l'exactitude, que cinq méthodes y sont réévaluées (Saliency, Occlusion, Integrated Gradients, GNNExplainer, PGM-Explainer, d'après sa Table 1), et que leurs classements sont cohérents avec les données réelles.
- **Non vérifié** : l'intitulé exact des cinq écueils, le détail des jeux et tous les résultats chiffrés `(non verifie)`.
  > "We show five pitfalls that sabotage this pipeline because the GNN does not use the ground-truth edges. Thus, the explanation method cannot detect the ground truth." — Abstract

### 12e. OAR - Evaluating Post-hoc Explanations for Graph Neural Networks via Robustness Analysis

- **Référence** : Junfeng Fang, Wei Liu, Yuan Gao, Zemin Liu, An Zhang, Xiang Wang, Xiangnan He. NeurIPS 2023 (vol. 36), p. 72446–72463, DOI 10.52202/075280-3168. PDF : <https://proceedings.neurips.cc/paper_files/paper/2023/file/e55c2f3fdde519014c879aa3554414c0-Paper-Conference.pdf>
- **Idée** : noter une explication par sa **robustesse adverse** — on fige $\mathcal{G}_s$ et on perturbe au hasard (ajouts et suppressions d'arêtes) uniquement son complément ; si la prédiction bouge peu, l'explication contient l'essentiel. Définition 2 (Eq. 2) : $\delta^{*}_{\mathcal{G}_s}=\mathbb{E}_{\mathcal{G}'}\big(f(\mathcal{G}')_c-y_c\big)$, sous la contrainte que les arêtes entre nœuds de $\mathcal{G}_s$ restent intactes.
- **Pondération hors distribution** : un auto-encodeur variationnel de graphe (VGAE) entraîné sur le jeu attribue à chaque graphe perturbé un score (inverse normalisé de la perte de reconstruction) qui pondère sa prédiction. **SimOAR** supprime ce bloc et borne le taux de perturbation par un ratio $R$ (§2.3).
- **Validation** : jeux BA3, TR3, MNIST-sp, Mutagenicity ; explicateurs SA, GradCAM, GNNExplainer, PGExplainer, CXPlain, ReFine. Corrélation de Kendall avec le classement par rappel de la vérité terrain (Table 1) : OAR 1,00 / 0,93 / 0,93 / 1,00 ; SimOAR 0,93 / 0,86 / 0,93 / 0,80 ; évaluation par retrait 0,73 / 0,67 / 0,33 / 0,73 ; par génération (DSE) 0,73 / 0,73 / 0,20 / 0,67. Temps par graphe (Table 2) : 0,10–0,15 ms (retrait), 1,16–1,78 ms (OAR), 0,65–1,03 ms (SimOAR).
- **Limites** : l'entraînement du VGAE domine le coût (93,7 % du temps sur MNIST superpixels, d'après les auteurs, §2.3). Constats de lecture : classification de graphes au premier plan ; l'étalon reste la vérité terrain des motifs, contestée par Faber et al.
- **Code** : <https://github.com/MangoKiller/SimOAR_OAR> — dépôt réduit à un README de 10 octets et à une archive `source.tar.gz`, sans licence déclarée, dernier *push* le 2023-11-08.
  > "rather than deleting all non-explanatory nodes and then gauging the resultant output variations, it is more insightful to randomly delete a portion of the non-explanatory nodes multiple times and then gauge the average output variations." — §2.3

---

<a id="f13"></a>

## 13. Réponses directes aux questions Q1–Q8

### Q1. Fidelity+ / Fidelity−, score de caractérisation, focus, masques, transformations

- **Survey de Yuan et al.** (§7.2.1, Eq. 1–4). $m_i$ = masque dur des éléments importants, $1-m_i$ = masque complémentaire.
  - Fidelity+ = prédiction d'origine − prédiction **après retrait** des éléments importants : $\frac{1}{N}\sum_i\big(\mathbb{1}(\hat{y}_i=y_i)-\mathbb{1}(\hat{y}_i^{1-m_i}=y_i)\big)$ en version *acc* (Eq. 1), $\frac{1}{N}\sum_i\big(f(\mathcal{G}_i)_{y_i}-f(\mathcal{G}_i^{1-m_i})_{y_i}\big)$ en version *prob* (Eq. 2). Plus haut = mieux.
  - Fidelity− = prédiction d'origine − prédiction **en ne gardant que** les éléments importants : mêmes formules avec $m_i$ à la place de $1-m_i$ (Eq. 3 et 4). Plus bas = mieux.
  - La version *prob* est dite plus sensible que la version *acc*. $y_i$ y est défini comme « the original prediction ».
- **GraphFramEx** (§4.2 ; quatre variantes en Annexe A.4 ; tableau complet dans la [fiche 5](#f5)). Différences avec le survey : (i) la cible dépend du **focus** — étiquette réelle $y_i$ (*phenomenon*) ou étiquette prédite $\hat{y}_i$ (*model*) ; (ii) des valeurs absolues encadrent les différences (versions *acc*, et version *prob* du focus *model*) ; (iii) en focus *model*, la version *acc* se simplifie en $fid_+ = 1-\frac{1}{N}\sum_i\mathbb{1}(\hat{y}_i^{G_{C\setminus S}}=\hat{y}_i)$ et $fid_- = 1-\frac{1}{N}\sum_i\mathbb{1}(\hat{y}_i^{G_S}=\hat{y}_i)$.
- **Score de caractérisation** (GraphFramEx §4.2, Eq. 1) : $charact=\dfrac{w_++w_-}{\frac{w_+}{fid_+}+\frac{w_-}{1-fid_-}}$, avec $w_+,w_-\in[0,1]$ et $w_++w_-=1$. Poids utilisés : $w_+=w_-=0{,}5$ (§5.1 « Protocol », Fig. 2) ; ce sont aussi les valeurs par défaut de `characterization_score` dans PyG.
- **Focus** (§4.1, Aspect 1) : *phenomenon* = expliquer pourquoi le nœud a son étiquette réelle (découvrir quelque chose dans les données) ; *model* = expliquer pourquoi le GNN a prédit cette étiquette (sa logique, y compris quand il se trompe).
- **Masque dur ou mou** (§4.1, Aspect 2) : mou = poids dans $[0,1]$ conservés, l'explication est un sous-graphe pondéré ; dur = après transformation, toute valeur positive est mise à 1.
- **Transformations du masque** (§4.1, Aspect 3 ; Annexe A.7) : *sparsity* (retirer au moins X % des arêtes ; taille dépendante du jeu), *threshold* (garder les valeurs supérieures à $\tau$ ; taille dépendante de la méthode), *topk* (garder les $k$ plus fortes valeurs ; taille absolue constante, stratégie retenue ; $k=10$ par défaut, $k\in\{1,5,10,15,20,25,50,100\}$ testés, Annexe B.4).

### Q2. Principaux résultats de GraphFramEx

- **Qui gagne où** : sur les dix graphes réels, Saliency a le meilleur score de caractérisation global et la meilleure efficience (score rapporté au temps de calcul) ; les méthodes gradient/feature devancent les méthodes par perturbation (§5.2.1, Fig. 3). Occlusion est la meilleure pour expliquer le modèle avec un masque dur, mais $10^4$ fois plus lente. Sur les jeux synthétiques de type 1, PageRank personnalisé gagne (§5.2.4, Fig. 7–8). Sur le graphe eBay, GNNExplainer gagne nettement (§5.3, Fig. 9). Aucune méthode ne domine partout (Fig. 6).
- **PageRank personnalisé contre méthodes à gradient** : PageRank donne les explications les plus exactes et le meilleur compromis temps/performance sur les jeux synthétiques, mais ne met pas en évidence les entités importantes des graphes réels ; Saliency fait l'inverse (exactitude parmi les plus faibles sur le synthétique, meilleure méthode sur le réel). Conclusion des auteurs : l'évaluation sur les jeux synthétiques de type 1 n'est que faiblement informative (§5.2.4).
- **Parcimonie du masque** : les auteurs posent qu'une explication trop petite ne sera pas suffisante et qu'une explication trop grande ne sera pas nécessaire (§4.1), et imposent donc une taille commune (topk). L'article ne quantifie pas l'effet de $k$ dans le texte ; seule la Fig. 13 (Annexe C.3, Cora) trace Fidelity+ et Fidelity− pour plusieurs $k$. Résultat lié : la plupart des méthodes atteignent un $fid_-$ proche de 0, très peu un $fid_+$ supérieur à 0,6 (§5.2.1).

### Q3. Robust Fidelity (Zheng et al.)

- **Définitions** (§3.2.2, Eq. 5–6) : $Fid_{\alpha_1,+}=\mathbb{E}\big(\widehat{P}(Y)-\widehat{P}^{\alpha_1,+}(Y)\big)$ avec $\widehat{P}^{\alpha_1,+}$ donnée par $f(\overline{G}-E_{\alpha_1}(\Psi(\overline{G})))$ ; $Fid_{\alpha_2,-}=\mathbb{E}\big(\widehat{P}(Y)-\widehat{P}^{\alpha_2,-}(Y)\big)$ avec $\widehat{P}^{\alpha_2,-}$ donnée par $f(E_{\alpha_2}(\overline{G}-\Psi(\overline{G}))+\Psi(\overline{G}))$ ; $Fid_{\alpha_1,\alpha_2,\Delta}=Fid_{\alpha_1,+}-Fid_{\alpha_2,-}$.
- **Échantillonnage** : $E_\alpha$ conserve chaque arête indépendamment avec probabilité $\alpha$ (§3.2.2). En pratique (Annexe C, Algorithmes 1–2) : $M$ tirages par graphe d'une proportion $\alpha_1$ des arêtes de l'explication (à retirer) ou $\alpha_2$ des arêtes hors explication (à rajouter), puis moyenne.
- **Valeurs** : $\alpha_1=0{,}1$, $\alpha_2=0{,}9$ (§5.1), $M=50$ (Annexe F.4). L'étude de sensibilité (Annexe F.1) confirme ce couple ; la théorie (Proposition 3) utilise $\alpha_1=k/(2n^2)$ et $\alpha_2=1-k/(2n^2)$.
- **Argument théorique** (§3.2.1) : un classifieur précis n'approche $P_{Y\mid\overline{G}}$ que sur les graphes typiques ; l'explication seule et son complément sont atypiques ; les mesures classiques cessent donc d'être monotones par rapport à l'information mutuelle $I(\widehat{Y};\overline{G}\mid\mathbb{1}_{\Psi(\overline{G})})$ (Déf. 4), sauf cas déterministe (Proposition 2). Contre-exemple en Annexe B.
- **Validation de la métrique** (§5.1) : corrélation de Spearman avec la distance d'édition à l'explication de référence, sur des explications dégradées de façon contrôlée ($\beta_1$, $\beta_2$). Compléments : comparaison à l'AUC, analyse de distribution par auto-encodeur et divergence KL (Annexe F.3), stabilité selon $M$ (F.4), études de cas (F.6).
- **Résultats** (Table 1) : corrélations de −1,000 ou −0,990 pour $Fid_{\alpha_1,+}$ et +1,000 ou +0,990 pour $Fid_{\alpha_2,-}$ sur sept configurations sur huit, contre des signes variables pour $Fid_+$ et $Fid_-$ ; échec commun avec GIN sur Tree-Grid.

### Q4. GInX-Eval

- **Score GInX** (§3.3.1, Eq. 3) : $\mathrm{GInX}(t)=1-\mathrm{TestAcc}(t)$, exactitude de test du modèle **affiné** après retrait de la fraction $t$ des arêtes les mieux classées par l'explicateur.
- **Métrique d'ordonnancement** : **EdgeRank** (§3.3.2, Eq. 4), $\sum_{t=0;\,0{,}1;\,\dots;\,0{,}8}(1-t)\times(\mathrm{GInX}(t+0{,}1)-\mathrm{GInX}(t))$.
- **Protocole** (§3.1, §3.3, Annexes B.3–B.4) : retrait **dur** (arêtes supprimées) ou **mou** (poids mis à zéro) ; fractions par pas de 0,1 ; affinage du GNN pré-entraîné à chaque niveau (200 époques, arrêt anticipé, cinq graines) sur les jeux d'entraînement et de test modifiés. Le retrait dur est privilégié (dégradation de l'ordre de $10^{-1}$ contre $10^{-2}$).
- **Conclusions** : GradCAM, Integrated Gradient, Occlusion, RCExplainer et PGExplainer ne font pas mieux que l'aléatoire (§4.3.2) ; méthodes à gradient et Occlusion ont les plus faibles scores au seuil optimal et ordonnent mal les arêtes (§4.3.3–4.3.4) ; GNNExplainer, PGMExplainer, GSAT, D4Explainer et GraphCFE sont les plus informatives.
- **Fidélité contre GInX** : la fidélité n'est cohérente ni avec l'exactitude, ni d'un jeu à l'autre, ni entre retrait dur et mou (§4.1) ; elle classe les méthodes à gradient en tête, GInX en queue (§4.3.3).

### Q5. GraphXAI

- **Propriétés que ShapeGGen fait varier** (Methods) : forme et taille du motif ($\mathcal{S}$) ; taille du graphe et distribution des degrés ($N_s$, $n_s$) ; connectivité entre sous-graphes et longueur des plus courts chemins ($p$) ; nombre de classes ($K$) ; nombre d'attributs et part d'attributs informatifs ($n_f$, $n_i$) ; séparabilité des classes ($s_f$, $c_f$) ; biais de l'attribut protégé ($\phi$) ; homophilie ou hétérophilie ($\eta$) ; rayon de l'explication de référence ($L$).
- **Formules** (Results, Eq. 1–6) : $\mathrm{GEA}=\max_{\mathbf{M}^g\in\zeta}\frac{TP}{TP+FP+FN}$ ; $\mathrm{GEF}=1-\exp(-\mathrm{KL}(f(\mathcal{S}_u)\Vert f(\mathcal{S}_{u'})))$ ; $\mathrm{GES}=\max_{\mathcal{S}_{u'}\in\mathcal{B}(\mathcal{S}_u)}D(\mathbf{M}^p_{\mathcal{S}_u},\mathbf{M}^p_{\mathcal{S}_{u'}})$ avec $D$ la distance cosinus ; $\mathrm{GECF}=D(\mathbf{M}^p,\mathbf{M}^p_s)$ ; $\mathrm{GEGF}=\lvert\mathrm{SP}(\hat{\mathbf{y}}_{\mathcal{K}})-\mathrm{SP}(\hat{\mathbf{y}}_{\mathcal{K}}^{\mathbf{E}_u})\rvert$. GEF, GES, GECF et GEGF mesurent des défauts (plus bas = mieux).
- **Résultats** : aucune méthode n'est bonne partout ; SubgraphX est la plus exacte et la plus fidèle sur ShapeGGen, PGExplainer la plus stable ; les explicateurs sont 55,98 % plus fidèles sur vérité terrain homophile, échouent sur les grandes explications (GEF moyen 0,7476), ne préservent pas l'équité et se dégradent quand les attributs informatifs sont rares.

### Q6. GNNX-Bench

- **Protocoles de stabilité** : bruit topologique (ajout de 1 à 5 arêtes aléatoires entre nœuds non reliés), trois graines de l'explicateur, quatre architectures (GCN de référence, GAT, GIN, GraphSAGE), bruit sur les attributs (10 à 50 % des nœuds), attaque adverse par bascule d'arêtes (§3, §4.2, Annexe C). Taille des explications fixée à 10 arêtes pour les graines et les architectures.
- **Mesure de similarité** : oui, **indice de Jaccard** entre ensembles d'arêtes (Table 3).
- **Explicateurs** : factuels — GNNExplainer, PGExplainer, TAGExplainer, GEM, SubgraphX, CF², RCExplainer ; contrefactuels — RCExplainer, CF², CF-GNNExplainer, CLEAR.
- **Stabilité** : toutes les méthodes se dégradent avec le bruit ; les inductives (RCExplainer, PGExplainer) résistent mieux que les transductives (GNNExplainer, CF²) ; la stabilité est pire sur le jeu dense IMDB-B ; la stabilité entre architectures est la plus faible ; les explications changent d'une graine à l'autre sans perte de qualité.
- **Faisabilité des contrefactuels** : écarts significatifs à la distribution d'origine sur deux jeux moléculaires sur trois (Table L : par exemple 70 graphes connexes observés contre 233,05 attendus pour RCExplainer sur Mutagenicity) ; de plus les contrefactuels sont souvent introuvables (suffisance de 0,91 à 0,96 sur AIDS et Proteins pour la meilleure méthode, Table 5).

### Q7. GNNExplainer, PGExplainer, SubgraphX

| | GNNExplainer | PGExplainer | SubgraphX |
|---|---|---|---|
| Objectif | $\max MI(Y,(G_S,X_S))$ (Eq. 1) ; en pratique entropie croisée sur le masque $A_c\odot\sigma(M)$ (Eq. 5) + régularisations | même $MI$ (Eq. 1) ; entropie croisée Monte-Carlo sur graphes échantillonnés (Eq. 6), masque produit par un MLP partagé (Eq. 9–11) | $\arg\max_{\lvert\mathcal{G}_i\rvert\le N_{\min}}\mathrm{Score}$ (Eq. 1), score = valeur de Shapley approchée (Eq. 6–9), recherche MCTS (Eq. 2–5) |
| Coût rapporté | 100–300 époques par instance (Annexe C) ; $O(T\lvert\mathcal{E}\rvert)$ et 410–935 ms par instance d'après PGExplainer ; 16,2 s par graphe d'après SubgraphX | $O(\lvert\mathcal{E}\rvert)$ ; 6–80 ms par instance après entraînement (Table 2) ; entraînement de 362 s d'après SubgraphX | 77,8 ± 3,8 s par graphe (Table 2) ; environ 26,5 h pour 435 graphes d'après GNNX-Bench |
| Jeux | BA-Shapes, BA-Community, Tree-Cycles, Tree-Grid, MUTAG, Reddit-Binary | les quatre jeux synthétiques + BA-2motifs, MUTAG | MUTAG, BBBP, Graph-SST2, BA-2Motifs, BA-Shape |
| Critiques | masques mous, pas de vue globale, instable entre graines, proche de l'aléatoire en classification de graphes | résultats non reproduits, accès aux représentations internes, pas meilleur que l'aléatoire selon GInX-Eval | coût, passage à l'échelle, instabilité (GES) |

Détails et sources dans les fiches [1](#f1), [2](#f2) et [3](#f3).

### Q8. CF-GNNExplainer et CF²

- **Contrefactuel selon CF-GNNExplainer** (§4) : $\bar{v}=(\bar{A}_v,x)$ avec $f(v)\neq f(\bar{v})$, $\bar{A}_v$ obtenue par suppressions d'arêtes ; le contrefactuel optimal minimise $\mathcal{L}=\mathcal{L}_{pred}+\beta\mathcal{L}_{dist}$ (Eq. 1) et l'explication est la différence $\Delta^{*}_v=v-\bar{v}^{*}$.
- **Factuel et contrefactuel selon CF²** (§4.2, Eq. 3–4) : factuel si $\arg\max_c P_\Phi(c\mid A_k\odot M_k,X_k\odot F_k)=\hat{y}_k$ ; contrefactuel si $\arg\max_c P_\Phi(c\mid A_k-A_k\odot M_k,X_k-X_k\odot F_k)\neq\hat{y}_k$.
- **PS** (§6.1, Eq. 13) : proportion d'instances dont l'explication seule redonne $\hat{y}_k$. **PN** (§6.2, Eq. 14) : proportion d'instances dont le graphe privé de l'explication donne une autre classe que $\hat{y}_k$. $F_{NS}=2\cdot\mathrm{PN}\cdot\mathrm{PS}/(\mathrm{PN}+\mathrm{PS})$.
- Correspondances : PS et PN coïncident avec *Sufficiency* et *Necessity* de GNNX-Bench (Table 3), et avec $1-fid_-^{acc}$ et $fid_+^{acc}$ de GraphFramEx en focus *model* (rapprochement fait à la lecture des formules).

---

<a id="f14"></a>

## 14. Synthèse

### (a) Comparaison des méthodes d'explication

Sources : Table 1 du survey (cibles, colonne « Black-box »), Table 5 de GraphFramEx (« model-aware / model-agnostic »), Tables 1–2 de GNNX-Bench, et les articles des méthodes lues. « — » = aucun coût rapporté dans les sources lues.

| Méthode | Famille | Unité d'explication | Accès interne au modèle ? | Niveau | Coût rapporté |
|---|---|---|---|---|---|
| Saliency / SA / Grad | gradient | nœuds, arêtes, attributs | oui (gradients) | instance | la plus efficiente des douze méthodes de GraphFramEx (§5.2.1) ; Occlusion est $10^4$ fois plus lente |
| Guided BP | gradient | nœuds, arêtes, attributs | oui | instance | — |
| Integrated Gradients | gradient | nœuds, arêtes | oui (« model-aware ») | instance | — |
| CAM, Grad-CAM | gradient / cartes d'activation | nœuds | oui ; classification de graphes seulement | instance | — |
| LRP, Excitation BP | décomposition | nœuds | oui (poids, règles par couche) | instance | — |
| GNN-LRP | décomposition | **marches** (chemins de messages) | oui | instance | élevé, chaque marche traitée séparément (survey §4.4.2) |
| Occlusion | perturbation | nœuds, arêtes | non (« model-agnostic ») | instance | $10^4$ fois plus lente que Saliency (GraphFramEx §5.2.1) |
| GNNExplainer | perturbation, masque appris par instance | arêtes + attributs | boîte noire selon le survey, mais optimisation par gradient à travers le modèle | instance | 100–300 époques par instance ; 410–935 ms (PGExplainer) ; 16,2 s par graphe (SubgraphX) |
| PGExplainer | perturbation, masque paramétré (inductif) | arêtes | oui selon le survey (représentations de nœuds) ; « model-agnostic » selon GraphFramEx | instance, avec vue globale | $O(\lvert\mathcal{E}\rvert)$ ; 6–80 ms ; entraînement préalable (362 s sur BBBP) |
| GraphMask | perturbation | arêtes, par couche | oui | instance | — |
| ZORRO | perturbation, sélection gloutonne | nœuds, attributs | non | instance | — |
| Causal Screening | perturbation, sélection gloutonne par effet causal | arêtes | non | instance | — |
| SubgraphX | recherche (MCTS) + valeurs de Shapley | sous-graphe connexe | non | instance | 77,8 s par graphe ; environ 26,5 h pour 435 graphes (GNNX-Bench) |
| GraphLime | substitut (HSIC Lasso) | attributs | non | instance | — |
| RelEx | substitut (GCN) + masques | nœuds, arêtes | non | instance | — |
| PGM-Explainer | substitut (réseau bayésien) | nœuds | non | instance | — |
| XGNN | génération de graphes (apprentissage par renforcement) | motifs de graphe | non | **modèle** | — |
| CF-GNNExplainer | perturbation, contrefactuel | arêtes à supprimer | oui (réutilise les poids $W$, gradient) | instance | $O(KN^2)$, $K=500$ |
| CF² | perturbation, factuel + contrefactuel | arêtes + attributs | présenté comme « model-agnostic » ; optimisation par gradient | instance | — ; transductif, lent (GNNX-Bench Annexe K) |
| RCExplainer | perturbation, inductif (factuel ou contrefactuel) | arêtes | `(non verifie)` | instance | plus rapide que CF² car inductif (GNNX-Bench Annexe C.2) |
| CLEAR / GraphCFE | génératif (auto-encodeur variationnel), contrefactuel | graphe contrefactuel | `(non verifie)` | instance | erreurs mémoire sur plusieurs jeux (GNNX-Bench Table 5) |
| GEM, TAGExplainer | perturbation, inductifs | arêtes | `(non verifie)` | instance | — |
| PageRank personnalisé, Distance | référence structurelle | nœuds (convertis en arêtes) | **aucun** accès au modèle | instance | temps de calcul minimal (résumé arXiv de GraphFramEx) |

Lecture pour le projet : les stratégies « voisins immédiats » et « top-k chemins » sont de la famille des références structurelles (éventuellement pondérées par le modèle) ; le « sous-graphe contrefactuel glouton » est une recherche par perturbation, proche de Causal Screening, ZORRO et CF-GNNExplainer ; seule GNN-LRP a pour unité un chemin ; aucune méthode lue ne résume par méta-chemins.

### (b) Métriques d'évaluation

| Métrique | Formule (source) | Ce qu'elle mesure | Écueils connus |
|---|---|---|---|
| Fidelity+ | $\frac{1}{N}\sum_i\big(f(\mathcal{G}_i)_{y_i}-f(\mathcal{G}_i^{1-m_i})_{y_i}\big)$ (survey Eq. 2 ; variante *acc* Eq. 1) | nécessité : chute de la prédiction quand on **retire** l'explication | **hors distribution** : le graphe amputé est atypique, la chute peut venir du décalage et non de l'information (ROAR §1 ; Hase et al. §4 ; Zheng et al. §3.2.1 ; GInX-Eval §4.1) ; dépend de la taille choisie (survey §7.2.5) ; faible dès qu'il existe des preuves redondantes (ROAR §3 ; GInX-Eval Annexe C.1) |
| Fidelity− | $\frac{1}{N}\sum_i\big(f(\mathcal{G}_i)_{y_i}-f(\mathcal{G}_i^{m_i})_{y_i}\big)$ (survey Eq. 4 ; *acc* Eq. 3) | suffisance : écart quand on ne **garde que** l'explication | hors distribution encore plus marqué (explication minuscule isolée) ; optimum trivial avec le graphe entier (Zheng et al. §5.1) ; peu discriminant (KAR dans ROAR §6.3 ; $fid_-\approx0$ pour presque toutes les méthodes, GraphFramEx §5.2.1) |
| PN / PS, Necessity / Sufficiency | indicatrices de changement ou de maintien de la classe prédite (CF² Eq. 13–14 ; GNNX-Bench Table 3) | versions binaires, relatives à $\hat{y}$ | mêmes écueils ; une indicatrice réagit moins qu'une probabilité (le survey, §7.2.1, note que la variante *prob* de Fidelity+ est plus sensible que la variante *acc*) |
| Score de caractérisation | $\dfrac{w_++w_-}{w_+/fid_++w_-/(1-fid_-)}$ (GraphFramEx Eq. 1) | équilibre nécessité / suffisance | hérite des deux problèmes hors distribution ; dépend de $k$ et des poids ; bas dès qu'un terme est bas |
| Sparsity, taille | $\frac{1}{N}\sum_i\big(1-\lvert m_i\rvert/\lvert M_i\rvert\big)$ (survey Eq. 5) ; nombre d'arêtes | compacité | corrélée à la fidélité : comparer à taille égale ; définitions variables (part retirée ou part conservée selon les articles) |
| Fidélité robuste | $Fid_{\alpha_1,+}$, $Fid_{\alpha_2,-}$, $Fid_{\alpha_1,\alpha_2,\Delta}$ (Zheng et al. Eq. 5–6) | nécessité / suffisance par retrait ou ajout **partiel** et aléatoire | hyperparamètres $\alpha_1,\alpha_2,M$ ; coût multiplié par 4 à 17 ; ignore toujours la taille ; validée sur jeux à motifs |
| OAR / SimOAR | $\mathbb{E}_{\mathcal{G}'}\big(f(\mathcal{G}')_c-y_c\big)$, complément perturbé, pondération hors distribution (OAR Déf. 2) | robustesse de la prédiction quand seule l'explication est figée | VGAE à entraîner ; validée contre le rappel de la vérité terrain |
| GInX(t), ROAR | $1-\mathrm{TestAcc}(t)$ après retrait et **réentraînement** (GInX-Eval Eq. 3) | information réellement portée par les arêtes retirées | coût ; mesure agrégée sur un jeu ; le modèle évalué n'est plus le modèle expliqué ; redondance des arêtes ; l'aléatoire dégrade souvent autant que la vérité terrain |
| EdgeRank | $\sum_t(1-t)\,(\mathrm{GInX}(t+0{,}1)-\mathrm{GInX}(t))$ (GInX-Eval Eq. 4) | qualité de l'**ordre** des arêtes | mêmes coûts ; dépend de la grille de $t$ |
| Reproducibility⁺ / ⁻ | $ACC(\Phi_S)/ACC(\Phi)$ et $ACC(\Phi_R)/ACC(\Phi)$ (GNNX-Bench Table 3) | l'explication suffit-elle, ou manque-t-elle, pour réapprendre la tâche | renseigne sur les signaux présents dans les données plus que sur le modèle expliqué (GNNX-Bench §5, « Model Explanation vs. Data Explanation ») ; réentraînement |
| Exactitude contre vérité terrain | AUC sur les arêtes (GNNExplainer §5, PGExplainer §5.3) ; GEA = Jaccard maximal (GraphXAI Eq. 1–2) ; précision, rappel, F1 (CF²) ; distance d'édition (Zheng et al.) | plausibilité : accord avec le motif attendu | le GNN n'utilise pas forcément le motif (Faber et al. ; GraphFramEx Annexe A.5 ; survey §8.3) ; réservée au synthétique ; des références triviales y excellent (PageRank) |
| GEF | $1-\exp(-\mathrm{KL}(f(\mathcal{S}_u)\Vert f(\mathcal{S}_{u'})))$ (GraphXAI Eq. 3) | divergence entre prédiction complète et prédiction sur sous-graphe masqué | hors distribution non quantifié (Zheng et al. §4 ; OAR §4) ; dépend du top-$k$ |
| Infidélité locale | $\frac{1}{\lvert\mathcal{K}\rvert}\sum_{u'}\lVert f(\mathcal{G}_{u'})-f(t(\mathbf{E}_u,\mathcal{G}_{u'}))\rVert_2$ (Agarwal et al. 2022, Déf. 1) | fidélité sur un voisinage de perturbations | une référence aléatoire obtient souvent le meilleur score |
| Stabilité | Jaccard entre ensembles d'arêtes (GNNX-Bench) ; GES = distance cosinus maximale (GraphXAI Eq. 4) ; variation d'exactitude sous bruit (survey §8.4) | robustesse de l'explication au bruit, à la graine, à l'architecture | plusieurs explications de qualité comparable coexistent (GNNX-Bench §4.2) ; niveau de perturbation difficile à fixer (survey §7.2.3) ; baisse sur les graphes denses (GNNX-Bench §4.2) ; la meilleure stabilité peut aller avec une mauvaise exactitude (DeepLift, survey §8.4) |
| Métriques contrefactuelles | taux de prédictions inchangées (↓), taille, parcimonie, exactitude (CF-GNNExplainer §6.3) ; faisabilité par test statistique (GNNX-Bench) | validité, minimalité, plausibilité du contrefactuel | contrefactuel souvent introuvable ou infaisable ; un contrefactuel n'est pas un recours garanti |
| Équité | GECF, GEGF (GraphXAI Eq. 5–6) | préservation de l'équité du modèle par l'explication | exige un attribut protégé |
| Coût | temps par explication, complexité | utilisabilité | dépend du matériel ; le temps d'entraînement des explicateurs inductifs est souvent exclu (PGExplainer §5.3) |

Les écueils suivis d'un renvoi sont énoncés par la source citée ; ceux qui n'en ont pas sont des constats de lecture, déduits des formules ou des protocoles, et non des affirmations d'auteurs.

### (c) Ce que ces travaux impliquent pour l'évaluation d'explications de prédictions de liens sur un graphe de recommandation

1. **Aucun banc d'essai lu n'évalue la prédiction de liens** (GraphFramEx : nœuds ; GInX-Eval : graphes ; GNNX-Bench, GraphXAI, Zheng et al. : nœuds et graphes). La seule mesure disponible (Agarwal et al. 2022, Cora) montre des références aléatoires au niveau des explicateurs : il faut transposer les protocoles et **inclure systématiquement une référence aléatoire**, plus des références structurelles (distance, PageRank personnalisé).
2. **Périmètre** : pour un lien $(u,i)$, le graphe de calcul est l'union des voisinages à $L$ sauts des deux extrémités (SubgraphX §3.6 ; GNNExplainer §4.4). Voisins, chemins, sous-graphe contrefactuel et méta-chemins (par leurs instances) peuvent tous se ramener à un **masque dur d'arêtes**, donc se comparer par les mêmes formules.
3. **Comparer à taille égale** : fixer $k$ arêtes (topk) et tracer les métriques pour plusieurs $k$ ; sinon la fidélité ne fait que refléter la taille (survey §7.2.5 ; GraphFramEx §4.1). La compacité se rapporte séparément.
4. **Déclarer le focus** : *model* (le score que le modèle a produit) pour la fidélité au modèle ; *phenomenon* (le « like » réellement observé en test) pour l'utilité. Les deux classements peuvent diverger, surtout quand le modèle se trompe (GraphFramEx §5.2.2).
5. **Fid+ et Fid− en version probabilité** sur le score du lien (plus sensible que la version indicatrice), résumées par le score de caractérisation à poids égaux ; PN, PS et $F_{NS}$ en donnent la lecture binaire.
6. **Le problème hors distribution est aigu en recommandation** : retirer les arêtes d'un utilisateur modifie son degré, et ne garder que l'explication produit un graphe que le modèle n'a jamais vu. Rapporter aussi les versions robustes de Zheng et al. ($\alpha_1=0{,}1$, $\alpha_2=0{,}9$, $M=50$), proches dans l'esprit de SimOAR (fiche 12e).
7. **Contrôle par réentraînement** (ROAR, GInX-Eval, Reproducibility±) sur un sous-échantillon : retirer les arêtes explicatives des graphes d'entraînement et de test, réajuster, comparer à Random ; privilégier le retrait dur.
8. **Chemins alternatifs** : une explication peut être suffisante sans être nécessaire quand d'autres chemins soutiennent la même prédiction (plusieurs explications suffisantes coexistent, GraphFramEx §4.2 ; nécessité faible sur grands graphes et Reproducibility⁻ proche de 1, GNNX-Bench ; redondance, ROAR §3). Une baisse de Fid+ avec le nombre de chemins alternatifs est donc l'effet structurel à mesurer, pas forcément un défaut de la stratégie.
9. **Densité** : la stabilité baisse sur le jeu le plus dense (GNNX-Bench §4.2) ; sur le graphe le plus dense de CF-GNNExplainer (BA-Shapes), la prédiction résiste plus souvent au contrefactuel (Fidelity 0,39 contre 0,21 et 0,07 sur les deux autres jeux) et les perturbations aléatoires y sont énormes (503 arêtes en moyenne). Prévoir une analyse par tranche de degré.
10. **Stabilité** : indice de Jaccard entre ensembles top-$k$ d'arêtes sous ajout de 1 à 5 arêtes aléatoires, changement de graine et changement d'architecture (GNNX-Bench), en ne retenant que les cas où la prédiction reste la même (survey §7.2.3).
11. **Contrefactuel glouton** : rapporter le taux de bascule, le nombre d'arêtes retirées et la parcimonie (CF-GNNExplainer §6.3), et signaler les cas sans contrefactuel, fréquents selon GNNX-Bench (Table 5).
12. **Vérité terrain** : MovieLens n'en a pas. Pour isoler l'effet de la densité, des communautés et du bruit, planter des motifs dans un graphe synthétique paramétrable à la manière de ShapeGGen, mais vérifier d'abord, par retrait et réentraînement, que le modèle utilise ces motifs (Faber et al. ; GraphFramEx Annexe A.5).
13. **Coût** : temps par explication, en séparant apprentissage préalable et inférence (0,02 s, 16,2 s et 77,8 s par graphe pour PGExplainer, GNNExplainer et SubgraphX, Table 2 de SubgraphX).
14. **Compréhensibilité** : aucune source lue ne fournit de métrique automatique validée ; les substituts sont la taille et la connexité (ratio de composantes connexes, GraphFramEx Annexe C.2), et GNNX-Bench (Annexe F) montre qu'un bon score statistique peut contredire le jugement d'experts. Une évaluation humaine reste nécessaire.
15. **Outillage** : `torch_geometric.explain` (PyG) prévoit un niveau de tâche `edge`, les focus `model` et `phenomenon`, et fournit `fidelity`, `characterization_score` et `unfaithfulness` ; la fidélité robuste et GInX-Eval sont à implémenter ou à reprendre des dépôts des auteurs.

---

<a id="f15"></a>

## 15. Éléments non vérifiés

1. **Faber et al. (KDD 2021)** : texte intégral non consulté (accès fermé). L'intitulé des cinq écueils, le détail des trois bancs d'essai et les résultats ne sont pas vérifiés ; seuls le résumé et les mentions faites par GraphXAI, GraphFramEx et Agarwal et al. le sont.
2. **Identifiants arXiv de Faber et al. et d'OAR** : aucune version trouvée par l'API arXiv (recherche par titre, par auteur et par expression clé). L'absence est constatée, non démontrée.
3. **Venue de GInX-Eval** : seule la bibliographie de Zheng et al. la rattache à l'atelier « XAI in Action » (2023) ; le rattachement de l'atelier à NeurIPS 2023 et le statut de la soumission ICLR 2024 ne sont pas vérifiés (OpenAlex ne connaît que la prépublication).
4. **Pagination définitive du survey** (p. 5782–5799, mai 2023) : reprise de la seule bibliographie de GInX-Eval. Crossref et OpenAlex indiquent encore les pages 1–19 ; OpenAlex confirme le volume 45 et le n° 5.
5. **Résultats présentés uniquement en figures** (GraphFramEx Fig. 3–9 et 13, GInX-Eval Fig. 3–8, GNNX-Bench Fig. 2–3 et annexes, SubgraphX Fig. 5, Zheng et al. Annexe F) : seules les descriptions textuelles des auteurs ont été vérifiées ; aucune valeur n'a été lue sur les courbes.
6. **Formules de la fidélité robuste en version exactitude** : l'Annexe F.7 de Zheng et al. indique qu'elles se construisent « in a similar way » sans les écrire ; non retranscrites.
7. **Accès interne au modèle** requis par RCExplainer, CLEAR / GraphCFE, GEM, TAGExplainer, GSAT et D4Explainer : articles non lus ; ces méthodes ne sont décrites qu'à travers GNNX-Bench et GInX-Eval.
8. **Taille de l'échantillon des corrélations** de la Table 7 de CF².
9. **Dépôts de code** : aucun n'a été exécuté. « Aucune licence déclarée » signifie que l'API GitHub ne détecte pas de licence. L'état de maintenance est déduit de la seule date du dernier *push* au 2026-12-03. Le site `graphframex.ivia.ch` n'a pas pu être consulté (voir fiche 5).
10. **Versions publiées** : les numéros de sections, d'équations et de tables sont ceux des versions arXiv indiquées ; les versions des actes n'ont pas été comparées.
11. **PyG** : seuls la documentation du module `explain` et le code source de `config.py` et des métriques ont été lus ; la prise en charge effective du niveau `edge` par chaque algorithme n'a pas été testée.
