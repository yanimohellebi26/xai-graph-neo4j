# État de l'art (2) — Expliquer la prédiction de liens et la recommandation avec des graphes

Fiches de lecture **vérifiées** pour le projet « Peut-on expliquer une prédiction à partir d'un graphe ? »
(prédiction de liens *utilisateur – aime – film* sur un graphe MovieLens stocké dans Neo4j ; prédicteur transparent par chemins User–Movie–User–Movie de type Adamic-Adar comparé à des boîtes noires FastRP + régression logistique et GNN ; stratégies d'explication par voisins immédiats, top-k chemins avec pénalité de hub, retrait glouton d'arêtes contrefactuel et résumés par méta-chemins ; critères de fidélité, compacité, stabilité, coût et compréhensibilité).

- Date de lecture et de vérification : **3 décembre 2026**.
- Périmètre : explication de la prédiction de liens (fiches 1, 2, 10, 11), recommandation explicable sur graphe de connaissances (fiches 3 à 7), heuristiques classiques de prédiction de liens et argument L3 (fiche 8), FastRP (fiche 9), facteurs humains (fiche 12).
- Ce fichier complète `01_xai_gnn_methodes_et_evaluation.md` (GNNExplainer, PGExplainer, SubgraphX, cadres d'évaluation des explications de GNN) : ces méthodes ne sont pas refichées ici, elles n'apparaissent que comme références de comparaison.

## Comment ces fiches ont été vérifiées

| Élément | Source réellement consultée |
|---|---|
| Métadonnées arXiv (titre, auteurs, versions, commentaire de venue, DOI) | API arXiv (`export.arxiv.org/api/query?id_list=…`) pour tous les identifiants, et page `https://arxiv.org/abs/2302.12465` |
| Texte intégral des articles arXiv | PDF `https://arxiv.org/pdf/<id>` converti avec `pdftotext -layout -enc UTF-8`, lu par plages (numéros de sections, d'équations, de tables de la **version indiquée**) |
| Kelpie (pas de version arXiv) | PDF éditeur ACM récupéré dans l'archive Wayback (copie du 2022-06-17 de `dl.acm.org/doi/pdf/10.1145/3514221.3517887` ; la copie du dépôt IRIS Sapienza archivée le 2024-11-21 a la même taille, 4 260 183 octets, et le même texte) ; version courte SEBD 2022 : `https://ceur-ws.org/Vol-3194/paper23.pdf` ; page 2074 rendue en image pour relire la Figure 7 |
| Adamic & Adar 2003 | préimpression HP Labs (`hpl.hp.com/research/idl/papers/web10/fnn2.pdf`, copie Wayback du 2021-05-15) ; métadonnées de la revue par Crossref |
| Liben-Nowell & Kleinberg 2007 | préimpression des auteurs (`https://www.cs.cornell.edu/home/kleinber/link-pred.pdf`, datée du 8 janvier 2004) ; métadonnées JASIST par Crossref |
| Kovács et al. 2019 | PDF en accès ouvert de *Nature Communications* |
| Daminelli et al. 2015 | arXiv:1504.07011v2 et page HTML en accès ouvert du *New Journal of Physics* (formules TeX, illisibles dans le PDF converti) |
| G. A. Miller 1956 | transcription intégrale « Classics in the History of Psychology » (`http://psychclassics.yorku.ca/Miller/`) ; métadonnées par Crossref |
| DOI, volumes, pages | API Crossref (et OpenAlex, Unpaywall, Semantic Scholar pour Kelpie) |
| Dépôts de code | API REST GitHub (licence, date du dernier *push*, archivage, étoiles), README, `requirements.txt` ou fichiers source, consultés le 2026-12-03 |
| Neo4j Graph Data Science | documentation en ligne « Fast Random Projection » et « Topological link prediction » (version courante affichée : 2026.10) |
| NetworkX | documentation de `shortest_simple_paths` (algorithme dont est adapté le code de PaGE-Link) |

Conventions :

- Le marqueur littéral **`(non verifie)`** (sans accents, pour la recherche plein texte) signale tout élément qui n'a pas pu être confirmé dans une source consultée.
- « §4.2, Eq. 5, Table 2 » renvoient à la numérotation de la **version lue** indiquée dans la référence.
- Les citations sont reproduites mot pour mot en anglais (40 mots au plus) avec la section d'origine ; les coupures de mots en fin de ligne sont recollées, les symboles mathématiques sont retranscrits en texte.
- Les passages introduits par « *Remarque personnelle* » ou « *Lecture critique* » sont des déductions du rédacteur des fiches, pas des affirmations des articles.
- Notation commune : $\Gamma(x)$ ou $N(x)$ = voisins de $x$ ; $k(x)$ ou $D_x$ = degré ; $(s,t)$ ou $\langle h,r,t\rangle$ = lien ou triplet à expliquer ; $\sigma$ = sigmoïde.

## Vérification des identifiants

| # | Travail | Identifiant vérifié (version lue) | Venue vérifiée | Statut |
|---|---|---|---|---|
| 1 | PaGE-Link | arXiv:2302.12465 (v3, 8 mai 2023) ; DOI 10.1145/3543507.3583511 | WWW '23, 11 pages (en-tête du PDF) | identifiants corrects ; **titre exact** : « Path-based *Graph Neural Network* Explanation for Heterogeneous Link Prediction » (et non « Path-based GNN Explanation ») |
| 2 | Kelpie | DOI 10.1145/3514221.3517887 ; **aucune version arXiv** (recherche par titre dans l'API arXiv = 0 résultat) | SIGMOD '22, p. 2062–2075 (Crossref) ; version courte « Explaining Link Prediction with Kelpie », SEBD 2022, CEUR-WS Vol-3194, p. 191–198 | correct |
| 3 | PGPR | arXiv:1906.05237 (v1, 12 juin 2019) ; DOI 10.1145/3331184.3331203 | SIGIR '19, 10 pages | correct |
| 3 bis | CAFE | arXiv:2010.15620 (v1, 29 oct. 2020) ; DOI 10.1145/3340531.3412038 | CIKM '20, 10 pages | correct |
| 4 | Survey KG (Guo et al.) | arXiv:2003.00911 (v1, 28 févr. 2020) | IEEE TKDE 34(8), p. 3549–3568, 2022, DOI 10.1109/TKDE.2020.3028705 (Crossref) | correct ; la version lue est la préimpression arXiv |
| 5 | Survey recommandation explicable (Zhang & Chen) | arXiv:1804.11192 (v10, 13 sept. 2020) | *Foundations and Trends in Information Retrieval* 14(1), p. 1–101, 2020, DOI 10.1561/1500000066 | correct |
| 6 | PRINCE | arXiv:1911.08378 (v4, 24 déc. 2019) ; DOI 10.1145/3336191.3371824 | WSDM '20, 9 pages | correct |
| 7 | Balloccu et al. | arXiv:2204.11241 (v1, 24 avr. 2022) ; DOI 10.1145/3477495.3532041 | SIGIR '22, 11 pages | correct |
| 7 bis | Suite « journal » | arXiv:2209.04954 (v2, 10 nov. 2022) | *Knowledge-Based Systems* 260, article 110098, janv. 2023, DOI 10.1016/j.knosys.2022.110098 (Crossref) | **trouvée** |
| 7 ter | Étude de reproductibilité | arXiv:2301.05944 (v1, 14 janv. 2023) | ECIR 2023, LNCS, p. 3–19, DOI 10.1007/978-3-031-28241-6_1 (Crossref) | ajout (même équipe) |
| 8a | Adamic & Adar | DOI 10.1016/S0378-8733(03)00009-1 | *Social Networks* 25(3), p. 211–230, juil. 2003 | correct ; texte lu = préimpression HP Labs |
| 8b | Liben-Nowell & Kleinberg | DOI 10.1002/asi.20591 | JASIST 58(7), p. 1019–1031, 2007 | correct ; texte lu = préimpression du 8 janv. 2004 |
| 8c | Zhou, Lü, Zhang | arXiv:0901.0553 (v2, 1er juin 2009) ; DOI 10.1140/epjb/e2009-00335-8 | *Eur. Phys. J. B* 71, p. 623–630, 2009 | correct ; **titre exact** : « Predicting Missing Links via Local Information » |
| 8d | Kovács et al. | DOI 10.1038/s41467-019-09177-y | *Nature Communications* 10, article 1240, 18 mars 2019 | correct |
| 8e | Daminelli et al. | arXiv:1504.07011 (v2, 12 déc. 2015) ; DOI 10.1088/1367-2630/17/11/113037 | *New Journal of Physics* 17, 113037, 16 nov. 2015 | correct ; le titre publié contient « for *topological* link prediction » (mot absent du titre de la notice arXiv) |
| 9 | FastRP | arXiv:1908.11512 (v1, 30 août 2019) ; DOI 10.1145/3357384.3357879 | CIKM '19, 10 pages | correct |
| 10 | Borile, Perotti, Panisson | arXiv:2308.01682 (v1, 3 août 2023) | « 1st World Conference on eXplainable Artificial Intelligence (xAI 2023), July 26-28, 2023 - Lisboa » (commentaire arXiv) | correct ; référence des actes `(non verifie)` (Crossref ne retourne pas la version publiée) |
| 11a | Power-Link | arXiv:2401.02290 (v2, 18 oct. 2024) ; DOI 10.1145/3637528.3671683 | KDD '24, 12 pages ; **titre** : « Path-based Explanation for Knowledge Graph Completion » | trouvé et lu |
| 11b | eXpath | arXiv:2412.04846 (v1, 6 déc. 2024) | prépublication (« Submitted to PVLDB volumn 18 », commentaire arXiv) ; acceptation `(non verifie)` | trouvé et lu |
| 11c | LinkLogic | arXiv:2406.00855 (v1, 2 juin 2024) | prépublication ; venue `(non verifie)` | trouvé et lu |
| 11d | GNNShap | arXiv:2401.04829 (v3, 23 févr. 2024) ; DOI 10.1145/3589334.3645599 | WWW '24, p. 827–838 | trouvé et lu ; **classification de nœuds**, pas prédiction de liens |
| 11e | Résumés d'explications par chemins (Pla Karidi & Pitoura) | arXiv:2410.22020 (v2, 7 déc. 2024, version étendue) | ICDE 2025, p. 973–986, DOI 10.1109/ICDE65448.2025.00078 (Crossref) | ajout trouvé par recherche dans l'API arXiv |
| 12a | T. Miller | arXiv:1706.07269 (v3, 15 août 2018) | *Artificial Intelligence* 267, p. 1–38, févr. 2019, DOI 10.1016/j.artint.2018.07.007 | correct |
| 12b | Doshi-Velez & Kim | arXiv:1702.08608 (v2, 2 mars 2017) | prépublication arXiv | correct |
| 12c | Lipton | arXiv:1606.03490 (v3, 6 mars 2017) | atelier WHI @ ICML 2016 (commentaire arXiv) ; *ACM Queue* 16(3), p. 31–57, 2018 ; *Commun. ACM* 61(10), p. 36–43, 2018 (Crossref) | correct |
| 12d | Rudin | arXiv:1811.10154 (v3, 22 sept. 2019) | *Nature Machine Intelligence* 1(5), p. 206–215, 2019, DOI 10.1038/s42256-019-0048-x | correct |
| 12e | G. A. Miller | DOI 10.1037/h0043158 | *Psychological Review* 63(2), p. 81–97, 1956 | correct |
| 12f | Lage et al. (complément) | arXiv:1902.00006 (v2, 28 août 2019) | prépublication arXiv ; correspondance avec l'article HCOMP 2019 des mêmes auteurs `(non verifie)` | ajout |

## Sommaire

1. [PaGE-Link](#f1) (Zhang et al., WWW 2023)
2. [Kelpie](#f2) (Rossi et al., SIGMOD 2022)
3. [PGPR](#f3) (Xian et al., SIGIR 2019) et [CAFE](#f3b) (Xian et al., CIKM 2020)
4. [Survey KG et recommandation](#f4) (Guo et al., TKDE)
5. [Survey recommandation explicable](#f5) (Zhang & Chen, FnTIR 2020)
6. [PRINCE](#f6) (Ghazimatin et al., WSDM 2020)
7. [Qualité des chemins d'explication](#f7) (Balloccu et al., SIGIR 2022 ; suites KBS 2023 et ECIR 2023)
8. [Heuristiques classiques et argument L3](#f8) : Adamic & Adar, Liben-Nowell & Kleinberg, Zhou-Lü-Zhang, Kovács et al., Daminelli et al.
9. [FastRP](#f9) (Chen et al., CIKM 2019)
10. [Évaluer les explications de prédiction de liens](#f10) (Borile, Perotti, Panisson, 2023)
11. [Travaux récents 2023–2025](#f11) : Power-Link, eXpath, LinkLogic, GNNShap, résumés d'explications par chemins
12. [Facteurs humains](#f12) : T. Miller, Doshi-Velez & Kim, Lipton, Rudin, G. A. Miller, Lage et al.
13. [Réponses directes aux questions Q1–Q10](#f13)
14. [Éléments non vérifiés](#f14)
15. [Synthèse](#f15) : (a) tableau comparatif, (b) ce qui reste ouvert

---

<a id="f1"></a>

### 1. PaGE-Link - PaGE-Link: Path-based Graph Neural Network Explanation for Heterogeneous Link Prediction

- **Référence** : Shichang Zhang, Jiani Zhang, Xiang Song, Soji Adeshina, Da Zheng, Christos Faloutsos, Yizhou Sun. *Proceedings of the ACM Web Conference 2023* (WWW '23), Austin, 1–5 mai 2023, 11 pages. DOI 10.1145/3543507.3583511. arXiv:2302.12465 (v3). <https://arxiv.org/abs/2302.12465>
- **Problème** : expliquer *a posteriori*, lien par lien, pourquoi un modèle GNN de prédiction de liens $\Phi$ (encodeur à $L$ couches + tête, par exemple un produit scalaire, §3) prédit le lien $(s,t)$ dans un graphe **hétérogène**. Trois difficultés propres à la tâche (§1) : (1) *connection interpretability* — un sous-graphe sans contrainte de forme est souvent déconnecté de $s$, de $t$ ou des deux ; (2) passage à l'échelle — le graphe de calcul d'une paire contient environ $2m$ arêtes au lieu de $m$ pour un nœud, donc $O(2^m)$ fois plus de sous-graphes candidats ; (3) hétérogénéité des types de nœuds et d'arêtes. Formulation (Problème 4.2) : étant donné $\Phi$, le graphe de calcul $\mathcal{G}_c$ et un budget $B$ (nombre maximal d'arêtes), trouver $\mathcal{P} = \{p \mid p$ chemin $s$–$t$ de longueur au plus $l_{max}$ dont chaque nœud a un degré inférieur à $D_{max}\}$, avec $\lvert\mathcal{P}\rvert\, l_{max} \le B$, les chemins devant être influents pour la prédiction, concis et informatifs.
- **Idée / méthode** (Algorithme 1) :
  1. **Graphe de calcul** (§3) : ego-graphe à $L$ sauts de la paire, $\mathcal{V}_c = \{v \mid dist(v,s)\le L \text{ ou } dist(v,t)\le L\}$ ; la prédiction ne dépend que de lui : $\Phi(\mathcal{G},(s,t)) \equiv \Phi(\mathcal{G}_c,(s,t))$.
  2. **Élagage k-core** (§5.1) : suppression récursive des nœuds de degré $< k$ jusqu'à obtenir le plus grand sous-graphe de degré minimal $k$, avec une condition ajoutée : **ne jamais supprimer $s$ ni $t$**. Justification : les nœuds du 1-shell (feuilles, ou qui le deviennent) ne peuvent pas appartenir à un chemin $s$–$t$. Théorème 5.1 (Pittel, Spencer, Wormald) : sur un graphe aléatoire $G(n,d)$ de degré moyen 7, le 5-core conserve environ 0,69 des nœuds et des arêtes. Étape optionnelle : retirer les nœuds de très fort degré, jugés génériques. Valeurs du dépôt (`config.yaml`) : `k_core` = 3 (AugCitation), 2 (synthétique).
  3. **Apprentissage de masques hétérogènes contraints par les chemins** (§5.2) : un masque réel $\mathcal{M}^r$ par type d'arête $r$ ; le graphe masqué a pour arêtes $\mathcal{E}\odot\sigma(\mathcal{M})$ (poids d'arête dans le passage de messages). Deux termes de perte :

     $$\mathcal{L}_{pred}(\mathcal{M}) = -\log P_\Phi\big(Y=1 \mid \mathcal{G}=(\mathcal{V},\, \mathcal{E}\odot\sigma(\mathcal{M})),\, (s,t)\big) \qquad \text{(Eq. 1)}$$

     $$\mathcal{L}_{path}(\mathcal{M}) = -\sum_{r\in\mathcal{R}}\Big(\alpha \sum_{\substack{e\in\mathcal{E}_{path}\\ \tau(e)=r}} \mathcal{M}^r_e \;-\; \beta \sum_{\substack{e\in\mathcal{E},\; e\notin\mathcal{E}_{path}\\ \tau(e)=r}} \mathcal{M}^r_e\Big) \qquad \text{(Eq. 2)}$$

     $\mathcal{L}_{pred}$ est la forme « information mutuelle » de GNNExplainer : le sous-graphe masqué doit suffire à prédire le lien (des régularisations d'entropie et de norme du masque « are often included », §5.2). $\mathcal{L}_{path}$ augmente les poids des arêtes de $\mathcal{E}_{path}$ et diminue les autres ; $\alpha$ et $\beta$ pondèrent les deux forces.
  4. **Construction de $\mathcal{E}_{path}$ : score de chemin et pénalité de hub** (Eq. 3–4) :

     $$Score(p) = \log \prod_{e=(u,v)\in p} \frac{P(e)}{D_v} = \sum_{e=(u,v)\in p} Score(e), \qquad Score(e) = \log \sigma\big(\mathcal{M}^{\tau(e)}_e\big) - \log(D_v)$$

     $P(e)=\sigma(\mathcal{M}_e)$ est la probabilité que $e$ appartienne à l'explication (approximation de champ moyen pour la probabilité jointe), **normalisée par le degré $D_v$ du nœud d'arrivée** ; le logarithme transforme le produit en somme. Les chemins de plus fort score sont obtenus par l'**algorithme de plus court chemin de Dijkstra** avec pour distance de chaque arête $-Score(e)$ ; $\mathcal{E}_{path}$ = arêtes des **cinq** plus courts chemins. *Remarque personnelle* : $-Score(e) = \log D_v - \log\sigma(\mathcal{M}_e) \ge 0$ puisque $\sigma\le 1$ et $D_v\ge 1$, ce qui rend Dijkstra applicable.
  5. **Mise à jour** : $\mathcal{M}^{(t+1)} = \mathcal{M}^{(t)} - \eta\,\nabla\big(\mathcal{L}_{pred}(\mathcal{M}^{(t)}) + \mathcal{L}_{path}(\mathcal{M}^{(t)})\big)$ jusqu'à convergence ou $T$ itérations ; $\mathcal{E}_{path}$ est recalculé à chaque itération.
  6. **Génération des chemins** (§5.3) : une dernière recherche de plus courts chemins sur le masque final ; on garde les meilleurs chemins dans la limite du budget $B$.
  - **Pénalisation des hubs, à trois niveaux** : contrainte $D_{max}$ dans la définition du problème (§4) ; retrait optionnel des nœuds de très fort degré à l'élagage (§5.1, paramètre `prune_max_degree` du code) ; terme $-\log(D_v)$ dans le coût de chaque arête (Eq. 4). Exemple des auteurs (§4) : un chemin passant par l'attribut générique « grocery » est moins informatif qu'un chemin passant par « vanilla ».
  - **Détails vérifiés dans le code** (`explainer.py`, `utils.py`) : coût d'arête $(u,v)$ = `log(in_degree(v)) - log(eweight)`, le log-degré de $s$ et de $t$ étant mis à 0 ; k plus courts chemins simples par un Dijkstra bidirectionnel, « Adapted from NetworkX shortest_simple_paths » (la documentation NetworkX indique que cette procédure est fondée sur l'algorithme de Yen, $O(KN^3)$ pour les $K$ premiers chemins) ; la perte de chemin est codée avec des **moyennes** : `alpha * (-moyenne des poids sur chemins) + beta * (moyenne des poids hors chemins)`, soit une variante de l'Eq. 2 écrite avec des sommes ; `alpha` = `beta` = 1,0 ; 50 époques (AugCitation) ou 20 (synthétique) ; optimiseur Adam avec arrêt anticipé quand la norme des poids varie de moins de $10^{-3}$ ; la boucle additionne seulement `pred_loss + path_loss` (pas de régularisation explicite dans `get_edge_mask`) ; longueur maximale des chemins extraits : 3 (`max_path_length=3`).
  - **Complexité** (§5.4, Table 3, $T$ = nombre d'époques) : PaGE-Link $O(\lvert\mathcal{E}_c\rvert + \lvert\mathcal{E}^k_c\rvert T)$ ; GNNExplainer $O(\lvert\mathcal{E}_c\rvert T)$ ; PGExplainer $O(\lvert\mathcal{E}\rvert T)$ à l'entraînement puis $O(\lvert\mathcal{E}_c\rvert)$ à l'inférence ; SubgraphX $\Theta(\lvert\mathcal{V}_c\rvert\,\hat{D}^{2B_{node}-2})$. Proposition 4.1 : dans $G(n,d)$, le nombre attendu de chemins entre deux nœuds est négligeable devant le nombre de sous-graphes induits par arêtes ($Z_{n,d} = o(S_{n,d})$, avec $S_{n,d} = 2^{d\binom{n}{2}}$).
- **Protocole d'évaluation** :
  - *Jeux de données* (§6.1) — aucun jeu de référence n'existant pour l'explication de liens hétérogènes, les auteurs en construisent deux. **AugCitation** : réseau de citations AMiner (types auteur, article, référence, domaine « fos » ; arêtes *cites*, *writes*, *in*) augmenté d'arêtes *likes* (auteur, article) : une arête $(s,t)$ est ajoutée s'il existe au moins un chemin de longueur inférieure à $l_{max}$ dont les nœuds intermédiaires ont un degré borné par $D_{max}$. **UserItemAttr** : graphe synthétique (utilisateur, objet, attribut) ; arêtes *has* et *hidden prefers* tirées au hasard, *buys* créées si l'utilisateur préfère un attribut de l'objet puis par un mécanisme de filtrage collaboratif, les *hidden prefers* étant ensuite supprimées ; arêtes *likes* à prédire créées comme pour AugCitation.
  - *Vérité terrain* : l'ensemble des chemins satisfaisant les deux contraintes, limité aux $P_{max}$ chemins de plus petite somme de degrés. Table 5 : $l_{max}=3$, $P_{max}=5$, $D_{max}=30$ (AugCitation) ou 15 (UserItemAttr). Tailles des graphes : non données dans l'article `(non verifie)`.
  - *Modèle expliqué* (§6.2) : encodeur RGCN + produit scalaire, entropie croisée, découpage 7:1:2 des arêtes du type à prédire.
  - *Références* : GNNExp-Link et PGExp-Link, réimplémentations hétérogènes de GNNExplainer et PGExplainer ; SubgraphX écarté pour son coût.
  - *Métriques* : (1) **ROC-AUC du masque** — les arêtes des chemins de vérité terrain sont les positifs, les poids de $\mathcal{M}$ les scores (protocole de PGExplainer) ; (2) **path hit rate** (Annexe E) — avec les $B$ arêtes de plus fort poids, l'explication contient-elle au moins un chemin complet de la vérité terrain ? ; (3) évaluation humaine (§7).
- **Résultats principaux** :

  | ROC-AUC du masque (Table 4) | GNNExp-Link | PGExp-Link | PaGE-Link |
  |---|---|---|---|
  | AugCitation | 0,829 | 0,586 | **0,928** |
  | UserItemAttr | 0,608 | 0,578 | **0,954** |

  | Path hit rate (Table 6) | B | GNNExp-Link | PGExp-Link | PaGE-Link |
  |---|---|---|---|---|
  | AugCitation | 10 / 50 / 100 / 200 | 0,000 / 0,002 / 0,019 / 0,064 | 0,000 / 0,000 / 0,000 / 0,002 | 0,007 / 0,194 / 0,425 / 0,645 |
  | UserItemAttr | 10 / 50 / 100 / 200 | 0,000 / 0,008 / 0,016 / 0,046 | 0,000 / 0,032 / 0,039 / 0,101 | 0,163 / 0,705 / 0,790 / 0,907 |

  - Le « 9 – 35 % » du résumé correspond aux écarts d'AUC avec la meilleure référence (0,928 contre 0,829 ; 0,954 contre 0,608).
  - Passage à l'échelle : temps de calcul linéaire en nombre d'arêtes sur dix graphes synthétiques de 20 à 5 500 arêtes dans $\mathcal{G}_c$ (§6.3, Fig. 2b).
  - **Évaluation humaine** (§7) : 100 liens prédits tirés du jeu de test d'AugCitation ; pour chacun, les trois explications sont montrées sans nom de méthode (structure et types, comme en Fig. 5) à des étudiants, post-doctorants, ingénieurs, chercheurs et professeurs, avec ou sans connaissance des GNN ; question à choix unique ; au moins trois réponses par question ; **340 évaluations, 78,79 % choisissent PaGE-Link**.
  - Études de cas (Fig. 5–6) : avec le même budget de trois arêtes, PaGE-Link renvoie un chemin par un coauteur ; les chemins retenus sont de longueur 3 et évitent les domaines génériques (« Computer Science »).
- **Limites** :
  - *Dans l'article* : pas de section « limites ». Restrictions explicites : seules les **prédictions positives** sont expliquées (« Negative predictions […] not in the scope », §5.1) ; SubgraphX n'est pas comparé (§6.2) ; la vérité terrain est construite par les auteurs faute de référence (§6).
  - *Lecture critique* : la vérité terrain (chemins courts, nœuds de faible degré, tri par somme des degrés) encode le même a priori que le score de chemin (Eq. 3–4) : l'AUC mesure donc en partie l'accord entre deux formulations d'un même a priori. Aucune métrique de fidélité au modèle (variation de la prédiction quand on retire ou isole les chemins) n'est rapportée. L'explication reste un masque appris par descente de gradient pour **chaque** lien ($T$ époques).
  - *Power-Link, §5.2* : la recherche de plus courts chemins n'est pas parallélisable ; appliquée à un masque encore mal appris, elle peut renforcer des chemins sans intérêt (bruit propagé d'époque en époque) ; « PaGE-Link often generates similar explanations as the GNNExplainer ». *Power-Link, Table 3* : 7,99 s par explication en moyenne (graphes de 2 335 nœuds et 51 649 arêtes en moyenne) contre 2,369 s pour Power-Link.
- **Code** : <https://github.com/amazon-science/page-link-path-based-gnn-explanation> — PyTorch + DGL (« tested with » Python 3.10.6, PyTorch 1.12.1, DGL 0.9.1, README), licence MIT-0, 29 étoiles, 8 commits, dépôt créé le 2023-05-02, dernier *push* le 2024-06-18, non archivé, 8 tickets ouverts : code de recherche figé plutôt que bibliothèque maintenue. Contient les deux jeux de données, un modèle RGCN pré-entraîné et les deux références adaptées.
- **Citations utiles** :
  > "Our design principle is that a good explanation should be concise and informative, so we define the explanation to contain only short paths without high-degree nodes." — §4

  > "We let E_path be the set of edges in the top five shortest paths found by Dijkstra's algorithm." — §5.2

  > "Evaluation is a general challenge when studying model explainability since standard datasets do not have ground truth explanations." — §6
- **À retenir pour le projet** : le score $\log\sigma(\mathcal{M}_e) - \log D_v$ est la forme la plus proche de notre « top-k chemins avec pénalité de hub » ; la limite « chemins de longueur 3 » est reprise telle quelle ; le protocole (budget d'arêtes commun à toutes les méthodes, question à choix forcé) est réutilisable pour notre critère de compréhensibilité.

---

<a id="f2"></a>

### 2. Kelpie - Explaining Link Prediction Systems based on Knowledge Graph Embeddings

- **Référence** : Andrea Rossi, Donatella Firmani, Paolo Merialdo, Tommaso Teofili. *Proceedings of the 2022 International Conference on Management of Data* (SIGMOD '22), Philadelphie, 12–17 juin 2022, p. 2062–2075. DOI 10.1145/3514221.3517887. Version courte : « Explaining Link Prediction with Kelpie », SEBD 2022, CEUR-WS Vol-3194, p. 191–198, <https://ceur-ws.org/Vol-3194/paper23.pdf>.
- **Problème** : les modèles de prédiction de liens par plongements de graphes de connaissances (TransE, ComplEx, ConvE…) sont opaques. Les méthodes de saillance (LIME, SHAP, ANCHOR) ne s'appliquent pas : les « attributs d'entrée » sont des composantes de vecteurs, non interprétables (§3.1). Kelpie explique une prédiction de queue $\langle h,r,t\rangle$ (ou de tête) par **le plus petit ensemble de faits d'entraînement mentionnant $h$** qui l'a rendue possible : explication locale, *a posteriori*, dont l'unité est le fait d'entraînement.
- **Idée / méthode** :
  - *Cadre* (§2.1) : $t = \arg\max_{e\in\mathcal{E}} \phi(h,r,e)$ (Eq. 1) ; $tailRank(h,r,t) = \lvert\{e\in\mathcal{E} \mid \phi(h,r,e) \ge \phi(h,r,t)\}\rvert$ (Eq. 2), en réglage filtré.
  - **Explication nécessaire** (§2.2) : le plus petit ensemble $X_n^*$ de faits d'entraînement mentionnant $h$ qui, **retiré** de $\mathcal{G}_{train}$, fait passer la prédiction de tête de classement de $\langle h,r,?\rangle$ à une entité $e\ne t$.
  - **Explication suffisante** (§2.2) : étant donné un ensemble $C$ d'entités aléatoires pour lesquelles le modèle ne prédit pas $\langle c,r,t\rangle$, le plus petit ensemble $X_s^*$ de faits de $h$ qui, **ajouté** à tout $c\in C$ (en remplaçant $h$ par $c$), fait de $t$ la queue de tête de classement de $\langle c,r,?\rangle$ (« conversion »).
  - **Pipeline** (§4, Fig. 1) :
    1. **Pre-Filter** (§4.1) : pour chaque fait $\langle h,s,q\rangle$ ou $\langle q,s,h\rangle$ de $\mathcal{G}^h_{train}$, *promisingness* = longueur du plus court chemin **non orienté** de $q$ à $t$ (parcours en largeur, en ignorant $\langle h,r,t\rangle$) ; on garde les $k$ faits les plus prometteurs, $k=20$, d'où $\mathcal{F}^h_{train}$.
    2. **Relevance Engine** (§4.2) : estime l'effet qu'aurait un réentraînement complet grâce au **post-training** : on ajoute au modèle déjà entraîné une entité fictive (*mimic*) dont seul le plongement est appris, tous les autres paramètres étant gelés. *Mimic* homologue $h'$ : mêmes faits que $h$. *Mimic* non homologue : faits de $h$ privés de $X_n$ ($h'_{-X_n}$) ou faits de $c$ augmentés de $X_s$ ($c'_{+X_s}$). Pertinences (Algorithmes 1 et 2) :

       $$\xi_n^{X_n} = tailRank(h'_{-X_n}, r, t) - tailRank(h', r, t) \;\in [0, \lvert\mathcal{E}\rvert - 1]$$

       $$\xi_s^{X_s} = \frac{1}{\lvert C\rvert}\sum_{c\in C} \frac{tailRank(c', r, t) - tailRank(c'_{+X_s}, r, t)}{tailRank(c', r, t) - 1}$$

       (la seconde vaut 1 quand toutes les entités sont converties, et peut être négative).
    3. **Explanation Builder** (§4.3, Algorithme 3) : l'espace des combinaisons est découpé par taille $i = 1..i_{max}$ avec $i_{max}=4$. Pertinence individuelle de chaque fait, puis, pour chaque taille, pertinence *préliminaire* d'une combinaison = moyenne des pertinences individuelles ; visite par pertinence préliminaire décroissante et calcul de la pertinence réelle ; **acceptation** dès que la pertinence dépasse un seuil ($\xi_{s0}=0{,}9$ ; $\xi_{n0}=5$) ; abandon stochastique de la taille $i$ avec probabilité $1-\rho_i$, où $\rho_i$ = pertinence courante / meilleure pertinence rencontrée (en pratique moyenne des 10 dernières) ; à défaut, on renvoie la meilleure combinaison trouvée. Inspiré du recuit simulé adaptatif.
  - Comparaison à SHAP (§4.3) : pour les mêmes prédictions, quelques dizaines à centaines de visites (post-entraînements) contre des centaines de milliers pour KernelSHAP.
- **Protocole d'évaluation** (§5) :
  - Jeux : FB15k, WN18, FB15k-237, WN18RR, YAGO3-10 (*remarque* : dans la Table 1 extraite, les lignes FB15k-237 et WN18 semblent interverties, comparer avec la Table 1 d'eXpath). Modèles : TransE, ComplEx, ConvE. Références : DP (*data poisoning* de Zhang et al., réimplémenté), Criage (non applicable à TransE), et K1 (Kelpie limité à un seul fait).
  - Méthode de bout en bout (§5.3), 100 prédictions de queue correctes tirées au hasard par couple modèle–jeu : *nécessaire* — on retire les faits des explications, on **réentraîne**, et on mesure $\Delta H@1$ et $\Delta MRR$ sur ces prédictions (valeurs d'origine 1,0 ; plus c'est négatif, mieux c'est) ; *suffisant* — 10 entités aléatoires par prédiction, soit 1 000 prédictions fictives, on ajoute les faits, on réentraîne et on mesure le gain de $H@1$ et de $MRR$ (valeurs d'origine 0).
  - $H@K = \lvert\{t\in T : t\le K\}\rvert / \lvert T\rvert$ (Eq. 3) ; $MRR$ = moyenne des inverses des rangs (Eq. 4).
  - Minimalité (§5.4) : on retire de chaque explication un sous-ensemble aléatoire, on réentraîne, on mesure la perte relative d'efficacité.
  - Étude utilisateur (§5.7) : 36 prédictions correctes de ComplEx et TransE sur YAGO3-10, 3 questions chacune (108 questions), 44 participants (22 femmes, 22 hommes, 23 à 79 ans, majoritairement non informaticiens).
- **Résultats principaux** :

  | $\Delta H@1$, explications **nécessaires** (Table 3) | FB15k | WN18 | FB15k-237 | WN18RR | YAGO3-10 |
  |---|---|---|---|---|---|
  | ComplEx — Kelpie | −0,850 | −0,910 | −0,590 | −0,980 | −0,960 |
  | ComplEx — K1 | −0,580 | −0,680 | −0,440 | −0,700 | −0,870 |
  | ComplEx — DP | −0,540 | −0,800 | −0,340 | −0,750 | −0,810 |
  | ComplEx — Criage | −0,030 | −0,050 | −0,090 | −0,180 | −0,05 |
  | TransE — Kelpie / DP | −0,490 / −0,380 | −0,920 / −0,900 | −0,540 / −0,460 | −0,920 / −0,770 | −0,740 / −0,670 |
  | ConvE — Kelpie / DP | −0,710 / −0,350 | −0,930 / −0,790 | −0,430 / −0,290 | −0,980 / −0,850 | −0,980 / −0,880 |

  | $\Delta H@1$, explications **suffisantes** (Table 4) | FB15k | WN18 | FB15k-237 | WN18RR | YAGO3-10 |
  |---|---|---|---|---|---|
  | ComplEx — Kelpie / DP | +0,945 / +0,910 | +0,953 / +0,931 | +0,377 / +0,245 | +0,834 / +0,836 | +0,858 / +0,835 |
  | ConvE — Kelpie / DP | +0,677 / +0,234 | +0,903 / +0,396 | +0,225 / +0,202 | +0,827 / +0,373 | +0,799 / +0,366 |
  | TransE — Kelpie / DP | +0,319 / +0,273 | +0,259 / +0,183 | +0,128 / +0,051 | +0,117 / +0,082 | +0,048 / +0,036 |

  | Longueur moyenne des explications (Table 5) | FB15k | WN18 | FB15k-237 | WN18RR | YAGO3-10 |
  |---|---|---|---|---|---|
  | Nécessaires — TransE / ComplEx / ConvE | 2,78 / 3,40 / 3,36 | 2,17 / 3,39 / 2,91 | 2,50 / 3,83 / 2,26 | 1,67 / 3,16 / 2,66 | 1,99 / 2,27 / 1,73 |
  | Suffisantes — TransE / ComplEx / ConvE | 1,89 / 1,40 / 1,83 | 1,02 / 1,00 / 1,01 | 3,43 / 2,51 / 3,09 | 1,67 / 1,00 / 1,04 | 1,45 / 1,04 / 1,18 |

  - Tailles typiques : **1 à 4 faits** (plafond $i_{max}=4$) ; les explications nécessaires sont toujours plus longues que les suffisantes (§5.4). Minimalité (Table 6) : retirer une partie d'une explication lui fait perdre de 39,0 % à 76,1 % de son effet sur $H@1$ en nécessaire, et de 35,4 % à 100 % en suffisant.
  - K1 (un seul fait) fait presque toujours moins bien que Kelpie complet : les combinaisons de faits sont nécessaires (§5.3).
  - Coût (§5.5, Fig. 5–6) : extraction « in seconds or minutes » (axe de la Fig. 5 gradué de $10^2$ à $10^3$ s, lecture approximative) ; sans Pre-Filter, croissance presque exponentielle avec le degré de l'entité ; avec, temps stables.
  - Étude utilisateur (Fig. 7, relue sur l'image de la page) : clarté de la notion 8,60/10 ; 84,9 % de bonnes réponses sur l'effet de l'explication (5,4 % « Nothing would change », 6,6 % « Do not know », 3,0 % réponse fausse) ; confiance 7,08/10 pour ComplEx contre 5,61/10 pour TransE. (Le texte parle de 36 prédictions puis de « 40 predictions » pour la figure : incohérence de l'article.)
  - Cas d'usage (§5.6) : mise en évidence d'un biais de YAGO3-10 (lieu de naissance « expliqué » par le club de football).
- **Limites** :
  - *Dans l'article* : explications **locales**, limitées aux faits mentionnant $h$ (§2.2) ; le Relevance Engine doit connaître le modèle (les deux autres modules en sont indépendants, §4.2) ; implémentation limitée aux modèles à base de faits, les modèles contextuels (chemins, types, temps) étant renvoyés aux travaux futurs (§6) ; toutes les méthodes sont moins efficaces sur FB15k-237 (biais du jeu) et les explications suffisantes de TransE sont inefficaces sur WN18RR et YAGO3-10 (§5.3).
  - *Lecture critique* : le post-training n'est qu'une approximation du réentraînement ; le plafond de 4 faits et le filtre à 20 faits bornent ce qui peut être trouvé ; la validation de bout en bout exige de réentraîner le modèle, ce qui n'est pas transposable à un usage interactif.
  - *eXpath, §1–2.2* : explications par faits à un saut, sans justification sémantique ni contexte multi-relationnel.
- **Code** : <https://github.com/AndRossi/Kelpie> — Python, PyTorch (1.7.1 utilisé, Python 3.7+, README), licence MIT, 47 étoiles, 222 commits, dernier *push* le 2025-01-16, non archivé. Contient les jeux, les modèles entraînés, les références DP et Criage et les scripts de reproduction.
- **Citations utiles** :
  > "we define a necessary explanation as the smallest set of training facts featuring h that, if removed from G_train, lead the model to change the top ranking prediction for ⟨h, r, ?⟩ to any entity e ≠ t." — §2.2

  > "Models can yield predictions by leveraging multiple pieces of evidence: a correct explanation should encompass them all." — §4

  > "Under the same model and dataset, necessary explanations are always longer than sufficient ones." — §5.4
- **À retenir pour le projet** : les définitions « nécessaire » et « suffisante » donnent le vocabulaire de notre retrait glouton d'arêtes (nécessité) et d'un éventuel test d'insertion (suffisance) ; la recherche par tailles croissantes guidée par les pertinences individuelles est une alternative peu coûteuse au glouton pur ; tailles observées : 1 à 4 éléments.

---

<a id="f3"></a>

### 3. PGPR - Reinforcement Knowledge Graph Reasoning for Explainable Recommendation

- **Référence** : Yikun Xian, Zuohui Fu, S. Muthukrishnan, Gerard de Melo, Yongfeng Zhang. SIGIR '19, Paris, 21–25 juillet 2019, 10 pages. DOI 10.1145/3331184.3331203. arXiv:1906.05237 (v1). <https://arxiv.org/abs/1906.05237>
- **Problème** : recommander **et** expliquer dans un même processus. Problème KGRE-Rec (Déf. 3.2) : étant donné un graphe de connaissances $\mathcal{G}_R$, un utilisateur $u$ et des entiers $K$ et $N$, trouver $N$ objets, chacun associé à **un** chemin de raisonnement $p_k(u, i_n)$ avec $2\le k\le K$. Les auteurs écartent (i) les explications *a posteriori* par appariement de plongements (Ai et al.), « detached from the actual decision-making process » (§3.1), et (ii) l'énumération de tous les chemins utilisateur–objet (Wang et al.), impraticable à grande échelle (§1).
- **Idée / méthode** :
  - *Processus de décision markovien* (§3.2), après ajout d'arêtes inverses et de boucles « no-op ». État $s_t = (u, e_t, h_t)$ (utilisateur de départ, entité atteinte, historique des $k$ derniers pas). Action $a_t = (r_{t+1}, e_{t+1})$ : une arête sortante de $e_t$ vers une entité non visitée. **Élagage des actions conditionné par l'utilisateur** (Eq. 1) : $\tilde{A}_t(u) = \{(r,e) \mid rank(f((r,e)\mid u)) \le \alpha,\ (r,e)\in A_t\}$, $\alpha$ bornant la taille de l'espace d'actions (250 dans les expériences). Récompense terminale « douce » (Eq. 2) : $R_T = \max\big(0,\ f(u,e_T) / \max_{i\in\mathcal{I}} f(u,i)\big)$ si $e_T$ est un objet, 0 sinon.
  - *Objectif* (Eq. 4) : $J(\theta) = \mathbb{E}_\pi\big[\sum_{t=0}^{T-1}\gamma^t R_{t+1} \mid s_0 = (u,u,\varnothing)\big]$, optimisé par REINFORCE avec ligne de base : réseau de politique $\pi(\cdot\mid s,\tilde{A}_u) = softmax(\tilde{A}_u\odot(xW_p))$ et réseau de valeur $\hat v(s) = xW_v$ partageant $x = dropout(\sigma(dropout(\sigma(sW_1))W_2))$ (Eq. 5–7, $\sigma$ = ELU), régularisation par l'entropie de la politique, gradient $\nabla_\Theta J = \mathbb{E}_\pi[\nabla_\Theta\log\pi_\Theta(\cdot\mid s,\tilde{A}_u)\,(G-\hat v(s))]$ (Eq. 8).
  - *Fonction de score multi-sauts* (§3.3, Eq. 9), utilisée pour l'élagage et la récompense : pour un motif « 1-reverse » $\tilde r_{k,j}$ ($j$ relations directes puis $k-j$ inverses),

    $$f(e_0, e_k \mid \tilde r_{k,j}) = \Big\langle \mathbf{e}_0 + \sum_{s=1}^{j}\mathbf{r}_s,\ \mathbf{e}_k + \sum_{s=j+1}^{k}\mathbf{r}_s \Big\rangle + b_{e_k}$$

    (cas $k=j=1$ : score translationnel $\langle \mathbf{e}_0+\mathbf{r}_1, \mathbf{e}_k\rangle + b_{e_k}$, Eq. 11) ; plongements appris par échantillonnage négatif (Eq. 12–14).
  - **Comment les chemins d'explication sont trouvés** (§3.4, Algorithme 1) : recherche en faisceau guidée par la politique. À chaque pas $t$, pour chaque chemin partiel, on garde les $K_t$ actions de plus forte probabilité $\pi(a\mid s_{t-1},\tilde{A}_{u,t-1})$ ; la probabilité générative d'un chemin est le produit des probabilités de ses actions, sa récompense est cumulée. On ne garde que les chemins qui se terminent sur un objet ; pour chaque paire $(u,i_n)$, **le chemin de plus forte probabilité générative est retenu comme explication** ; les objets sont classés par récompense de chemin.
- **Protocole d'évaluation** (§4) :
  - Quatre jeux Amazon : CDs & Vinyl, Clothing, Cell Phones, Beauty ; 5 types d'entités (User, Item, Feature, Brand, Category) ; le texte annonce 7 types de relations, la Table 1 en liste 8 (Purchase, Mention, Described_by, Belong_to, Produced_by, Also_bought, Also_viewed, Bought_together). Mots-attributs filtrés par TF-IDF. 70 % des achats en entraînement, 30 % en test.
  - Références : BPR, BPR-HFT, VBPR, TransRec, DeepCoNN, CKE, JRL. Métriques : NDCG, Recall, Hit Ratio, Precision sur le top 10.
  - Réglages : longueur maximale des chemins 3 ; plongements de dimension 100 ; espace d'actions élagué à 250 ; *action dropout* 0,5 ; $\gamma=0{,}99$ ; 50 époques (Adam) ; tailles de faisceau $(K_1,K_2,K_3) = (20,10,1)$ pour CDs & Vinyl et $(25,5,1)$ ailleurs.
  - **La qualité des explications n'est pas mesurée** : seules sont rapportées la précision de la recommandation, des statistiques de recherche de chemins (Table 3) et une étude de cas qualitative (§5). Ni étude utilisateur, ni métrique de fidélité.
- **Résultats principaux** :
  - Table 2 (NDCG en %, top 10) : 5,590 contre 5,378 pour JRL (CDs & Vinyl) ; 2,858 contre 1,735 (Clothing) ; 5,042 contre 4,364 (Cell Phones) ; 5,449 contre 4,396 (Beauty), soit +3,94 %, +64,73 %, +15,53 % et +23,95 % (§4.3). Les auteurs notent que TransE utilisé directement pour recommander « slightly outperforms ours » (§4.3), mais sans explication fidèle.
  - Table 3 : 173,38 ± 29,63 chemins valides par utilisateur (CDs & Vinyl), 60,78 ± 7,00 (Clothing), 117,22 ± 13,12 (Cell Phone), 59,95 ± 6,28 (Beauty) ; environ 1,6 chemin par objet recommandé (1,44 à 2,02) ; taux de succès d'environ 50 % sur 200 (CDs & Vinyl) ou 125 chemins échantillonnés.
  - §5 : 15 motifs de chemins à 3 sauts découverts (Fig. 5), dont le motif de filtrage collaboratif *user –purchase→ item ←purchase– user –purchase→ item* ; quatre cas réels (Fig. 6).
  - Ablations (§4.4–4.7) : un espace d'actions plus petit donne de meilleurs résultats ; le score à 2 sauts améliore encore ; l'historique à 1 pas est le meilleur.
- **Limites** :
  - *Dans l'article* : longueur 3 fixée sur une hypothèse non testée (« shorter paths are more reliable for users to interpret », §4.2) ; pas de discussion des limites.
  - *CAFE, §1* : signal de récompense épars, guidage inefficace dans un grand espace de recherche.
  - *Balloccu et al. SIGIR 2022, §1* : le chemin montré est choisi selon une probabilité interne au modèle, sans égard pour la façon dont l'utilisateur le perçoit.
  - *Balloccu et al. ECIR 2023* : part des recommandations expliquées (FID) qui décroît avec la taille de la liste — ML1M : 1,00 / 0,99 / 0,99 / 0,78 pour $k$ = 10 / 20 / 50 / 100 ; LFM1M : 0,98 / 0,74 / 0,31 / 0,15 (Table 6) ; diversité des types de chemins faible sur ML1M (PTD = 0,12, Table 7).
- **Code** : <https://github.com/orcax/PGPR> — Python ≥ 3.6, PyTorch 1.0 (README), **aucune licence déclarée**, 299 étoiles, dernier *push* le 2022-12-08, non archivé. Réimplémentation comparée à CAFE et UCPR : <https://github.com/giacoballoccu/rep-path-reasoning-recsys> (GPL-2.0, dernier *push* le 2024-03-20).
- **Citations utiles** :
  > "the path history can serve as a genuine explanation for why the item is recommended to the user." — §1

  > "we set the maximum path length to 3 based on the assumption that shorter paths are more reliable for users to interpret the reasons of recommendation." — §4.2
- **À retenir pour le projet** : notre motif User–Movie–User–Movie est exactement le motif « filtrage collaboratif » de la Fig. 5 ; PGPR montre qu'une explication par chemin peut être produite sans aucune mesure de sa qualité — c'est précisément le manque que nos critères (fidélité, compacité, stabilité) doivent combler.

<a id="f3b"></a>

### 3 bis. CAFE - CAFE: Coarse-to-Fine Neural Symbolic Reasoning for Explainable Recommendation

- **Référence** : Yikun Xian, Zuohui Fu, Handong Zhao, Yingqiang Ge, Xu Chen, Qiaoying Huang, Shijie Geng, Zhou Qin, Gerard de Melo, S. Muthukrishnan, Yongfeng Zhang. CIKM '20, 19–23 octobre 2020 (en ligne), 10 pages. DOI 10.1145/3340531.3412038. arXiv:2010.15620 (v1). <https://arxiv.org/abs/2010.15620>
- **Problème** : même tâche que PGPR. Trois paradigmes distingués (§2.3) : *Rec-First* (on recommande, puis on cherche un chemin : le chemin « is not a genuine explanation ») ; *Path-Guided* (PGPR : récompenses éparses, espace de recherche énorme) ; *Coarse-to-Fine* (proposé).
- **Idée / méthode** :
  - *Étape grossière — profil utilisateur* (§3.1) : un ensemble $\Pi$ de $M$ **motifs relationnels** utilisateur→objet (suites de relations de longueur $\le H$) est extrait par un algorithme de marches aléatoires ; la proéminence d'un motif pour $u$ est $V_\Theta(u,\pi) = \mathbb{E}_{L\sim D_\pi}[\log P_\Theta(L\mid u)]$ (Eq. 3) ; le profil $\mathcal{T}_u = \{(\pi_j, w_j)\}$ résout $\max_w \sum_j w_j V_\Theta(u,\pi_j)$ sous $\sum_j w_j = K$, $0\le w_j\le K_j$ (Eq. 4, sac à dos borné) : $w_j$ est le nombre de chemins de motif $\pi_j$ à produire.
  - *Raisonneur modulaire* : un petit réseau $\phi_r(\mathbf{u},\mathbf{h}) = \sigma(\sigma([\mathbf{u};\mathbf{h}]W_{r,1})W_{r,2})W_{r,3}$ par relation (Eq. 5), $P_\Theta(r_t,e_t\mid u,h_t) \approx \frac{1}{Z}\exp\langle\phi_{r_t}(\mathbf{u},\mathbf{h}_t),\mathbf{e}_t\rangle$ (Eq. 6) ; apprentissage par imitation, sans récompense à concevoir : $\ell_{all}(\Theta) = \sum_u\sum_{L\sim\mathcal{L}_u} \ell_{path}(\Theta;L) + \lambda\,\ell_{rank}(\Theta;L)$ (Eq. 9), avec $\ell_{path} = -\log P_\Theta(L\mid u)$ (Eq. 7) et $\ell_{rank} = -\mathbb{E}_{i^-}\big[\sigma(\langle \mathbf{i}^+,\hat{\mathbf{e}}_T\rangle - \langle \mathbf{i}^-,\hat{\mathbf{e}}_T\rangle)\big]$ (Eq. 8).
  - **Comment les chemins sont trouvés** (§3.2, Algorithme 1, *Profile-guided Path Reasoning*) : les motifs du profil sont fusionnés en un **arbre de disposition** (un nœud par relation, un chemin racine–feuille par motif) ; l'arbre est exécuté niveau par niveau : à chaque nœud, le module de la relation produit un vecteur et l'on retient, parmi les voisins réels du dernier nœud de chaque chemin partiel, les $n_x$ entités de plongement le plus proche ; les chemins des feuilles sont classés par le score de l'Eq. 6. Complexité annoncée : $O(MH(Q + KdD))$ (§3.3).
- **Protocole d'évaluation** : mêmes quatre jeux Amazon et mêmes découpages que PGPR ; métriques NDCG, Recall, HR, Precision sur le top 10 ; $H=3$ (15 motifs candidats), $K=15$ chemins, $\lambda=10$. Comme pour PGPR, **aucune mesure de la qualité des explications** : précision, temps de calcul (Table 4), ablations, et deux cas qualitatifs (§4.7, Fig. 5).
- **Résultats principaux** : Table 2 (NDCG en %) : 6,868 / 3,689 / 6,313 / 7,061 contre 5,590 / 2,858 / 5,042 / 5,449 pour PGPR (CDs & Vinyl / Clothing / Cell Phones / Beauty). Table 4 : recommandations pour 1 000 utilisateurs en 27,184 ± 1,026 s contre 287,158 ± 5,213 s pour PGPR (CDs & Vinyl).
- **Limites** : *ECIR 2023* — CAFE explique 100 % des recommandations (FID = 1,00 jusqu'à $k=100$) mais la taille de liste doit être fixée à l'entraînement, et ses explications reposent sur très peu d'interactions passées (LID = 0,16 sur ML1M contre 0,84 pour PGPR, Table 7). Motifs limités à ceux extraits au préalable (robustesse aux motifs non vus étudiée en §4.5).
- **Code** : <https://github.com/orcax/CAFE> — Python, PyTorch (imports de `train_neural_symbol.py`), **aucune licence déclarée**, 36 étoiles, dernier *push* le 2021-05-16, non archivé.
- **Citation utile** :
  > "More importantly, the reported path is not a genuine explanation of the actual recommendation process." — §2.3
- **À retenir pour le projet** : le « profil utilisateur » (motifs relationnels pondérés) est un résumé par méta-chemins au niveau de l'utilisateur ; il sert ici à guider la recherche, pas à expliquer, mais sa forme est celle de notre quatrième stratégie.

---

<a id="f4"></a>

### 4. Survey KG - A Survey on Knowledge Graph-Based Recommender Systems

- **Référence** : Qingyu Guo, Fuzhen Zhuang, Chuan Qin, Hengshu Zhu, Xing Xie, Hui Xiong, Qing He. *IEEE Transactions on Knowledge and Data Engineering* 34(8), p. 3549–3568, 2022, DOI 10.1109/TKDE.2020.3028705. Version lue : arXiv:2003.00911 (v1, 17 pages). <https://arxiv.org/abs/2003.00911>
- **Problème** : organiser les systèmes de recommandation qui utilisent un graphe de connaissances comme information auxiliaire, du double point de vue de la précision et de l'explicabilité ; recenser les jeux de données.
- **Idée / méthode** — taxonomie en trois familles (§4, Table 3) et **façon dont chacune produit une explication** :

  | Famille | Principe | Explication obtenue |
  |---|---|---|
  | *Embedding-based* (§4.1) | plongements du graphe (modèles à translation TransE/TransH/TransR/TransD, ou sémantiques comme DistMult) enrichissant les représentations ; graphe d'objets ou graphe utilisateur–objet ; score $\hat y_{i,j} = f(\mathbf{u}_i,\mathbf{v}_j)$ (Eq. 1) ; variantes multi-tâches | presque aucune : « few works can provide the recommendation results with reasons » (§4.4) |
  | *Path-based* (§4.2) | motifs de connectivité du graphe utilisateur–objet : similarités par méta-chemins (PathSim, Eq. 12) servant de régularisation (Hete-MF, HeteRec, SemRec, FMG…) ; puis plongement explicite des chemins $h = g(h_p)$, $\hat y_{i,j} = f(\mathbf{u}_i,\mathbf{v}_j,h)$ (Eq. 19–20 ; MCRec, RKGE, KPRN, EIUM) ; puis apprentissage par renforcement (PGPR) | le méta-chemin de référence, la règle explicite et son poids (RuleRec), ou le chemin saillant reliant l'utilisateur à l'objet |
  | *Unified* (§4.3) | propagation de plongements le long de la structure, souvent par GNN (RippleNet, KGCN, KGAT, AKGE…) | « inherit interpretability from path-based methods » : la propagation est lue comme la découverte de motifs de préférence |

  PathSim (Eq. 12) : $s_{x,y} = \dfrac{2\,\lvert\{p_{x\leadsto y}\in\mathcal{P}\}\rvert}{\lvert\{p_{x\leadsto x}\in\mathcal{P}\}\rvert + \lvert\{p_{y\leadsto y}\in\mathcal{P}\}\rvert}$.
- **Protocole d'évaluation** : sans objet (article de synthèse). La §5 et la Table 4 classent les travaux par scénario (films, livres, musique, produits, lieux, actualités, plateformes sociales) ; pour les films : MovieLens-100K, -1M, -20M et DoubanMovie, le graphe étant construit soit à partir des seuls attributs du jeu, soit par liaison avec Satori, DBpedia, Freebase ou IMDB.
- **Résultats principaux** : inconvénient des méthodes par méta-chemins — il faut une connaissance du domaine pour choisir le type et le nombre de méta-chemins (§4.2, résumé) ; tendance vers les méthodes unifiées depuis RippleNet (2018).
- **Limites** : l'explicabilité est traitée comme une propriété acquise des familles « path » et « unified » ; **aucune des six directions futures** (§6 : recommandation dynamique, apprentissage multi-tâches, recommandation inter-domaines, représentations de langage enrichies par la connaissance, choix de la méthode de plongement, information côté utilisateur) ne porte sur l'évaluation des explications. Version arXiv de février 2020 : rien sur les travaux ultérieurs.
- **Code** : sans objet.
- **Citations utiles** :
  > "However, the informative connectivity patterns in the graph are ignored in this approach and few works can provide the recommendation results with reasons." — §4.4

  > "Path-based methods naturally bring interpretability into the recommendation process." — §4.2

  > "KG-based recommender systems can be naturally regarded as link prediction in the graph." — §6
- **À retenir pour le projet** : notre comparaison oppose précisément un prédicteur « path-based » (transparent) à des prédicteurs « embedding-based » (FastRP) et « unified » (GNN) ; le survey confirme que seule la première famille fournit une raison par construction.

---

<a id="f5"></a>

### 5. Survey XRec - Explainable Recommendation: A Survey and New Perspectives

- **Référence** : Yongfeng Zhang, Xu Chen. *Foundations and Trends in Information Retrieval* 14(1), p. 1–101, 2020. DOI 10.1561/1500000066. arXiv:1804.11192 (v10). <https://arxiv.org/abs/1804.11192>
- **Problème** : répondre au « pourquoi » d'une recommandation ; les explications peuvent être *post-hoc* ou venir d'un modèle explicable par construction, et viser l'utilisateur final ou le concepteur (résumé).
- **Idée / méthode** — taxonomie à **deux dimensions orthogonales** (§1.3, Table 1.1) : (1) la source d'information ou le style d'affichage de l'explication (utilisateurs ou objets pertinents, attributs, phrase, visuel, social, nuage de mots) ; (2) le modèle qui la produit (voisinage, factorisation, modèles thématiques, **graphes**, apprentissage profond, **graphes de connaissances**, règles, *post-hoc*). Familles à base de graphes :
  - *Voisinage* (§2.1) : filtrage collaboratif utilisateur — « des utilisateurs semblables à vous ont bien noté cet objet » (histogramme des notes des voisins, Herlocker et al. 2000) ; filtrage collaboratif objet — « cet objet ressemble à ceux que vous avez aimés ». Les explications par objets sont jugées plus intuitives ; celles par utilisateurs moins convaincantes (l'utilisateur ne connaît pas ses « voisins ») et problématiques pour la vie privée.
  - *Modèles de graphes* (§3.4) : TriRank (graphe triparti utilisateur–objet–aspect ; explication = aspects les mieux classés) ; co-clustering chevauchant sur le graphe biparti (« Item A is recommended to Client X […] because Client X has purchased Item B, C, and D, while clients with similar purchase history […] also bought Item A ») ; UniWalk (amis aux préférences proches).
  - *Graphes de connaissances* (§3.6) : PageRank personnalisé classant conjointement objets et entités (Catherine et al.) ; plongements + plus court chemin utilisateur–objet (Ai et al.) ; RippleNet (un chemin entre l'utilisateur et l'objet) ; attributs et valeurs influents (Huang et al.) ; règles induites (Ma et al.) ; PGPR (le chemin parcouru par l'agent) ; distillation d'une boîte noire vers des chemins différentiables (Zhang et al. 2020).
  - *Post-hoc / agnostique* (§3.8) : gabarits statistiques, règles d'association extraites des couples entrée–sortie d'une boîte noire (Peake & Wang), LIME, explications générées par renforcement, fonctions d'influence (FIA).
- **Protocole d'évaluation** — le §4 recense quatre manières d'évaluer une explication :
  - *étude utilisateur* (§4.1 ; ex. Herlocker et al. 2000 : 21 interfaces d'explication notées de 1 à 7 ; Vig et al. 2009) ;
  - *évaluation en ligne* (§4.2 ; tests A/B, taux de clic, taux de conversion ; mesure surtout la persuasion) ;
  - *évaluation hors ligne* (§4.3), de deux sortes : (i) part des recommandations explicables — *explainability precision / recall* (MEP, MER, Abdollahi & Nasraoui) et

    $$\text{Model Fidelity} = \frac{\lvert \text{explainable items} \cap \text{recommended items}\rvert}{\lvert\text{recommended items}\rvert}$$

    (Peake & Wang) ; (ii) qualité directe — BLEU, ROUGE et indices de lisibilité pour les phrases, précision/rappel s'il existe des explications de référence ;
  - *étude de cas qualitative* (§4.4).
- **Résultats principaux** : problèmes ouverts sur l'évaluation (§6.2). Il manque une mesure hors ligne utilisable ; deux perspectives sont à distinguer — celle de l'utilisateur (persuasion, efficacité, efficience, transparence, confiance, satisfaction) et celle de l'algorithme (dans quelle mesure l'explication révèle le mécanisme réel : *explanation fidelity*) ; la recherche récente est tirée par les modèles et néglige le comportement des utilisateurs face aux explications (§6.2.2). Les approches *post-hoc* sont flexibles mais leur fidélité « may be limited » (§3.8).
- **Limites** : la « Model Fidelity » présentée est un taux de couverture (peut-on attacher une explication ?), pas une fidélité au sens causal ; les méthodes d'explication de GNN et de prédiction de liens (PaGE-Link, etc.) sont postérieures et absentes.
- **Code** : sans objet.
- **Citations utiles** :
  > "However, there still lacks a usable offline explainability measure to evaluate the explanation performance." — §6.2.1

  > "Though the explanations may not strictly follow the exact mechanism that produced the recommendations (i.e., explanation fidelity may be limited), they have advantages in the flexibility to be applied in many different recommendation models." — §3.8

  > "Relevant-user explanations, however, could be less convincing because the target user may know nothing about other “similar” users at all" — §2.1
- **À retenir pour le projet** : justifie la stratégie « voisins immédiats » comme référence historique (films déjà aimés plutôt qu'utilisateurs voisins), et fournit le cadre à deux perspectives — fidélité (algorithme) contre compréhensibilité (utilisateur) — de notre grille d'évaluation.

---

<a id="f6"></a>

### 6. PRINCE - PRINCE: Provider-side Interpretability with Counterfactual Explanations in Recommender Systems

- **Référence** : Azin Ghazimatin, Oana Balalau, Rishiraj Saha Roy, Gerhard Weikum. WSDM '20, Houston, 3–7 février 2020, 9 pages. DOI 10.1145/3336191.3371824. arXiv:1911.08378 (v4). <https://arxiv.org/abs/1911.08378>
- **Problème** : expliquer à l'utilisateur final une recommandation issue d'un graphe hétérogène (utilisateurs, objets, avis, catégories). Les explications par chemins utilisateur–objet posent deux problèmes (§1) : elles **exposent les actions d'autres utilisateurs** (vie privée), et certaines ne sont que des rationalisations *a posteriori*. Une distribution de scores sur des centaines d'actions n'est pas lisible. Objectif : des explications *scrutable* (contrefactuelles), *actionable* (fondées sur les seules actions de l'utilisateur) et *concise* (ensemble minimal).
- **Idée / méthode** :
  - *Modèle expliqué* (§2) : recommandation par PageRank personnalisé, $PPR(s,\cdot) = \alpha e_s + (1-\alpha)\,PPR(s,\cdot)\,W$ (Eq. 1), $rec = \arg\max_{i\in I\setminus N_{out}(u)} PPR(u,i)$ (Eq. 2), dans le cadre RecWalk : $W_\beta = \beta W + (1-\beta)S$ (Eq. 3, $S$ = similarités entre nœuds de même type).
  - **Définition formelle** (§2) : les actions de $u$ sont ses arêtes sortantes $A$. Un ensemble $A^* \subseteq A$ est une **explication contrefactuelle** de $rec$ si, après retrait des arêtes $A^*$ du graphe, l'utilisateur reçoit une autre recommandation de tête $rec^*$ ; elle est **minimale** s'il n'existe pas d'ensemble contrefactuel plus petit. Problème : trouver une explication contrefactuelle de taille minimum pour $(u, rec)$.
  - **Algorithme** (§3, Algorithme 1). Décomposition (Eq. 4) : $PPR(u,rec) = (1-\alpha)\sum_{n_i\in N_{out}(u)} W(u,n_i)\,PPR(n_i,rec) + \alpha\,\delta_{u,rec}$. Théorème 4.1 : $PPR(u,rec\mid A^*) = PPR(u,u\mid A^*)\cdot f\big(\{PPR(n_i,rec\mid A) \mid (u,n_i)\in A\setminus A^*\}\big)$, où $PPR(\cdot\mid A)$ est calculé sur le graphe **privé de toutes les actions de $u$**. Conséquence (Eq. 10) : $rec^*$ dépasse $rec$ après retrait de $A^*$ si et seulement si

    $$\sum_{(u,n_i)\in A\setminus A^*} W(u,n_i)\,\big(PPR(n_i,rec\mid A) - PPR(n_i,rec^*\mid A)\big) < 0 .$$

    Les termes de la somme ne dépendent pas de $A^*$ : pour chaque objet candidat $i$, la fonction `SwapOrder` trie les contributions $W(u,n_i)\,(PPR(n_i,rec\mid A)-PPR(n_i,i\mid A))$ par ordre décroissant et retire les plus grandes jusqu'à ce que la somme devienne négative ou nulle ; on garde le plus petit ensemble obtenu sur tous les candidats (à égalité, le candidat de plus fort PPR). Ce glouton est **optimal** (Théorème 4.2).
  - **Complexité** : $O(\lvert I\rvert \times \lvert A\rvert \times \log\lvert A\rvert)$ « plus the cost of computing PPR for these nodes », contre une énumération exponentielle des sous-ensembles d'actions ; PPR calculé par *reverse local push*.
- **Protocole d'évaluation** (§5) : Amazon Customer Review (2k utilisateurs, 54k objets, 58k avis, 43 catégories, 114k actions) et Goodreads (1k, 17k, 20k, 16, 45k ; avec liens sociaux), Table 1. 500 utilisateurs ayant entre 10 et 100 actions ; graphes d'activité = voisinage à 4 sauts. $\alpha=0{,}15$, $\beta=0{,}5$. L'objet de remplacement est choisi parmi le top-$k$ d'origine ($k=5$ par défaut). Références : **HC** (*Highest Contributions* : retirer les arêtes de plus forte contribution $PPR(n_i,rec)$ jusqu'au changement de recommandation) et **SP** (*Shortest Paths* : retirer la première arête du plus court chemin de $u$ à $rec$, et recommencer). **Métrique : taille de l'explication** (nombre d'actions retirées).
- **Résultats principaux** :

  | Taille moyenne (Table 2) | Amazon : Prince / HC / SP | Goodreads : Prince / HC / SP |
  |---|---|---|
  | $k=3$ | 5,09 / 6,87 / 7,57 | 2,05 / 2,86 / 5,38 |
  | $k=5$ | 3,41 / 4,62 / 5,01 | 1,66 / 2,19 / 4,37 |
  | $k=10$ | 2,66 / 3,66 / 4,15 | 1,43 / 1,45 / 3,28 |
  | $k=20$ | 1,80 / 2,39 / 3,28 | 1,11 / 1,12 / 2,90 |

  - Les explications raccourcissent quand $k$ augmente ; sur Amazon, les références ajoutent au moins une action en moyenne (§5.2).
  - Temps (Table 3) : 0,3 à 2,6 ms par explication si les scores $PPR(n_i,rec\mid A)$ sont précalculés ; 24,1 à 224,4 s s'ils sont calculés à la volée (croissance linéaire en $k$).
  - **Étude utilisateur** (§6, Amazon Mechanical Turk). Enquête qualitative auprès de 500 travailleurs : 70 % jugent l'explication par actions plus utile que l'explication par chemin ; ≃ 75 % expriment une réserve sur l'exposition de leurs actions à autrui ; 61,2 % préfèrent personnellement les explications par actions. Mesure quantitative : 200 couples utilisateur–objet, 3 juges chacun, échelle de 1 à 3 ; Prince **1,91** (écart-type 0,66) contre **1,78** (0,63) pour CredPaths (meilleur chemin, 3 arêtes au plus), différence significative (test t apparié unilatéral, $p<0{,}05$) ; alpha de Krippendorff ≃ 0,5 et ≃ 0,3 ; environ 25 % des annotations écartées (pièges à réponses automatiques). Par taille d'explication (Table 5) : 1,87 (taille 1, 154 cas), 1,88 (taille 2, 28 cas), 2,21 (taille 3, 18 cas).
- **Limites** :
  - *Dans l'article* : l'explication « vraie » exige de s'engager sur une famille de modèles (PPR / RecWalk, §1) ; l'objet de remplacement doit être restreint à un ensemble de candidats pertinents pour éviter les explications dégénérées (§5.1) ; le calcul dynamique des PPR est lent (Table 3).
  - *Lecture critique* : l'optimalité repose sur le fait que seules les arêtes sortantes de $u$ sont retirées et sur la structure du PPR ; elle ne se transpose pas à un modèle quelconque. L'écart d'utilité mesuré est faible (0,13 point sur 3) et, « for a fair comparison in terms of cognitive load », les cas où Prince renvoie plus d'actions que le chemin ne compte d'arêtes ont été exclus (§6).
- **Code** : <https://github.com/azinmatin/prince> — Python (NumPy ; `local_push.py`, `cfe_generator.py`), **aucune licence déclarée**, 11 étoiles, dernier *push* le 2022-03-25, non archivé.
- **Citations utiles** :
  > "An explanation is counterfactual, if after removing the edges A* from the graph, the user receives a different top-ranked recommendation rec*." — §2

  > "However, this is merely post-hoc rationalization, and not actual causality." — §1

  > "The time complexity of the algorithm is O(|I| × |A| × log |A|), plus the cost of computing PPR for these nodes." — §3
- **À retenir pour le projet** : c'est la référence pour notre « retrait glouton d'arêtes contrefactuel ». Notre glouton correspond à la référence heuristique HC ; Prince montre qu'un glouton trié par **différence** de contribution (objet recommandé contre objet de remplacement) est optimal dans le cas PPR et plus compact que HC (3,41 contre 4,62 actions). La taille de l'explication y est *la* métrique : c'est notre critère de compacité.

---

<a id="f7"></a>

### 7. Qualité des chemins - Post Processing Recommender Systems with Knowledge Graphs for Recency, Popularity, and Diversity of Explanations

- **Référence** : Giacomo Balloccu, Ludovico Boratto, Gianni Fenu, Mirko Marras. SIGIR '22, Madrid, 11–15 juillet 2022, 11 pages. DOI 10.1145/3477495.3532041. arXiv:2204.11241 (v1). <https://arxiv.org/abs/2204.11241>
- **Problème** : dans les recommandeurs à chemins (PGPR), plusieurs chemins valides relient l'utilisateur à l'objet recommandé et celui qui sert à rédiger l'explication est choisi selon une probabilité interne au modèle. Aucun travail n'avait défini de **propriétés de qualité, au niveau de l'utilisateur, des chemins d'explication** (§3.1). Un chemin $u \to p_1 \to e \to p_2$ comprend une *interaction de liaison* passée $(u, p_1)$, une *entité partagée* $e$, et la recommandation ; son *type* $\omega_l$ est sa dernière relation.
- **Idée / méthode** — trois propriétés, opérationnalisées en métriques (§3.3) :
  - **Récence de l'interaction de liaison (LIR)**. Les interactions de $u$ sont triées chronologiquement, $T_u = [(p^i,t^i)]$ ; moyenne mobile exponentielle des horodatages :

    $$LIR(p^i,t^i) = (1-\beta_{LIR})\cdot LIR(p^{i-1},t^{i-1}) + \beta_{LIR}\cdot t^i, \qquad LIR(p^1,t^1) = t^1 \qquad \text{(Eq. 2)}$$

    puis normalisation min–max par utilisateur dans $[0,1]$ (proche de 1 = interaction récente). LIR d'une liste = moyenne sur les chemins retenus.
  - **Popularité de l'entité partagée (SEP)**. La popularité d'une entité est son nombre de relations dans le graphe (degré entrant) ; les entités d'un même type $\lambda$ sont triées par popularité, $S_\lambda = [(e^i,v^i)]$ :

    $$SEP(e^i,v^i) = (1-\beta_{SEP})\cdot SEP(e^{i-1},v^{i-1}) + \beta_{SEP}\cdot v^i, \qquad SEP(e^1,v^1) = v^1 \qquad \text{(Eq. 3)}$$

    puis normalisation min–max par type d'entité. SEP d'une liste = moyenne. (Nouveauté de l'entité : $1-SEP$.)
  - **Diversité des types d'explication (ETD)**. Pour une liste top-$k$ dont les chemins retenus ont pour types $\omega_{\hat L_u}$ :

    $$ETD(\tilde L_u) = \frac{\lvert\omega_{\hat L_u}\rvert}{\min(k,\ \lvert\omega_L\rvert)} \qquad \text{(Eq. 4)}$$

    nombre de types distincts rapporté au minimum entre la taille de la liste et le nombre de types possibles ; valeurs dans $(0,1]$.
  - **Optimisation par ré-ordonnancement** (§4), sans toucher au modèle :
    - *soft* (§4.1) : pour chaque objet recommandé, on remplace le chemin par celui qui maximise la ou les propriétés visées (Eq. 5) ; la liste d'objets est inchangée ;
    - *weighted* (§4.2) : glouton de type *maximum marginal relevance*. À chaque position, on ajoute l'objet qui maximise $(1-\alpha)\times$ pertinence prédite $+\ \alpha\times$ valeur de la ou des propriétés pour la liste ainsi complétée (Eq. 6) ; $\alpha=0$ redonne le modèle d'origine, $\alpha=1$ ignore la pertinence ; la liste gloutonne est $(1-1/e)$-optimale selon les auteurs.
    - Coûts annoncés : précalcul de LIR en $O(\lvert U\rvert\cdot\lvert T_u\rvert)$, de SEP en $O(\lvert\lambda\rvert\cdot\lvert S_\lambda\rvert)$ ; *soft* en $O(k\cdot n\log n)$ ($n$ = chemins prédits pour un couple), *weighted* en $O(m\log m)$ ($m$ = chemins prédits pour l'utilisateur).
- **Protocole d'évaluation** :
  - *Conception des propriétés* (§3.2) : questionnaire de cinq minutes, 104 répondants (51,4 % de femmes), 29 pays, 19 à 48 ans.
  - *Expériences* (§5) : MovieLens-1M (6 040 utilisateurs, 3 226 films, 1 000 209 interactions, 16 899 entités) et LastFM-1B (« LASTFM » : 15 773 utilisateurs, 47 981 titres, 3 955 598 interactions après prétraitement), Table 2 ; découpage chronologique 70/10/20 ; top 10. Références : FM, NFM, BPR, CFKG, CKE, KGAT, PGPR ; le ré-ordonnancement n'est appliqué qu'à PGPR, seul à fournir des chemins. Métriques : NDCG ; LIR, SEP, ETD ; équité = écart de moyenne entre hommes et femmes (Eq. 7).
- **Résultats principaux** :
  - Questionnaire : 64,6 % préfèrent une explication liée à une interaction récente (6,8 % ancienne, 28,6 % sans avis) ; 40 % une entité partagée populaire, 24,3 % une entité peu populaire (35,7 % jugent la propriété non pertinente) ; 70 % une liste aux types d'explication variés (25,7 % peu variés).
  - Table 4 (ML1M) : PGPR d'origine LIR 0,43 / SEP 0,26 / ETD 0,12 ; après optimisation d'une propriété : LIR 0,88 (R-PGPR), SEP 0,63 (P-PGPR), ETD 0,29 (D-PGPR).
  - Table 3 : NDCG de 0,33 (PGPR) à 0,34 / 0,33 / 0,32 (R- / P- / D-PGPR) sur ML1M. Observation 1 : dès $\alpha=0{,}1$, gain ≥ 50 % sur la propriété optimisée pour une perte de NDCG ≤ 1 %. Les propriétés interagissent (optimiser SEP augmente ETD, et inversement).
- **Limites** : propriétés « by no means exhaustive » (§3.1, §6) ; préférences recueillies sur des exemples hypothétiques, pas sur les sorties réelles du système ; ré-ordonnancement applicable seulement aux modèles qui produisent des chemins ; poids égaux entre utilité et propriétés ; évaluation en ligne renvoyée aux travaux futurs (§6) ; des écarts entre groupes démographiques subsistent (Table 5).
- **Suites des mêmes auteurs** :
  - **7 bis — « Reinforcement Recommendation Reasoning through Knowledge Graphs for Explanation Path Quality »**, *Knowledge-Based Systems* 260, 110098, 2023 (arXiv:2209.04954v2). Ajoute trois métriques de contrôle : diversité des interactions de liaison $LID = \lvert\{e_1\}\rvert / \lvert\tilde L^k_u\rvert$ (Déf. 9), diversité des entités partagées $SED = \lvert\{e_{k-1}\}\rvert / \lvert\tilde L^k_u\rvert$ (Déf. 12), concentration des types $PTC = 1 - \frac{\sum_r N(r)(N(r)-1)}{\lvert\tilde L^k_u\rvert(\lvert\tilde L^k_u\rvert-1)}$ (Déf. 14, indice de Simpson inverse) ; ETD y devient PTD (Déf. 13). Ajoute une optimisation **pendant** l'apprentissage : le score d'élagage des actions de PGPR devient $\Psi_i = (1-\alpha)\,\tilde F(e_i,e) + \alpha\sum_{c\in C} c(\cdot)$ (Eq. 10). Trois jeux : ML1M, LASTFM, Amazon-Cellphones. Constat repris : les chemins de type « filtrage collaboratif » dominent (§3.3).
  - **7 ter — « Knowledge is Power, Understanding is Impact […] »**, ECIR 2023 (arXiv:2301.05944v1). Réplication de PGPR, CAFE et UCPR sous un protocole commun (ML1M, LFM1M). Introduit **FID**, part des objets recommandés pouvant être accompagnés d'une explication (Table 3). Table 6 : PGPR 1,00 → 0,78 sur ML1M quand $k$ passe de 10 à 100 ; CAFE 1,00 ; UCPR 0,61 → 0,07. Table 7 : aucune méthode ne satisfait toutes les propriétés à la fois.
- **Code** : <https://github.com/giacoballoccu/explanation-quality-recsys> — Python, PyTorch 1.9.0 (`requirements.txt`), licence GPL-2.0, 35 étoiles, dernier *push* le 2023-11-13, non archivé. Lien abrégé du papier KBS (`tinyurl.com/bdbfzr4n`) : cible `(non verifie)`.
- **Citations utiles** :
  > "To the best of our knowledge, no study specifically investigated user-level explanation properties attached to explanation paths returned by an explainable RS." — §3.1

  > "Even with α = 0.1, our re-ranking leads to significant gains (≥ 50%) on the optimized property, without a significant loss (just ≤ 1%) in recommendation utility." — §5.2, Observation 1

  > "evaluation protocols in this field appear heterogeneous and limited, making it hard to contextualize the impact of the existing methods." — ECIR 2023, résumé
- **À retenir pour le projet** : les seules métriques de qualité définies **spécifiquement pour des chemins d'explication** de recommandation, sur MovieLens-1M. LIR et SEP sont calculables dans Neo4j (horodatage de RATED, degré de l'entité partagée) ; SEP élevé est l'opposé de notre pénalité de hub — le questionnaire montre que la préférence des utilisateurs sur ce point est partagée (40 % contre 24,3 %). PTD/PTC mesurent la variété des méta-chemins dans une liste d'explications.

---

<a id="f8"></a>

### 8. Heuristiques classiques de prédiction de liens et argument L3

#### 8a. Adamic-Adar - Friends and neighbors on the Web

- **Référence** : Lada A. Adamic, Eytan Adar. *Social Networks* 25(3), p. 211–230, juillet 2003. DOI 10.1016/S0378-8733(03)00009-1. Texte lu : préimpression HP Labs (numérotation de sections de cette version).
- **Problème** : prédire les relations entre personnes à partir d'« effets de bord » d'information : texte, liens entrants et sortants des pages personnelles, listes de diffusion (étudiants de Stanford et du MIT).
- **Idée / méthode** (§3) : la ressemblance de deux personnes est la somme de leurs éléments communs, pondérés par l'inverse du logarithme de leur fréquence :

  $$similarity(A,B) = \sum_{\text{shared items}} \frac{1}{\log[\,frequency(\text{shared item})\,]}$$

  Un élément mentionné par 2 personnes pèse $1/\log 2 \approx 1{,}4$ ; par 5 personnes, $1/\log 5 \approx 0{,}62$.
- **Protocole d'évaluation** (§3.1) : pour chaque personne, classer toutes les autres par ressemblance ; mesurer la part d'amis (pages liées) qui obtiennent un score non nul, puis leur rang moyen, par type d'information.
- **Résultats principaux** (Table 3) : les liens entrants sont les plus prédictifs (rang moyen 6,0 à Stanford, 9,3 au MIT) devant les listes de diffusion, les liens sortants et le texte (23,6 et 31,6) ; un ami est plus de deux fois plus souvent classé 1er que 2e (Fig. 5).
- **Limites** : classement asymétrique (A peut être 1er pour B sans que B le soit pour A, note 3) ; des amis sans élément commun ne peuvent pas être classés (§3.1) ; ce n'est pas encore un indice sur graphe : la reformulation par voisins communs est due à Liben-Nowell & Kleinberg (8b).
- **Code** : aucun dépôt associé. Neo4j GDS propose « Adamic Adar » parmi ses algorithmes de *topological link prediction* (niveau *alpha*).
- **Citation utile** :
  > "Items that are unique to a few users are weighted more than commonly occurring items. The weighting scheme we use is the inverse log frequency of their occurrence." — §3

#### 8b. Liben-Nowell & Kleinberg - The link-prediction problem for social networks

- **Référence** : David Liben-Nowell, Jon Kleinberg. *Journal of the American Society for Information Science and Technology* 58(7), p. 1019–1031, 2007. DOI 10.1002/asi.20591. Texte lu : préimpression des auteurs du 8 janvier 2004.
- **Problème** : étant donné un instantané d'un réseau social, prédire les liens qui apparaîtront ; formalisation avec un intervalle d'entraînement et un intervalle de test.
- **Idée / méthode** (§3, Fig. 2) : attribuer à chaque paire un $score(x,y)$ fondé sur la seule topologie et classer les paires. Avec $\Gamma(x)$ l'ensemble des voisins de $x$ :

  | Prédicteur | $score(x,y)$ |
  |---|---|
  | distance | opposé de la longueur du plus court chemin |
  | voisins communs | $\lvert\Gamma(x)\cap\Gamma(y)\rvert$ |
  | coefficient de Jaccard | $\lvert\Gamma(x)\cap\Gamma(y)\rvert \,/\, \lvert\Gamma(x)\cup\Gamma(y)\rvert$ |
  | Adamic/Adar | $\sum_{z\in\Gamma(x)\cap\Gamma(y)} 1/\log\lvert\Gamma(z)\rvert$ |
  | attachement préférentiel | $\lvert\Gamma(x)\rvert\cdot\lvert\Gamma(y)\rvert$ |
  | Katz$_\beta$ | $\sum_{\ell=1}^{\infty}\beta^\ell\cdot\lvert paths^{\langle\ell\rangle}_{x,y}\rvert$ (chemins de longueur exactement $\ell$) ; matrice des scores $(I-\beta M)^{-1}-I$ |

  S'y ajoutent temps d'atteinte et de commutation, PageRank enraciné, SimRank, approximation de rang faible, *unseen bigrams*, clustering.
- **Protocole d'évaluation** (§2) : cinq réseaux de co-signature d'arXiv (astro-ph, cond-mat, gr-qc, hep-ph, hep-th) ; entraînement 1994–1996, test 1997–1999 ; nœuds ayant au moins 3 arêtes dans chaque période (*Core*) ; on compte les bonnes prédictions parmi les $n$ premières paires ; résultat exprimé en **facteur d'amélioration sur le hasard**.
- **Résultats principaux** (Fig. 3) : voisins communs ×18,0 à ×47,2 ; Adamic/Adar ×16,8 à ×54,8 ; Jaccard ×16,4 à ×42,3 ; attachement préférentiel ×4,7 à ×15,2 ; Katz non pondéré ($\beta=0{,}005$) ×16,8 à ×49,7. Pas de vainqueur net ; Katz et ses variantes sont régulièrement bons ; les mesures très simples « perform surprisingly well » (§4).
- **Limites** : précision absolue faible — le meilleur prédicteur (Katz clustering sur gr-qc) n'a raison que pour environ 16 % de ses prédictions (§4) ; réseaux sociaux unipartis ; la variante bipartie auteur–article est évoquée mais jugée trop coûteuse à l'époque.
- **Code** : aucun dépôt associé.
- **Citations utiles** :
  > "A very small β yields predictions much like common neighbors, since paths of length three or more contribute very little to the summation." — §3

  > "There is no single clear winner among the techniques, but we see that a number of methods significantly outperform the random predictor" — §4

#### 8c. Indice d'allocation de ressources - Predicting Missing Links via Local Information

- **Référence** : Tao Zhou, Linyuan Lü, Yi-Cheng Zhang. *European Physical Journal B* 71, p. 623–630, 2009. DOI 10.1140/epjb/e2009-00335-8. arXiv:0901.0553 (v2). <https://arxiv.org/abs/0901.0553>
- **Problème** : comparer des mesures de similarité **locales** pour retrouver des liens manquants, et en proposer de meilleures à coût égal.
- **Idée / méthode** : neuf indices locaux (§4, Eq. 2–10), avec $k(x)=\lvert\Gamma(x)\rvert$ : voisins communs (CN), Salton $\frac{\lvert\Gamma(x)\cap\Gamma(y)\rvert}{\sqrt{k(x)k(y)}}$, Jaccard, Sørensen $\frac{2\lvert\Gamma(x)\cap\Gamma(y)\rvert}{k(x)+k(y)}$, HPI (dénominateur $\min$), HDI (dénominateur $\max$), LHN $\frac{\lvert\Gamma(x)\cap\Gamma(y)\rvert}{k(x)k(y)}$, attachement préférentiel $k(x)\,k(y)$, Adamic-Adar $\sum_z \frac{1}{\log k(z)}$. Deux propositions :
  - **Allocation de ressources (RA)** (§5, Eq. 11) : chaque voisin commun reçoit une unité de ressource de $x$ et la répartit également entre ses voisins ;

    $$s_{xy} = \sum_{z\in\Gamma(x)\cap\Gamma(y)} \frac{1}{k(z)}$$

  - **Chemins locaux (LP)** (§6, Eq. 13) : $S = A^2 + \epsilon A^3$ ($A$ = matrice d'adjacence, $\epsilon$ petit, $10^{-3}$ dans les expériences) : les chemins de longueur 3 départagent les nombreuses paires ex æquo.
- **Protocole d'évaluation** (§2–3) : six réseaux (PPI, co-signatures NS, réseau électrique, blogs politiques PB, Internet au niveau routeur, USAir) ; 90 % des liens en entraînement, 10 % en test ; métrique $AUC = (n' + 0{,}5\,n'')/n$ (Eq. 1) : sur $n$ comparaisons entre un lien manquant et un lien inexistant, $n'$ fois le lien manquant a le meilleur score et $n''$ fois il y a égalité.
- **Résultats principaux** (Table 2) :

  | AUC | PPI | NS | Grid | PB | INT | USAir |
  |---|---|---|---|---|---|---|
  | CN | 0,889 | 0,933 | 0,590 | 0,925 | 0,559 | 0,937 |
  | Jaccard | 0,888 | 0,933 | 0,590 | 0,882 | 0,559 | 0,901 |
  | PA | 0,828 | 0,623 | 0,446 | 0,907 | 0,464 | 0,886 |
  | AA | 0,888 | 0,932 | 0,590 | 0,922 | 0,559 | 0,925 |
  | RA | 0,890 | 0,933 | 0,590 | 0,931 | 0,559 | 0,955 |
  | LP | 0,939 | 0,938 | 0,639 | 0,936 | 0,632 | 0,900 |

  RA et AA ne diffèrent que si les voisins communs ont un fort degré ; RA l'emporte alors (PB, USAir). Sur Internet, 99,59 % des paires ont un score CN nul : forte dégénérescence des indices à voisins communs (§6).
- **Limites** : graphes simples non orientés, unipartis ; $\epsilon$ dépend du réseau (LP est moins bon que CN sur USAir avec $\epsilon>0$) ; AUC seule.
- **Code** : aucun dépôt associé. Neo4j GDS propose « Resource Allocation » (niveau *alpha*).
- **Citation utile** :
  > "the punishment on large-degree common neighbors of AA is insufficient." — §5

#### 8d. L3 - Network-based prediction of protein interactions

- **Référence** : István A. Kovács, Katja Luck, Kerstin Spirohn, Yang Wang, Carl Pollis, Sadie Schlabach, Wenting Bian, Dae-Kyum Kim, Nishka Kishore, Tong Hao, Michael A. Calderwood, Marc Vidal, Albert-László Barabási. *Nature Communications* 10, 1240 (2019). DOI 10.1038/s41467-019-09177-y. <https://www.nature.com/articles/s41467-019-09177-y>
- **Problème** : les prédicteurs de liens reposent sur la fermeture triadique (plus deux nœuds partagent de voisins, plus ils ont de chances d'être liés). Dans les réseaux d'interactions protéine–protéine, cette hypothèse est fausse.
- **Idée / méthode** — **argument en faveur des chemins de longueur 3** :
  - *Paradoxe* (section « The TCP Paradox », Fig. 1c) : plus la similarité de Jaccard de deux protéines est grande, **moins** elles ont de chances d'interagir.
  - *Raison* : une interaction demande des interfaces **complémentaires**, pas semblables. Deux protéines $X$ et $Y$ qui partagent leurs partenaires ont la même interface ; cela n'implique pas qu'elles se lient l'une à l'autre, mais qu'un partenaire $D$ de $X$ a des chances d'être aussi partenaire de $Y$. Il faut donc relier un nœud aux nœuds **semblables à ses partenaires** : $P = A\,S$ avec $S=A^2$, soit $A^3$ (Fig. 1d). Même conclusion par l'argument de la duplication de gènes.
  - *Score L3 normalisé par les degrés* (Eq. 1) :

    $$p_{XY} = \sum_{U,V} \frac{a_{XU}\,a_{UV}\,a_{VY}}{\sqrt{k_U\,k_V}}$$

    la normalisation corrige les « raccourcis » non spécifiques créés par les hubs intermédiaires.
- **Protocole d'évaluation** : validation croisée de Monte-Carlo (50 % des interactions en entrée, prédiction du reste) sur quatre classes d'interactomes humains ; précision en fonction du rappel jusqu'à 10 % de rappel ; validation expérimentale à haut débit (carte HI-III) et tests par paires.
- **Résultats principaux** : précision de L3 environ 2 à 3 fois celle des voisins communs en validation croisée (Fig. 2) ; parmi les longueurs de chemin jusqu'à $\ell=8$, $\ell=3$ est la plus prédictive (Fig. 3a) ; expérimentalement, précision sept fois supérieure à CN ou PA et plus du double de la meilleure méthode publiée (CRA).
- **Limites** : démontré pour les interactomes ; l'article ne parle pas de graphes bipartis utilisateur–objet (le pont est fait par Daminelli et al., 8e, et par la remarque ci-dessous).
- **Code** : non relevé dans le texte lu `(non verifie)`.
- **Citations utiles** :
  > "Here we propose that instead of finding similar candidates to a node, as done by TCP, to successfully predict PPIs, we must identify candidates that are similar to the known partners of a node." — Results

  > "High-degree nodes (hubs) induce multiple, unspecific shortcuts in the network, resulting in biased predictions that can only be avoided by proper degree normalization." — Results, « Degree-normalized L3 predictions »

#### 8e. CN et LCP en biparti - Common neighbours and the local-community-paradigm for topological link prediction in bipartite networks

- **Référence** : Simone Daminelli, Josephine Maria Thomas, Claudio Durán, Carlo Vittorio Cannistraci. *New Journal of Physics* 17, 113037 (2015). DOI 10.1088/1367-2630/17/11/113037. arXiv:1504.07011 (v2). <https://arxiv.org/abs/1504.07011>
- **Problème** : dans un graphe biparti (liens uniquement entre les deux classes), les indices à voisins communs **ne sont pas définis** pour une paire de nœuds de classes différentes ; seuls l'attachement préférentiel et l'indice P3 de Kunegis (nombre de chemins de longueur 3) s'y appliquaient.
- **Idée / méthode** (section Methods) :
  - La fermeture triangulaire devient en biparti une **fermeture quadrangulaire** : c'est elle qui referme le plus court chemin entre deux nœuds non adjacents de classes distinctes. Les « voisins communs » de $x$ et $y$ sont redéfinis comme les nœuds impliqués dans toutes les fermetures quadrangulaires possibles entre $x$ et $y$ ; les *local community links* (LCL) sont les liens entre ces voisins communs — leur nombre est « mathematically (not conceptually) equivalent » au nombre de chemins de longueur 3.
  - Avec ces définitions, les formules du cas uniparti s'appliquent telles quelles (TeX de la version publiée) : $CN = \lvert N(x)\cap N(y)\rvert$ ; $JC = CN/\lvert N(x)\cup N(y)\rvert$ ; $AA = \sum_{s} 1/\log_2\lvert N(s)\rvert$ ; $RA = \sum_s 1/\lvert N(s)\rvert$ ; $PA = \lvert N(x)\rvert\cdot\lvert N(y)\rvert$. Variantes « Cannistraci » fondées sur la communauté locale : $CAR = CN\cdot LCL$ ; $CJC = CAR/\lvert N(x)\cup N(y)\rvert$ ; $CAA = \sum_s \lvert\gamma(s)\rvert/\log_2\lvert N(s)\rvert$ ; $CRA = \sum_s \lvert\gamma(s)\rvert/\lvert N(s)\rvert$, où $\gamma(s)$ est le sous-ensemble des voisins de $s$ qui sont aussi voisins communs.
- **Protocole d'évaluation** : six réseaux bipartis dont **MovieLens-100k** (1 682 × 943 nœuds, 100 000 interactions) et trois réseaux médicament–cible ; retrait aléatoire de 10 % des arêtes, 100 répétitions ; précision sur les $L$ premières paires et aire sous la courbe précision–rappel (AUPR) ; comparaison aux méthodes par projection unipartie (NBI/ProbS, BPR, distances).
- **Résultats principaux** : en moyenne, les modèles LCP gagnent 123 % de précision sur les modèles classiques et 186 % sur les méthodes par projection (Fig. 4) ; forte corrélation entre CN et LCL dans tous les réseaux (Fig. 5). Les auteurs déconseillent l'AUC-ROC, jugée trompeuse pour la prédiction de liens, au profit de l'AUPR.
- **Limites** : graphes non pondérés, non orientés (les notes MovieLens sont réduites à « a noté ») ; résultats valables « at least in bipartite networks topologically similar to the ones considered here ».
- **Code** : non relevé `(non verifie)`.
- **Citations utiles** :
  > "in bipartite structures, the quadrangular closure encloses the shortest path between two non-adjacent nodes that belong to two distinct classes" — Methods

  > "all topological methods based on the triangle closing model cannot work in the bipartite case" — Introduction
- **À retenir pour le projet (8a–8e)** : *remarque personnelle* — dans le graphe biparti User–Movie, tout chemin entre un utilisateur et un film a une longueur impaire ; il n'existe donc aucun chemin de longueur 2, et le plus court chemin informatif est User–Movie–User–Movie (longueur 3). Notre score « de type Adamic-Adar sur chemins U–M–U–M » est un indice L3 pondéré par les degrés des deux nœuds intermédiaires : $1/\sqrt{k_U k_V}$ chez Kovács et al., $1/\log k$ (AA) ou $1/k$ (RA) dans les variantes classiques. Les algorithmes « Common Neighbors », « Adamic Adar » et « Resource Allocation » de Neo4j GDS (fonctions `gds.linkprediction.adamicAdar(node1, node2, {relationshipQuery, direction})`, `gds.linkprediction.resourceAllocation(…)` dans la documentation courante ; nom exact à contrôler selon la version installée) mesurent la proximité de deux nœuds « based on their shared neighbors » : pour une paire (User, Movie) du sous-graphe biparti, cet ensemble est vide ; il faut donc soit les appliquer à des paires de même classe, soit écrire le motif de longueur 3 en Cypher.

---

<a id="f9"></a>

### 9. FastRP - Fast and Accurate Network Embeddings via Very Sparse Random Projection

- **Référence** : Haochen Chen, Syed Fahad Sultan, Yingtao Tian, Muhao Chen, Steven Skiena. CIKM '19, Pékin, 3–7 novembre 2019, 10 pages. DOI 10.1145/3357384.3357879. arXiv:1908.11512 (v1). <https://arxiv.org/abs/1908.11512>
- **Problème** : les plongements de nœuds (DeepWalk, node2vec, LINE) se ramènent à deux étapes — construire une matrice de similarité entre nœuds, puis en réduire la dimension (Skip-gram, SVD) — toutes deux coûteuses : DeepWalk échantillonne environ 32 000 nœuds de contexte par nœud dans son réglage par défaut (§1). Thèse : la qualité vient de la matrice de similarité, pas de la méthode de réduction.
- **Idée / méthode** (§3) — avec $S$ la matrice d'adjacence, $D$ celle des degrés, $A = D^{-1}S$ la matrice de transition, $n$ nœuds, $m$ arêtes :
  - *Projection aléatoire très creuse* (§3.1) : $N = M\cdot R$ (Eq. 5), les entrées de $R\in\mathbb{R}^{n\times d}$ étant tirées indépendamment (Eq. 6) :

    $$R_{ij} = \begin{cases} \sqrt{s} & \text{avec probabilité } 1/(2s)\\ 0 & \text{avec probabilité } 1 - 1/s\\ -\sqrt{s} & \text{avec probabilité } 1/(2s)\end{cases} \qquad s = \sqrt{m}$$

    Aucune optimisation ; l'associativité du produit matriciel permet de calculer $A^k R$ par $k$ produits creux successifs (Eq. 7), en $O(m\cdot k\cdot d)$ au lieu de $O(n^3\cdot k\cdot d)$.
  - *Matrice de similarité normalisée* (§3.2–3.3) : comme $A^k_{ij}\to d_j/2m$ quand $k\to\infty$ (graphe non biparti), les colonnes des nœuds de fort degré dominent ; on applique une transformation de Tukey $y\mapsto y^\lambda$ approchée par (Eq. 9) $\tilde A^k = A^k\cdot L$ avec $L = diag\big((d_1/2m)^\beta,\dots,(d_n/2m)^\beta\big)$, $\beta=\lambda-1$.
  - **Formule du plongement** (§3.3, Algorithme 1) :

    $$N = \big(\alpha_1\tilde A + \alpha_2\tilde A^2 + \dots + \alpha_k\tilde A^k\big)\cdot R$$

    calculé itérativement : $N_1 = A\cdot L\cdot R$ ; $N_i = A\cdot N_{i-1}$ ; $N = \alpha_1 N_1 + \dots + \alpha_k N_k$.
  - *Complexité* (§3.4) : $O((n+m)\cdot k\cdot d)$, linéaire en nombre de nœuds et d'arêtes.
  - **Rôle des hyper-paramètres** :

    | Paramètre (article) | Nom dans Neo4j GDS | Rôle |
    |---|---|---|
    | dimension $d$ | `embeddingDimension` | erreur d'approximation de la projection (lemme de Johnson-Lindenstrauss, §3.5) ; augmenter $d$ améliore en général les résultats (Fig. 3c). GDS : « A value of at least 256 gives good results on graphs in the order of 10^5 nodes », coût linéaire en $d$ |
    | poids $\alpha_1,\dots,\alpha_k$ | `iterationWeights` (défaut `[0.0, 1.0, 1.0]`) | nombre d'itérations (longueur de la liste) et importance de chaque puissance $A^i$, c'est-à-dire des voisins atteints par des chemins de longueur $i$. Article : $k=4$, $\alpha_1=\alpha_2=0$, $\alpha_3=1$, $\alpha_4$ réglé dans $[2^{-3}, 2^6]$. GDS : « It is good to have at least one non-zero weight in an even and in an odd position » |
    | force de normalisation $\beta$ | `normalizationStrength` (défaut `0.0`) | exposant appliqué au degré : $\beta<0$ **atténue l'influence des nœuds de fort degré** ; $\beta=0$ : aucune normalisation. Article : $\beta$ réglé dans $[-1, 0]$. GDS : « The initial random vector for each node is scaled by its degree to the power of normalizationStrength » |
    | — | `nodeSelfInfluence` (défaut `0.0`), `propertyRatio`, `featureProperties`, `randomSeed` | extensions propres à GDS : poids $w_0$ du vecteur aléatoire initial du nœud, prise en compte de propriétés de nœuds, graine |

    Formule de la documentation GDS (texte alternatif des équations) : $e^{(i)}_n$ = moyenne des $e^{(i-1)}_m$ sur les voisins $m$ de $n$, et $e_n = w_0\cdot normalize(r_n) + \sum_{i=1}^{k} w_i\cdot normalize(e^{(i)}_n)$ (normalisation L2).
- **Protocole d'évaluation** (§4) : graphes WWW-200K (200 000 nœuds, 32 822 166 arêtes), WWW-10K (10 000 ; 3 904 610 ; 50 classes), BlogCatalog (10 312 ; 333 983 ; 39 classes), Flickr (80 513 ; 5 899 882 ; 195 classes). Tâches : plus proches voisins (qualitatif) et **classification multi-étiquettes de nœuds** (régression logistique un-contre-tous, Macro-F1 moyenné sur 10 répétitions, 1 % / 10 % / 1 % de nœuds étiquetés). Références : DeepWalk, node2vec, LINE, RandNE. FastRP : $d=512$, deux hyper-paramètres réglés ($\beta$ et $\alpha_4$) par optimisation bayésienne (20 essais). Temps CPU sur un seul fil.
- **Résultats principaux** :

  | (Tables 2 et 4) | WWW-200K | WWW-10K | BlogCatalog | Flickr |
  |---|---|---|---|---|
  | Temps CPU FastRP | 136,0 s | 7,8 s | 6,0 s | 33,1 s |
  | Temps CPU DeepWalk | 6,9 jours | 9,2 h | 8,7 h | 3,1 jours |
  | Accélération | ×4 383 | ×4 246 | ×5 220 | ×8 091 |
  | Macro-F1 FastRP (%) | — | 26,92 | 23,43 | 15,02 |
  | Macro-F1 DeepWalk / node2vec (%) | — | 25,54 / 27,42 | 21,30 / 21,44 | 14,00 / 11,89 |

  - Sensibilité sur BlogCatalog (§4.7, Fig. 3) : meilleur Macro-F1 (plus de 20,6 %) à $\beta=-0{,}9$, contre 19,5 % sans normalisation ($\beta=0$) ; meilleur $\alpha_4$ = 2 ou 4 ; FastRP dépasse toutes les références dès $d=256$.
  - Passage à l'échelle linéaire en $n$ et en $m$ sur des graphes d'Erdős-Rényi (§4.8).
  - Travaux connexes (§5) : pour les graphes bipartis utilisateur–objet, P³ classe les objets par les entrées de la **puissance 3 de la matrice de transition** ; comme ce classement est dominé par les objets populaires, P³$_\alpha$ et RP³$_\beta$ le re-pondèrent — idée « similar to the normalization strategy in this paper ».
- **Limites** :
  - *Dans l'article* : **aucune expérience de prédiction de liens** (classification de nœuds et voisins seulement) ; méthode transductive, sans attributs de nœuds ; la convergence $A^k_{ij}\to d_j/2m$ suppose un graphe **non biparti** (§3.2) ; l'Algorithme 1 écrit « for i = 2 to n » là où le texte itère jusqu'à $k$.
  - *Remarque personnelle* : sur notre graphe User–Movie biparti, les puissances impaires de $A$ relient un utilisateur à des films et les puissances paires à des utilisateurs, d'où l'intérêt de poids non nuls en positions paire **et** impaire. Le plongement dépend du tirage de $R$ : sans graine fixée, deux exécutions donnent des vecteurs différents, ce qui touche directement notre critère de stabilité. Rien dans la méthode ne fournit d'explication : c'est bien une boîte noire pour notre comparaison.
- **Code** : <https://github.com/GTmac/FastRP> — Python (NumPy, pandas, gensim d'après les imports de `fastrp.py`) et *notebook* Jupyter, licence MIT, 59 étoiles, dernier *push* le 2019-11-04, non archivé (non maintenu). Implémentation maintenue : Neo4j Graph Data Science, procédures `gds.fastRP.*` (documentation « Fast Random Projection », version courante 2026.10), qui étend l'original aux graphes orientés et pondérés et aux propriétés de nœuds.
- **Citations utiles** :
  > "FastRP is over 4,000 times faster than state-of-the-art methods such as DeepWalk and node2vec, while achieving comparable or even better performance as evaluated on several real-world networks on various downstream tasks." — Abstract

  > "popular items tend to dominate the recommendation list for most users." — §5
- **À retenir pour le projet** : $\beta<0$ est, côté boîte noire, l'analogue de notre pénalité de hub ; les poids d'itération fixent la longueur des chemins vus par le plongement (3 itérations = chemins jusqu'à la longueur 3, comme notre prédicteur transparent) ; les gains de vitesse annoncés concernent l'apprentissage du plongement, pas l'explication.

---

<a id="f10"></a>

### 10. Borile et al. - Evaluating Link Prediction Explanations for Graph Neural Networks

- **Référence** : Claudio Borile, Alan Perotti, André Panisson (CENTAI Institute, Turin). arXiv:2308.01682 (v1, 3 août 2023) ; accepté à xAI 2023 (Lisbonne, 26–28 juillet 2023) d'après le commentaire arXiv. <https://arxiv.org/abs/2308.01682>
- **Problème** : la validation des explications est peu traitée, et pas du tout pour la prédiction de liens (les travaux d'évaluation existants ne concernent que la classification de nœuds ou de graphes, §2.2). RQ1 : comment valider des explicateurs de prédiction de liens ? RQ2 : que révèlent-ils des modèles ?
- **Idée / méthode** :
  - *Cadre* (§3) : un modèle de prédiction de liens = encodeur de nœuds + décodeur calculant une similarité entre deux plongements. Un explicateur associe, pour un lien $(i,j)$, un score à chaque arête de $E$ et à chaque attribut de $X$.
  - *Explicateurs comparés* (§3.1) : GNNExplainer (perturbation ; un seul masque sur les graphes de calcul de $i$ et $j$), Integrated Gradients (gradient), Deconvolution (décomposition), LRP (règle $\varepsilon$-stabilisée). Exemple jouet (Fig. 1) : IG attribue des scores positifs **et négatifs** (une arête peut « éloigner » les deux plongements) ; GNNExplainer, aux masques positifs, ne restitue qu'une partie de la vérité.
  - **Métriques de type fidélité adaptées à la prédiction de liens** (§3.2) :
    - *avec vérité terrain* : scores binarisés (seuil 0,5 pour GNNExplainer, 0 pour les autres, ou seuil optimal sur la courbe ROC) puis matrice de confusion ; on rapporte **sensibilité** (taux de vrais positifs) et **spécificité** (taux de vrais négatifs) ;
    - *sans vérité terrain* : **courbes d'insertion et de suppression** (Petsiuk et al., vision par ordinateur), adaptées pour la première fois aux graphes selon les auteurs. Arêtes et/ou attributs triés par score décroissant ; suppression progressive, ou insertion progressive à partir d'un graphe vide ; on trace la sortie du modèle en fonction de la fraction traitée, et on compare à une courbe aléatoire moyenne $\gamma_r$. **Score d'aire** : avec $A^+$ l'aire entre la courbe de l'explicateur $\gamma_e$ et $\gamma_r$ là où $\gamma_e>\gamma_r$, $A^-$ l'aire là où $\gamma_e<\gamma_r$, $U$ l'aire au-dessus de $\gamma_r$ et $L$ l'aire au-dessous,

      $$s_{ins} = \frac{A^+}{U} - \frac{A^-}{L} \in [-1,1] \quad\text{(Eq. 3)}, \qquad s_{del} = \frac{A^-}{L} - \frac{A^+}{U} \in [-1,1] \quad\text{(Eq. 4)}$$

      1 = explication idéale, 0 = équivalent au hasard, négatif = pire que le hasard. La courbe de suppression est « closely related to the fidelity and sparsity metrics » ; le score d'aire les résume en un seul nombre.
- **Protocole d'évaluation** (§4) : 2 encodeurs (VGAE, GIN) × 2 décodeurs (produit scalaire + sigmoïde, similarité cosinus) × 4 explicateurs. Synthétique : modèle à blocs stochastiques (un lien est attendu si les deux nœuds sont dans le même bloc) et Watts-Strogatz (fermeture de triangle), attributs = identité. Réel : Cora (2 708 nœuds, 5 429 liens), PubMed (19 717 ; 44 338), DDI (1 514 médicaments, 48 514 arêtes, attributs Node2Vec de dimension 128). Explications calculées sur les liens de test, plusieurs graines.
- **Résultats principaux** :

  | Score d'aire, arêtes, encodeur GIN (Table 1, médiane ± écart-type) | Cora | PubMed | DDI |
  |---|---|---|---|
  | Insertion — GNNExplainer | 0,13 ± 0,22 | 0,28 ± 0,30 | 0,93 ± 0,38 |
  | Insertion — Integrated Gradients | 0,72 ± 0,27 | 0,89 ± 0,25 | 0,96 ± 0,29 |
  | Insertion — Deconvolution | 0,67 ± 0,31 | 0,77 ± 0,29 | 0,92 ± 0,27 |
  | Insertion — LRP | 0,02 ± 0,32 | 0,03 ± 0,40 | −0,1 ± 0,35 |
  | Suppression — GNNExplainer | 0,08 ± 0,11 | 0,03 ± 0,10 | 0,22 ± 0,12 |
  | Suppression — Integrated Gradients | 0,23 ± 0,11 | 0,26 ± 0,15 | 0,43 ± 0,15 |
  | Suppression — Deconvolution | 0,23 ± 0,11 | 0,24 ± 0,15 | 0,38 ± 0,13 |
  | Suppression — LRP | 0,01 ± 0,25 | −0,11 ± 0,38 | 0,23 ± 0,31 |

  - IG est le meilleur dans tous les cas, Deconvolution une bonne alternative ; GNNExplainer doit être entraîné et dépend fortement de ses hyper-paramètres (§5).
  - **Influence du décodeur** (§4.1, Fig. 5) : à encodeur identique, la qualité des explications s'effondre quand le décodeur est une similarité cosinus au lieu d'un produit scalaire. Explication des auteurs : avec le cosinus, les nœuds deviennent plus semblables à mesure qu'on masque l'information, d'où des solutions dégénérées (sous-graphe vide, tous attributs masqués) pour les méthodes qui maximisent la sortie du modèle ; la normalisation produit des scores proches de zéro.
  - **Influence de l'encodeur** (§4.2, Fig. 8) : à performance de prédiction comparable (Cora : AUC 0,952 pour VGAE, 0,904 pour GIN), le score d'aire sur les arêtes est quasi nul pour VGAE (le modèle tire son signal des attributs) et nettement positif pour GIN.
  - Sur le modèle à blocs, GNNExplainer a une bonne spécificité mais une mauvaise sensibilité (masques trop creux quand l'explication attendue est grande).
- **Limites** : attribution par arête et par attribut seulement, pas d'explication par chemin ; graphes homogènes, deux encodeurs ; les scores d'aire d'insertion et de suppression ne sont pas comparables entre eux (normalisations différentes, §3.2) ; les graphes de connaissances à relations typées sont explicitement hors champ (§2.2) ; l'insertion à partir d'un graphe vide évalue le modèle loin de sa distribution d'entraînement (*lecture critique*, voir les fiches hors distribution du fichier 01).
- **Code** : <https://github.com/cborile/eval_lp_xai> — *notebooks*, PyTorch 1.13.1, PyTorch Geometric 2.3.0, Captum (`environment.yml`), **aucune licence déclarée**, 0 étoile, unique *push* le 2023-05-25.
- **Citations utiles** :
  > "The validation of explanations is a generally overlooked topic in XAI, and LP tasks are no exceptions." — §3.2

  > "The explanation quality drops drastically if the model uses the cosine distance." — §4.1

  > "IG performs better in all cases, and this is coherent with previous results on GCNs for node and graph classification tasks" — §5
- **À retenir pour le projet** : les courbes d'insertion/suppression avec **référence aléatoire** et score d'aire sont directement applicables à nos quatre stratégies (retirer les arêtes ou chemins de l'explication par ordre d'importance et suivre le score du lien) ; choisir le produit scalaire ou une régression logistique plutôt qu'un cosinus comme décodeur de la boîte noire ; deux modèles de même précision peuvent s'expliquer très différemment.

---

<a id="f11"></a>

### 11. Travaux récents (2023–2025)

#### 11a. Power-Link - Path-based Explanation for Knowledge Graph Completion

- **Référence** : Heng Chang, Jiangnan Ye, Alejo Lopez-Avila, Jinhua Du, Jia Li. KDD '24, Barcelone, 25–29 août 2024, 12 pages. DOI 10.1145/3637528.3671683. arXiv:2401.02290 (v2). <https://arxiv.org/abs/2401.02290>
- **Problème** : expliquer par des chemins les prédictions de modèles de complétion de graphes de connaissances à base de GNN (encodeur RGCN, WGCN ou CompGCN + décodeur TransE, DistMult ou ConvE). Critique de PaGE-Link (§5.2) : recherche de plus courts chemins non parallélisable, bruit introduit en début d'apprentissage, explications souvent semblables à celles de GNNExplainer.
- **Idée / méthode** :
  - *Triplet Edge Scorer* (§5.1, Eq. 1–3) : un MLP note chaque arête à partir de la combinaison (concaténation, ou normes euclidiennes des différences) des plongements du triplet de l'arête et du triplet cible ; d'où une matrice de probabilités $\mathbf{M}$ sur le graphe de calcul élagué (k-core).
  - *Renforcement des chemins par puissances de graphe* (§5.2) : on ne propage que la ligne de la tête cible, $\mathbf{u}^{(l)} = \mathbf{u}^{(1)}\mathbf{M}^{l-1}$ (Eq. 7), dont la composante $k$ est la somme des probabilités de tous les chemins de longueur $l$ vers $k$ ; normalisation par le nombre de chemins $\mathbf{a}^{(l)} = \mathbf{a}^{(1)}\mathbf{A}^{l-1}$ et racine $l$-ième (Eq. 8) pour obtenir une probabilité moyenne d'arête ; $P_{on} = \frac{1}{L-1}\sum_{l=1}^{L}\mathbf{u}^{(l)}_{\hat k}$ (Eq. 9).
  - **Objectif** : $\mathcal{L}_{total} = \mathcal{L}_{prediction} + \mathcal{L}_{path} + \gamma\lVert\mathbf{M}\rVert_2$ (Eq. 12), avec $\mathcal{L}_{path} = -\log(P_{on})$ (Eq. 10) et $\mathcal{L}_{prediction} = -\log P_\Phi(Y=1\mid G=\mathbf{M}\odot\mathcal{G}^k_c, \langle\hat h,\hat r,\hat t\rangle)$ (Eq. 11). Les arêtes hors chemin ne sont pas pénalisées, contrairement à PaGE-Link.
  - *Extraction* (§5.3) : Dijkstra avec l'inverse des scores comme coûts. Ordre de puissance 3 (chemins de longueur ≤ 3), au motif que les chemins plus longs sont moins porteurs de sens et plus coûteux.
- **Protocole d'évaluation** (§6) : FB15k-237 (500 triplets) et WN18RR (200 triplets) ; 9 modèles ; références GNNExp-Link, PGExp-Link (Dijkstra appliqué à leurs masques) et PaGE-Link. Métriques, pour $N$ triplets, $\mathcal{G}_c$ le graphe de calcul, $\mathcal{G}_s$ le sous-graphe explicatif et $\hat y^{\mathcal{G}}$ le score du modèle :

  $$F^+ = \frac{1}{N}\sum_{i=1}^{N}\big(\hat y_i^{\mathcal{G}_c} - \hat y_i^{\mathcal{G}_{c\setminus s}}\big) \;\text{(Eq. 14)}, \qquad F^- = \frac{1}{N}\sum_{i=1}^{N}\big(\hat y_i^{\mathcal{G}_s} - \hat y_i^{\mathcal{G}_c}\big) \;\text{(Eq. 15)}$$

  $$H\Delta R = 1 - \frac{1}{N}\sum_{i=1}^{N}\mathbb{1}\big[\hat y_i^{\mathcal{G}_t} > \hat y_i^{\mathcal{G}_c}\big] \;\text{(Eq. 16)}$$

  où $\mathcal{G}_t$ est le graphe de calcul privé des arêtes des $m$ chemins explicatifs ($H\Delta R{:}m$) ; plus la parcimonie « douce » du masque. Évaluation humaine en complément.
- **Résultats principaux** : Table 2, RGCN + TransE sur FB15k-237 : $F^+$ = 0,699 (Power-Link) contre 0,496 (PaGE-Link), 0,408 (PGExp-Link), 0,479 (GNNExp-Link) ; $F^-$ = 0,088 contre 0,400 / 0,488 / 0,418. Les auteurs annoncent une supériorité « consistently » ; la table contient toutefois des exceptions (WGCN + ConvE sur FB15k-237 : $F^+$ = 0,416 contre 0,835 pour PGExp-Link). Table 3 : 2,369 s par explication contre 7,99 s pour PaGE-Link (graphes de 2 335 nœuds et 51 649 arêtes en moyenne). Sur les jeux de PaGE-Link : +0,05 d'AUC et environ 1,5 fois plus rapide (§7.2). **Évaluation humaine** (§7.3) : 100 prédictions, 300 évaluations, choix multiples autorisés ; 64,7 % retiennent Power-Link, 55,0 % PaGE-Link, 58,7 % PGExp-Link, 56,7 % GNNExp-Link — écarts faibles.
- **Limites** : résultats plus faibles sur WN18RR (graphe petit et creux, chemins rares, §7.1) ; modèles CompGCN difficiles à expliquer pour toutes les méthodes ; un masque appris par triplet ; pas de section « limites ».
- **Code** : le dépôt cité, <https://github.com/OUTHIM/power-link>, indique « We were not be able to open-source the code due to the policy of the company » et renvoie à une réimplémentation officielle, <https://github.com/Jiangnan0522/power-link> (PyTorch + DGL, licence MIT-0, créée le 2026-04-27, dernier *push* le 2026-04-28).
- **Citations utiles** :
  > "We also observe that PaGE-Link often generates similar explanations as the GNNExplainer, which is not equipped with a path-enforcing training strategy." — §5.2

  > "it is worth noting that longer paths may be less meaningful to the users, and higher powering order requires more computational power." — §7.2

#### 11b. eXpath - eXpath: Explaining Knowledge Graph Link Prediction with Ontological Closed Path Rules

- **Référence** : Ye Sun, Lei Shi, Yongxin Tong (Beihang University). arXiv:2412.04846 (v1, 6 décembre 2024), prépublication soumise à PVLDB. <https://arxiv.org/abs/2412.04846>
- **Problème** : les explications de modèles à plongements (Kelpie, Criage, Data Poisoning) se limitent à des faits à un saut autour de la tête ou de la queue et n'ont pas de sémantique lisible ; énumérer les chemins est exclu, leur nombre croissant exponentiellement avec la longueur.
- **Idée / méthode** (§4) : (1) *agrégation* — parcours en largeur de $h$ à $t$, longueur ≤ 3, puis compression en **chemins de relations** (on efface les entités intermédiaires) ; (2) *extraction de règles* — règles à chemin fermé $CP : r(A_0,A_n) \leftarrow \bigwedge_{i=1}^{n} r_i(A_{i-1},A_i)$ et règles de transition de propriété $PT : r(X,c) \leftarrow r_0(X,c')$ (Eq. 3), filtrées par pertinence locale puis par confiance standard, couverture de tête et support (Eq. 4 ; seuils minSC = 0,1, minHC = 0,01, minSupp = 10) ; (3) *sélection des faits critiques* — chaque fait est noté par agrégation de type Noisy-OR des confiances des règles qui le soutiennent ; l'explication est un petit ensemble de faits (4 au plus), chacun accompagné des règles et chemins qui le justifient.
- **Protocole d'évaluation** (§5) : FB15k, FB15k-237, WN18, WN18RR ; ComplEx, ConvE, TransE ; références Kelpie, DP, Criage, KGEAttack ; 100 prédictions ; on retire les faits de l'explication, on réentraîne, et on mesure $\delta H@1 = 1 - \frac{\sum_f H@1(M_x,f)}{\sum_f H@1(M_o,f)}$ et $\delta MRR = 1 - \frac{\sum_f RR(M_x,f)}{\sum_f RR(M_o,f)}$ (Eq. 9), moyennés sur cinq exécutions.
- **Résultats principaux** : +12,4 % de $\delta MRR$ par rapport à la meilleure méthode existante pour les explications à plusieurs faits, +20,2 % en fusion avec les méthodes existantes ; sans les règles CP, baisse moyenne de 20,3 % (§6) ; temps d'explication réduit de 61,4 % (résumé).
- **Limites** : prépublication ; l'évaluation par attaque mesure l'effet de **faits** retirés, pas celui des chemins eux-mêmes (retirer un chemin entier modifie trop le graphe pour être évalué ainsi, §1) ; dans les graphes creux, les explications à un saut suffisent souvent (§4).
- **Code** : <https://github.com/cs-anonymous/eXpath> — Python, PyTorch (README), **aucune licence déclarée**, 5 étoiles, dernier *push* le 2025-07-11.
- **Citation utile** :
  > "the number of simple paths from h to t grows exponentially with the path length, making even 3-hop paths computationally prohibitive." — §4.1

#### 11c. LinkLogic - LinkLogic: A New Method and Benchmark for Explainable Knowledge Graph Predictions

- **Référence** : Niraj Kumar-Singh, Gustavo Polleti, Saee Paliwal, Rachel Hodos-Nkhereanye. arXiv:2406.00855 (v1, 2 juin 2024). <https://arxiv.org/abs/2406.00855>
- **Problème** : l'évaluation des explicateurs de modèles à plongements repose sur des exemples choisis ou sur des études utilisateur longues ; il n'existe pas de jeu de référence.
- **Idée / méthode** (§3.2) : modèle de substitution **local**. (1) Requêtes perturbées : $\hat{\mathbf{h}}_i = \mathbf{h} + \alpha\,\mathcal{N}(0,\sigma_h^2 I)$, de même pour $\mathbf{t}$ (Eq. 1). (2) Chemins candidats partant de $h$ ou de $t$, ou reliant les deux, notés par $S(P) = \frac{1}{l}\sum_{j=1}^{l} -\log\big(1 - f(e_j,r_j,e_{j+1})\big)$ (Eq. 2), $f$ étant le score de plausibilité du décodeur ; on garde les $m$ meilleurs. (3) Régression **Lasso à coefficients positifs** des scores des requêtes perturbées sur les scores des chemins (Eq. 3). (4) L'explication est la liste des chemins à coefficient strictement positif, triés.
- **Protocole d'évaluation** (§4) : jeu de référence « Parents » construit sur FB13 — pour un triplet (enfant, *parent*, parent), les chemins passant par la fratrie ou l'autre parent sont les explications attendues, avec une confiance de 1 ou 0,5 (Table 1) ; 6 260 triplets. Trois métriques : **fidélité** = $R^2$ de la régression sur des données mises de côté ; **sélectivité** = nombre de chemins dans l'explication ; **pertinence** = NDCG@k des coefficients par rapport au jeu de référence. Modèle : ComplEx (DGL-KE).
- **Résultats principaux** (§5) : 1,9 chemin en moyenne pour un fait vrai contre 0,2 pour un fait faux ou absurde ; fidélité moyenne 0,29 (vrai) contre 0,01 et 0,02 ; pertinence supérieure d'environ 40 % à une heuristique de score de chemin à $k=1$ ; quand le nombre de frères et sœurs augmente, l'heuristique multiplie les chemins redondants alors que le nombre de chemins retenus par LinkLogic reste à peu près constant ; moins de 10 s par requête sur CPU.
- **Limites** : les auteurs précisent ne pas prétendre à l'état de l'art ; un seul modèle et un seul type de relation évalués en profondeur ; fidélité absolue modeste ($R^2$ moyen de 0,29).
- **Code** : <https://github.com/niraj17singh/LinkLogic> — Python, *notebooks*, plongements entraînés avec DGL-KE (README), licence MIT, 3 étoiles, dernier *push* le 2024-06-26.
- **Citation utile** :
  > "the path score heuristic, as expected, identified more paths as the number of siblings increased (Figure 2E), resulting in highly redundant explanations." — §5.2

#### 11d. GNNShap - GNNShap: Scalable and Accurate GNN Explanation using Shapley Values

- **Référence** : Selahattin Akkas, Ariful Azad. WWW '24, Singapour, 13–17 mai 2024, p. 827–838. DOI 10.1145/3589334.3645599. arXiv:2401.04829 (v3). <https://arxiv.org/abs/2401.04829>
- **Problème** : les explications de GNN par valeurs de Shapley sont lentes et n'échantillonnent que des coalitions très petites ou très grandes. **Attention : l'article traite la classification de nœuds** (« We focus on node explanations in this work », §2.2), pas la prédiction de liens.
- **Idée / méthode** : les joueurs sont les **arêtes** du graphe de calcul ; valeur de Shapley $\phi_i = \sum_{S\subseteq\{1..n\}\setminus\{i\}} \frac{\lvert S\rvert!\,(n-\lvert S\rvert-1)!}{n!}\,[f(S\cup\{i\}) - f(S)]$ (Eq. 1), approchée à la manière de Kernel SHAP par un modèle linéaire de substitution ajusté par moindres carrés pondérés (Eq. 2–3) ; échantillonnage sur **toutes** les tailles de coalition, élagage du graphe de calcul, échantillonnage et prédictions par lots sur GPU.
- **Protocole d'évaluation** (§4) : Cora, CiteSeer, PubMed, Coauthor-CS, Coauthor-Physics, Facebook ; 100 premiers nœuds de test, 5 répétitions ; $Fidelity_-$ (Eq. 7 : écart de probabilité de la classe prédite entre le graphe de calcul et l'explication, ici après retrait des 30 % d'arêtes les moins importantes) et $Fidelity_+$ (Eq. 8 : écart après retrait des 10 arêtes les plus importantes) ; présence d'une valeur absolue dans ces formules `(non verifie)` (symboles perdus à l'extraction).
- **Résultats principaux** : meilleure $Fidelity_-$ sur les six jeux (Cora : 0,009 contre 0,021 pour la meilleure référence, Table 3) ; meilleure $Fidelity_+$ sur cinq jeux sur six (Table 4) ; jusqu'à 100 fois plus rapide que GraphSVX (§4.8). SubgraphX écarté : plus de 6 000 s pour 15 nœuds de Cora.
- **Limites** (§1) : l'échantillonnage ne donne aucune garantie sur les valeurs de Shapley calculées ; explications d'arêtes isolées, sans structure de chemin ; transposition à la prédiction de liens non étudiée.
- **Code** : <https://github.com/HipGraph/GNNShap> — PyTorch + PyTorch Geometric (README, `requirements.txt`), licence GPL-3.0, 45 étoiles, dernier *push* le 2024-03-05.
- **Citation utile** :
  > "One limitation of GNNShap lies in the fact that the sampling approach does not provide guarantees for the computed Shapley values." — §1

#### 11e. Résumés d'explications - Path-based summary explanations for graph recommenders

- **Référence** : Danae Pla Karidi, Evaggelia Pitoura. ICDE 2025, p. 973–986, DOI 10.1109/ICDE65448.2025.00078. Version lue : arXiv:2410.22020 (v2, version étendue). <https://arxiv.org/abs/2410.22020>
- **Problème** : les explications par chemins portent sur **une** recommandation ; un utilisateur qui en reçoit dix reçoit dix chemins. L'union brute des chemins provoque une surcharge d'information. Objectif : une **explication résumée** pour un utilisateur, un objet, un groupe d'utilisateurs ou un groupe d'objets.
- **Idée / méthode** (§III–IV) : trouver un sous-graphe faiblement connexe $S=(V_S,E_S)$ contenant les objets recommandés, qui **minimise $\lvert E_S\rvert$** et **maximise $\sum_{e\in E_S} w(e)$**. Poids d'arête $w(e) = w_M(e)\big(1 + \lambda\cdot\frac{\sum_{x\in S}\mathbb{1}_{e\in P}}{\lvert S\rvert}\big)$ (Eq. 1) : poids d'origine (note et récence, $w_M(u,i) = \beta_1 r + \beta_2 f(t)$) majoré par la fréquence de l'arête dans les chemins d'explication individuels. Deux algorithmes : arbre de Steiner (approximation par arbre couvrant minimal, $O(\lvert T\rvert(\lvert E\rvert + \lvert V\rvert\log\lvert V\rvert))$, rapport d'approximation ≤ 2) et arbre de Steiner à collecte de prix (PCST), plus rapide sur les grands groupes.
- **Protocole d'évaluation** (§V) : MovieLens-1M et LastFM-1M enrichis par DBpedia ; chemins individuels de PGPR et CAFE (3 arêtes au plus), puis PLM et PEARLM ; 200 utilisateurs, 100 objets ; $k$ = 1 à 10 recommandations. **Sept métriques de qualité** définies pour un sous-graphe $S$ :
  - compréhensibilité $C(S) = 1/\lvert E_S\rvert$ ;
  - actionnabilité $A(S)$ = part de nœuds « objet » dans $V_S$ ;
  - diversité $D(S) = \frac{1}{\binom{\lvert E\rvert}{2}}\sum_{e_i,e_j\in E_S}\big(1 - J(e_i,e_j)\big)$, $J$ = Jaccard des extrémités ;
  - redondance $R(S)$ = nombre de nœuds dupliqués $/\ \lvert V_S\rvert$ ;
  - cohérence = moyenne sur $k$ de $J(S_k, S_{k+1}) = \frac{\lvert V_{S_k}\cap V_{S_{k+1}}\rvert}{\lvert V_{S_k}\cup V_{S_{k+1}}\rvert}$ (stabilité quand on ajoute une recommandation) ;
  - pertinence = $\sum_{e\in E_S} w_M(e)$ ;
  - confidentialité $P(S) = 1 -$ part de nœuds « utilisateur » dans $V_S$.
- **Résultats principaux** : l'arbre de Steiner est le meilleur en compréhensibilité et en pertinence, PCST en diversité, confidentialité et passage à l'échelle ; les chemins de PGPR et CAFE sont répétitifs (redondance élevée, diversité la plus faible). Exemple (Table I) : 3 chemins totalisant 13 arêtes résumés en 6 arêtes. **Étude utilisateur** (§VI) : 30 participants (étudiants en apprentissage automatique), 5 paires d'explications ; **78,67 % préfèrent le sous-graphe résumé** aux chemins d'origine ; utilité perçue des métriques (échelle 1–5) : compréhensibilité 4,52 ; diversité 4,45 ; pertinence 4,38 ; redondance 4,14 ; actionnabilité 3,79 ; cohérence 3,72 ; confidentialité 3,69.
- **Limites** : la « compréhensibilité » est un simple inverse de taille ; l'étude utilisateur mesure une préférence déclarée, sur 30 personnes, avec des identifiants bruts (« u94 », « item 612 ») ; le résumé d'un arbre de Steiner peut **exposer davantage de nœuds utilisateurs** que les chemins d'origine (confidentialité plus faible, §V-B) ; le lien entre résumé et fidélité au modèle n'est pas mesuré.
- **Code** : <https://github.com/xsum-rec/xsum> — scripts Python, licence MIT, 0 étoile, dernier *push* le 2024-08-01.
- **Citations utiles** :
  > "this simplistic consolidation can lead to information overload, obscuring the overarching rationale and systems behavior towards the user." — §III

  > "Results showed that 78.67% of participants preferred the summarized subgraph explanations" — §VI
- **À retenir pour le projet (11a–11e)** : $F^+$, $F^-$ et $H\Delta R$ (Power-Link) sont des métriques de fidélité **pensées pour des chemins** ; les « chemins de relations » d'eXpath et le profil de CAFE sont des méta-chemins ; LinkLogic donne des métriques simples (fidélité $R^2$, sélectivité = nombre de chemins) et montre que noter les chemins un par un produit des explications redondantes ; les métriques de Pla Karidi & Pitoura (compréhensibilité $1/\lvert E_S\rvert$, redondance, cohérence de Jaccard) sont calculables telles quelles sur nos explications MovieLens et couvrent nos critères de compacité et de stabilité.

---

<a id="f12"></a>

### 12. Facteurs humains (fiches courtes)

#### 12a. T. Miller - Explanation in Artificial Intelligence: Insights from the Social Sciences

- **Référence** : Tim Miller. *Artificial Intelligence* 267, p. 1–38, 2019. DOI 10.1016/j.artint.2018.07.007. arXiv:1706.07269 (v3). <https://arxiv.org/abs/1706.07269>
- **Problème / idée** : la plupart des travaux d'IA explicable s'appuient sur l'intuition des chercheurs ; l'article passe en revue la philosophie, la psychologie et les sciences cognitives de l'explication. Quatre constats majeurs (§1.2) : les explications sont **contrastives** (on ne demande pas « pourquoi P ? » mais « pourquoi P plutôt que Q ? », Q étant le *foil*) ; **sélectionnées**, de façon biaisée (on ne donne qu'une ou deux causes parmi une infinité) ; **les probabilités comptent peu** (une généralisation statistique sans cause sous-jacente ne satisfait pas) ; **sociales** (un transfert de connaissance dans une interaction, relatif à ce que l'on croit que l'autre sait).
- **Résultats utiles** : *sélection* (§4.4) — on ne donne jamais toutes les causes ; Hilton : « causal chains are often too large to comprehend » (un récit de quelques paragraphes compte plus de 20 événements et 30 causes). Critères de sélection : différences entre le fait et le *foil*, anormalité, intention, proximité temporelle ; des sous-sections traitent de la nécessité, de la suffisance et de la responsabilité. *Évaluation* (§4.5) — probabilité, **simplicité**, généralité, cohérence avec les croyances antérieures. Read & Marcus-Newhall : les participants préfèrent l'explication qui cite moins de causes et celle qui explique plus d'événements (§4.5.1) ; Lombrozo : cette préférence persiste, atténuée, même quand les fréquences de base rendent l'explication simple moins probable (§4.5.2).
- **Limites** : revue de travaux sur l'explication entre humains ; rien sur les graphes ni sur les chemins ; pas d'expérience propre.
- **Citations utiles** :
  > "people do not ask why event P happened, but rather why event P happened instead of some event Q." — §1.2

  > "Humans are adept at selecting one or two causes from a sometimes infinite number of causes to be the explanation." — §1.2
- **Pour le projet** : justifie le top-k (sélection), le contrefactuel (contraste : « pourquoi ce film plutôt qu'un autre ? ») et la compacité comme critère.

#### 12b. Doshi-Velez & Kim - Towards A Rigorous Science of Interpretable Machine Learning

- **Référence** : Finale Doshi-Velez, Been Kim. arXiv:1702.08608 (v2, 2 mars 2017). <https://arxiv.org/abs/1702.08608>
- **Idée** : l'interprétabilité est « the ability to explain or to present in understandable terms to a human » (§1) ; elle sert quand la formalisation du problème est incomplète (§2). **Taxonomie de l'évaluation** (§3, Fig. 1), du plus spécifique et coûteux au plus général :
  - *application-grounded* (§3.1) : vrais utilisateurs, vraie tâche (un expert réalise la tâche finale avec l'explication) ;
  - *human-grounded* (§3.2) : vrais humains, tâche simplifiée — choix forcé entre deux explications, simulation directe (prédire la sortie du modèle à partir de l'explication), simulation contrefactuelle (que changer pour changer la sortie ?) ;
  - *functionally-grounded* (§3.3) : sans humains, avec un substitut formel de la qualité (par exemple la parcimonie), légitime surtout quand la classe de modèles a déjà été validée par des humains.
- **Autres éléments** (§4.3) : facteurs liés à la méthode — forme des « cognitive chunks » (unités de base de l'explication), **leur nombre**, niveau de compositionnalité, monotonie, incertitude.
- **Limites** : texte de positionnement, sans expérience.
- **Citation utile** :
  > "Functionally-grounded evaluation requires no human experiments; instead, it uses some formal definition of interpretability as a proxy for explanation quality." — §3.3
- **Pour le projet** : fidélité, compacité, stabilité et coût sont des évaluations *functionally-grounded* ; un test de compréhensibilité (choix forcé ou simulation directe auprès de quelques lecteurs) serait *human-grounded*.

#### 12c. Lipton - The Mythos of Model Interpretability

- **Référence** : Zachary C. Lipton. arXiv:1606.03490 (v3) ; atelier WHI @ ICML 2016 ; *ACM Queue* 16(3), 2018 ; *Communications of the ACM* 61(10), p. 36–43, 2018. <https://arxiv.org/abs/1606.03490>
- **Idée** : « interprétabilité » n'est pas un concept unique. Motivations distinctes (§2) : confiance, causalité, transférabilité, caractère informatif, décision équitable. Propriétés distinctes (§3) : **transparence** — simulabilité (une personne peut dérouler tout le modèle en un temps raisonnable), décomposabilité (chaque partie a un sens), transparence algorithmique — et **interprétabilité *post-hoc*** — explications textuelles, visualisations, explications locales, explications par l'exemple.
- **Résultats utiles** : un modèle linéaire ou un arbre trop grand n'est pas plus transparent qu'un petit réseau (§3.1.1, §4.1) ; toute affirmation d'interprétabilité doit préciser la définition retenue (§4.2) ; les explications *post-hoc* peuvent être plausibles et trompeuses (§4.4).
- **Citations utiles** :
  > "To be meaningful, any assertion regarding interpretability should fix a specific definition." — §4.2

  > "one might - deliberately or not - optimize an algorithm to present misleading but plausible explanations." — §4.4
- **Pour le projet** : notre prédicteur par chemins n'est « transparent » au sens de la simulabilité que si la somme porte sur peu de chemins ; au-delà, il lui faut aussi une explication sélectionnée.

#### 12d. Rudin - Stop Explaining Black Box Machine Learning Models for High Stakes Decisions and Use Interpretable Models Instead

- **Référence** : Cynthia Rudin. *Nature Machine Intelligence* 1(5), p. 206–215, 2019. DOI 10.1038/s42256-019-0048-x. arXiv:1811.10154 (v3). <https://arxiv.org/abs/1811.10154>
- **Idée** : pour les décisions à fort enjeu, préférer un modèle interprétable par construction à l'explication *a posteriori* d'une boîte noire. Arguments (§2) : (i) le compromis précision–interprétabilité est un mythe, surtout sur données structurées à attributs porteurs de sens ; (ii) une explication n'est jamais parfaitement fidèle, sinon elle serait le modèle ; (iii) elle a souvent peu de sens ou trop peu de détails ; (iv) et (v) problèmes d'intégration d'information extérieure et de chaînes de décision compliquées. Argument des « ensembles de Rashomon » : s'il existe beaucoup de modèles presque aussi précis, l'un d'eux est probablement interprétable.
- **Limites** : texte de position, centré sur les décisions à fort enjeu (santé, justice) ; la recommandation de films n'en relève pas.
- **Citations utiles** :
  > "Explanations must be wrong. They cannot have perfect fidelity with respect to the original model." — §2 (ii)

  > "sparsity is a useful measure of interpretability, since humans can handle at most 7±2 cognitive entities at once" — §1
- **Pour le projet** : motive la présence d'un prédicteur transparent dans la comparaison et la mesure de l'écart de précision qu'il concède aux boîtes noires ; rappelle que la fidélité d'une explication *post-hoc* est par nature inférieure à 100 %.

#### 12e. G. A. Miller - The Magical Number Seven, Plus or Minus Two: Some Limits on Our Capacity for Processing Information

- **Référence** : George A. Miller. *Psychological Review* 63(2), p. 81–97, 1956. DOI 10.1037/h0043158. Texte lu : transcription « Classics in the History of Psychology ».
- **Idée** : deux limites distinctes. (1) *Jugement absolu* d'un stimulus à une dimension : capacité de canal d'environ 2,5 bits pour la hauteur d'un son, soit environ six catégories ; sur l'ensemble des variables étudiées, moyenne 2,6 bits (écart-type 0,6), soit environ 6,5 catégories, de 4 à 10 à un écart-type. (2) *Mémoire immédiate* : environ sept éléments, **indépendamment de la quantité d'information par élément** — d'où la distinction entre *bits* et *chunks*. Le **recodage** (regrouper les éléments en unités plus grosses et nommées) augmente la quantité d'information retenue à nombre de *chunks* constant.
- **Limites** : l'auteur met lui-même en garde contre l'idée d'un nombre magique unique ; aucune expérience ne porte sur des explications, des graphes ou des chemins ; Rudin associe à cette référence celle de Cowan (2010), « The magical mystery four » (non lue).
- **Citations utiles** :
  > "Absolute judgment is limited by the amount of information. Immediate memory is limited by the number of items." — section « The Span of Immediate Memory »

  > "But I suspect that it is only a pernicious, Pythagorean coincidence." — section « Summary », dernier paragraphe
- **Pour le projet** : « 7 ± 2 » ne peut servir que d'ordre de grandeur pour borner la taille d'une explication ; l'idée de recodage plaide pour les résumés par méta-chemins (un motif nommé = un *chunk*).

#### 12f. Complément - An Evaluation of the Human-Interpretability of Explanation

- **Référence** : Isaac Lage, Emily Chen, Jeffrey He, Menaka Narayanan, Been Kim, Sam Gershman, Finale Doshi-Velez. arXiv:1902.00006 (v2, 28 août 2019). <https://arxiv.org/abs/1902.00006>
- **Idée et résultats** : expériences contrôlées sur Amazon Mechanical Turk (150 participants recrutés par expérience, deux domaines) avec des explications sous forme d'ensembles de règles ; on fait varier la longueur de l'explication, le nombre de concepts nouveaux (*cognitive chunks*) et les répétitions de variables ; on mesure temps de réponse, exactitude et satisfaction (§3). Résultats (§4) : plus de complexité = temps de réponse plus long, mais l'effet dépend du type de complexité — de l'ordre de 20 s pour de nouveaux *chunks*, de 10 s pour la longueur, quelques secondes pour les répétitions ; aucun effet significatif sur l'exactitude ; la satisfaction suit le temps de réponse.
- **Limites** : explications par règles, pas par chemins ; tâche artificielle.
- **Citation utile** :
  > "Introducing new cognitive chunks can result in overall increases in response time on the order of 20 seconds, whereas increases in length has increases on the order of 10 seconds." — §4

---

<a id="f13"></a>

## 13. Réponses directes aux questions Q1–Q10

**Q1 — PaGE-Link.** *Algorithme* (Algorithme 1) : extraction de l'ego-graphe à $L$ sauts de $(s,t)$ ; élagage k-core qui ne supprime jamais $s$ ni $t$ (§5.1) ; apprentissage d'un masque par type d'arête avec $\mathcal{L}_{pred} = -\log P_\Phi(Y=1\mid \mathcal{E}\odot\sigma(\mathcal{M}),(s,t))$ (Eq. 1) et $\mathcal{L}_{path} = -\sum_r(\alpha\sum_{e\in\mathcal{E}_{path}}\mathcal{M}^r_e - \beta\sum_{e\notin\mathcal{E}_{path}}\mathcal{M}^r_e)$ (Eq. 2) ; $\mathcal{E}_{path}$ = arêtes des cinq plus courts chemins. *Génération des chemins* : algorithme de **Dijkstra** (dans le code : Dijkstra bidirectionnel dans un générateur de k plus courts chemins simples adapté de NetworkX, de type Yen), coût d'une arête $(u,v)$ = $-Score(e) = \log D_v - \log\sigma(\mathcal{M}_e)$ (Eq. 4). *Hubs* : borne $D_{max}$ dans la définition, retrait optionnel des nœuds de très fort degré, et terme $-\log D_v$ du coût. *Complexité* : $O(\lvert\mathcal{E}_c\rvert + \lvert\mathcal{E}^k_c\rvert T)$ (Table 3), linéaire en arêtes en pratique (Fig. 2b). *Jeux et vérité terrain* : AugCitation (AMiner augmenté d'arêtes *likes*) et UserItemAttr (synthétique) ; vérité terrain = chemins de longueur bornée par $l_{max}$ = 3 dont les nœuds intermédiaires ont un degré borné par $D_{max}$ (30 ou 15), limités aux $P_{max}$ = 5 chemins de plus petite somme de degrés (§6.1, Table 5). *Métriques* : ROC-AUC du masque, *path hit rate*, évaluation humaine. *Résultats* : AUC 0,928 / 0,954 contre 0,829 / 0,608 (GNNExp-Link) et 0,586 / 0,578 (PGExp-Link), Table 4 ; *hit rate* à $B=50$ : 0,194 et 0,705 contre au plus 0,002 et 0,032 (Table 6). *Évaluation humaine* : 100 liens, 340 évaluations, 78,79 % pour PaGE-Link (§7). *Limites* : prédictions positives seulement ; vérité terrain construite avec le même a priori que la méthode ; pas de mesure de fidélité ; critiques de Power-Link (§5.2). Détails : [fiche 1](#f1).

**Q2 — Kelpie.** *Définitions* (§2.2) : explication **nécessaire** = plus petit ensemble de faits d'entraînement de $h$ dont le retrait change la queue prédite ; **suffisante** = plus petit ensemble de faits de $h$ qui, ajouté à des entités aléatoires $c$, leur fait prédire $t$. *Pipeline* (§4) : Pre-Filter (20 faits les plus proches topologiquement de $t$) → Explanation Builder (combinaisons de taille 1 à 4, visite par pertinence préliminaire, arrêt probabiliste) ↔ Relevance Engine (post-training de *mimics* homologues et non homologues, plongements du reste du modèle gelés ; pertinence = variation de rang). *Métriques* : $\Delta H@1$ et $\Delta MRR$ après **réentraînement** sur 100 prédictions (nécessaire) ou 1 000 conversions (suffisant) ; perte d'efficacité après sous-échantillonnage (minimalité). *Chiffres* ($\Delta H@1$) : ComplEx, nécessaire — hors FB15k-237, −0,850 à −0,980 contre −0,540 à −0,810 pour DP ; sur FB15k-237, −0,590 contre −0,340 (Table 3). ConvE, suffisant — hors FB15k-237, +0,677 à +0,903 contre +0,234 à +0,396 pour DP ; sur FB15k-237, +0,225 contre +0,202 (Table 4). *Tailles* : 1,67 à 3,83 faits en nécessaire, 1,00 à 3,43 en suffisant (Table 5). Étude utilisateur : 8,6/10 et 84,9 % de bonnes réponses (§5.7). Détails : [fiche 2](#f2).

**Q3 — PGPR et CAFE.** PGPR : agent d'apprentissage par renforcement partant de l'utilisateur ; à l'inférence, recherche en faisceau guidée par la politique (Algorithme 1), et pour chaque objet atteint on garde le chemin de plus forte probabilité générative (§3.4). CAFE : profil de motifs relationnels pondérés (sac à dos, Eq. 4), fusionné en arbre de disposition exécuté niveau par niveau par des modules neuronaux par relation (Algorithme 1, §3.2). **Dans les deux articles, seule la précision de la recommandation est évaluée** (NDCG, Recall, HR, Precision sur le top 10), avec des statistiques de chemins ou de temps et des études de cas ; aucune mesure de fidélité, aucune étude utilisateur. Les premières mesures de qualité de ces chemins viennent d'autres auteurs (Balloccu et al., [fiche 7](#f7)). Détails : [fiche 3](#f3).

**Q4 — Les deux surveys.** *Taxonomie de Guo et al.* : *embedding-based* (presque jamais d'explication), *path-based* (méta-chemin, règle ou chemin saillant comme explication), *unified* (propagation lue comme motif de préférence) — tableau de la [fiche 4](#f4). *Taxonomie de Zhang & Chen* : deux dimensions, style de l'explication × modèle ; pour les graphes : voisinage, graphes bi/tripartis, graphes de connaissances, *post-hoc* ([fiche 5](#f5)). *Problèmes ouverts sur l'évaluation* : Zhang & Chen, §4.3 et §6.2 — pas de mesure hors ligne utilisable, la « Model Fidelity » n'étant qu'un taux d'objets explicables ; distinction entre perspective utilisateur (persuasion, efficacité, transparence, confiance, satisfaction) et perspective algorithme (fidélité au mécanisme réel) ; manque d'études du comportement des utilisateurs. Guo et al. ne mentionnent pas l'évaluation des explications parmi leurs directions futures (§6).

**Q5 — PRINCE.** *Définition* (§2) : $A^*\subseteq A$ (actions = arêtes sortantes de $u$) est une explication contrefactuelle si son retrait change la recommandation de tête ; minimale s'il n'en existe pas de plus petite. *Algorithme* (§3–4) : grâce à $PPR(u,rec\mid A^*) = PPR(u,u\mid A^*)\cdot f(\cdot)$ (Théorème 4.1), il suffit de scores calculés une fois sur le graphe privé des actions de $u$ ; pour chaque candidat, tri des contributions $W(u,n_i)(PPR(n_i,rec\mid A) - PPR(n_i,rec^*\mid A))$ et retrait glouton, optimal (Théorème 4.2). *Complexité* : $O(\lvert I\rvert\times\lvert A\rvert\times\log\lvert A\rvert)$ plus le calcul des PPR. *Taille* (Table 2, $k=5$) : 3,41 (Amazon) et 1,66 (Goodreads) actions contre 4,62 / 2,19 (HC) et 5,01 / 4,37 (SP). *Étude utilisateur* (§6) : 70 % trouvent les explications par actions plus utiles ; 1,91 contre 1,78 sur 3 face à un chemin. Détails : [fiche 6](#f6).

**Q6 — Balloccu et al.** *LIR* : moyenne mobile exponentielle des horodatages des interactions de l'utilisateur (Eq. 2), normalisée min–max par utilisateur, moyennée sur les chemins de la liste. *SEP* : même lissage appliqué au degré entrant des entités d'un même type (Eq. 3), normalisé par type. *ETD* : $\lvert\omega_{\hat L_u}\rvert / \min(k, \lvert\omega_L\rvert)$ (Eq. 4). *Optimisation* : ré-ordonnancement *soft* (on change seulement le chemin associé à chaque objet, Eq. 5) ou *weighted* (glouton $(1-\alpha)\cdot$pertinence $+\ \alpha\cdot$propriété, Eq. 6) ; dans la suite KBS, terme ajouté au score d'élagage des actions de PGPR (Eq. 10). Détails : [fiche 7](#f7).

**Q7 — Formules et argument L3.** Avec $\Gamma(x)$ les voisins et $k(x)$ le degré :

| Indice | Formule | Source lue |
|---|---|---|
| Voisins communs | $\lvert\Gamma(x)\cap\Gamma(y)\rvert$ | Liben-Nowell & Kleinberg, Fig. 2 ; Zhou et al., Eq. 2 |
| Jaccard | $\lvert\Gamma(x)\cap\Gamma(y)\rvert / \lvert\Gamma(x)\cup\Gamma(y)\rvert$ | idem, Eq. 4 |
| Adamic-Adar | $\sum_{z\in\Gamma(x)\cap\Gamma(y)} 1/\log k(z)$ | Adamic & Adar, §3 (forme d'origine sur éléments partagés) ; Liben-Nowell & Kleinberg ; Zhou et al., Eq. 10 ; $\log_2$ chez Daminelli et al. |
| Allocation de ressources | $\sum_{z\in\Gamma(x)\cap\Gamma(y)} 1/k(z)$ | Zhou et al., Eq. 11 |
| Attachement préférentiel | $k(x)\cdot k(y)$ | Liben-Nowell & Kleinberg ; Zhou et al., Eq. 9 |
| Katz | $\sum_{\ell\ge1}\beta^\ell\,\lvert paths^{\langle\ell\rangle}_{x,y}\rvert$ ; sous forme matricielle $(I-\beta M)^{-1}-I$ | Liben-Nowell & Kleinberg, §3 |
| Chemins locaux | $A^2 + \epsilon A^3$ | Zhou et al., Eq. 13 |
| L3 | $\sum_{U,V} a_{XU}a_{UV}a_{VY}/\sqrt{k_U k_V}$ | Kovács et al., Eq. 1 |

*Pourquoi L3 en biparti* : (1) Daminelli et al. — les indices à fermeture triangulaire ne peuvent pas fonctionner en biparti ; la structure locale pertinente est la fermeture **quadrangulaire**, qui referme le plus court chemin entre deux nœuds de classes distinctes ; le nombre de liens de communauté locale équivaut au nombre de chemins de longueur 3. (2) Kovács et al. — quand les liens unissent des nœuds complémentaires et non semblables, il faut relier un nœud aux nœuds semblables à ses partenaires, soit $A^3$, avec normalisation par les degrés des deux nœuds intermédiaires pour neutraliser les hubs. (3) *Remarque personnelle* : dans un graphe biparti, tout chemin utilisateur–film est de longueur impaire, donc aucun de longueur 2. Détails : [fiche 8](#f8).

**Q8 — FastRP.** $N = (\alpha_1\tilde A + \dots + \alpha_k\tilde A^k)\cdot R$, avec $A = D^{-1}S$, $\tilde A^k = A^k\cdot diag((d_j/2m)^\beta)$ et $R$ une projection aléatoire très creuse à valeurs $\pm\sqrt{s}$ ou 0, $s=\sqrt{m}$ (Eq. 6, §3.3, Algorithme 1). *Dimension* $d$ : précision de l'approximation, coût linéaire ; *poids d'itération* $\alpha_i$ : nombre de sauts pris en compte et importance de chacun ; *force de normalisation* $\beta$ : négative, elle atténue les nœuds de fort degré. *Annonces* : plus de 4 000 fois plus rapide que DeepWalk (136 s contre 6,9 jours sur 200 000 nœuds) pour un Macro-F1 comparable ou supérieur en **classification de nœuds** (Tables 2 et 4) ; complexité $O((n+m)\cdot k\cdot d)$. Pas d'expérience de prédiction de liens. Détails : [fiche 9](#f9).

**Q9 — Borile et al.** *Métriques* : sensibilité et spécificité contre une vérité terrain synthétique ; courbes d'**insertion** et de **suppression** d'arêtes ou d'attributs triés par importance, comparées à une courbe aléatoire, résumées par un score d'aire dans $[-1,1]$ (Eq. 3–4), présenté comme une synthèse de la fidélité et de la parcimonie. *Constats* : Integrated Gradients est le meilleur partout ; LRP est le plus souvent proche du hasard ; GNNExplainer dépend de ses hyper-paramètres ; **le décodeur compte** — avec une similarité cosinus la qualité des explications s'effondre (scores proches de zéro, solutions dégénérées), alors qu'elle est bonne avec un produit scalaire (Fig. 5) ; **l'encodeur compte** — à précision comparable, VGAE n'exploite presque pas les arêtes, GIN si (Fig. 8). Détails : [fiche 10](#f10).

**Q10 — Facteurs humains.** *Miller* : une bonne explication est contrastive, sélectionnée (une ou deux causes) et sociale ; les probabilités convainquent moins que les causes (§1.2) ; toutes choses égales par ailleurs, on préfère l'explication qui cite moins de causes (§4.5.1). *Doshi-Velez & Kim* : évaluation *application-grounded* (vrais utilisateurs, vraie tâche), *human-grounded* (vrais humains, tâche simplifiée : choix forcé, simulation directe, simulation contrefactuelle), *functionally-grounded* (substitut formel, sans humains) (§3). *Taille de l'explication et compréhension, pour des explications par chemins* : **aucune expérience contrôlée faisant varier la longueur ou le nombre de chemins et mesurant la compréhension n'a été trouvée dans les travaux lus.** Les éléments disponibles sont indirects :
- préférences déclarées — 78,67 % de 30 participants préfèrent un sous-graphe résumé (6 arêtes dans l'exemple) à la liste des chemins d'origine (13 arêtes), et notent la compréhensibilité $1/\lvert E_S\rvert$ comme la métrique la plus utile, 4,52/5 (Pla Karidi & Pitoura, §VI) ; 78,79 % de 340 évaluations préfèrent des chemins connectés à des arêtes éparses de même budget (PaGE-Link, §7) ; écarts faibles chez Power-Link (64,7 % contre 55,0 à 58,7 %, choix multiples) ;
- taille et utilité perçue — chez PRINCE, l'utilité notée ne baisse pas quand l'explication passe de 1 à 3 actions (1,87 ; 1,88 ; 2,21 sur 3, mais 154, 28 et 18 cas seulement, Table 5) ;
- compréhension mesurée, mais pour des faits — 84,9 % de bonnes réponses sur l'effet d'explications de 1 à 4 faits (Kelpie, §5.7) ;
- hypothèses non testées — longueur 3 « based on the assumption that shorter paths are more reliable for users to interpret » (PGPR, §4.2) ; « longer paths may be less meaningful to the users » (Power-Link, §7.2) ;
- hors chemins — sur des ensembles de règles, allonger l'explication augmente le temps de réponse (de l'ordre de 10 s) sans effet significatif sur l'exactitude (Lage et al., §4) ; l'empan de mémoire immédiate est d'environ sept *chunks* (G. A. Miller), ordre de grandeur que Rudin reprend (« 7±2 cognitive entities »).

---

<a id="f14"></a>

## 14. Éléments non vérifiés

Tout ce qui suit est signalé par `(non verifie)` dans les fiches, n'a pu être confirmé que partiellement, ou appelle une réserve.

1. **PaGE-Link** : tailles des graphes AugCitation et UserItemAttr (absentes de l'article ; les fichiers de données du dépôt n'ont pas été ouverts).
2. **Borile et al.** : référence des actes de xAI 2023 (volume, pages, DOI) ; seule la mention du commentaire arXiv a été vue.
3. **eXpath** : acceptation à PVLDB ; **LinkLogic** : venue de publication.
4. **Lage et al.** : correspondance entre arXiv:1902.00006 et l'article HCOMP 2019 « Human Evaluation of Models Built for Interpretability » des mêmes auteurs (DOI 10.1609/hcomp.v7i1.5280, trouvé par Crossref).
5. **Versions lues différentes de la version publiée** : Adamic & Adar (préimpression HP Labs), Liben-Nowell & Kleinberg (préimpression de 2004), Guo et al. (arXiv v1 et non l'article TKDE), Pla Karidi & Pitoura (version étendue arXiv). Les numéros de sections, de figures et de tables peuvent différer dans les versions publiées.
6. **GNNShap** : présence d'une valeur absolue dans les formules de fidélité (Eq. 7–8).
7. **Kelpie** : temps d'extraction lus approximativement sur l'axe de la Figure 5 ; interversion supposée des lignes FB15k-237 et WN18 de la Table 1 (constatée sur le texte extrait seulement) ; le README du dépôt (166 782 octets) n'a été lu que partiellement (environnement logiciel, contenu du dépôt).
8. **Balloccu et al. (KBS)** : cible du lien abrégé `tinyurl.com/bdbfzr4n` ; l'article KBS a été lu par extraits ciblés et ses tableaux de résultats ne sont pas repris dans la fiche.
9. **Kovács et al., Daminelli et al.** : existence et état d'un dépôt de code.
10. **Neo4j GDS** : les noms `gds.linkprediction.*` et `gds.fastRP.*` sont ceux de la documentation courante (2026.10) ; ils n'ont pas été testés sur l'instance du projet.
11. **Sources secondaires** : tout travail cité dans une fiche sans y avoir sa propre fiche n'est connu que par l'article qui le cite. Exemples : Herlocker et al. (2000), Vig et al. (2009), Peake & Wang (2018), Abdollahi & Nasraoui (2017) par Zhang & Chen ; les méthodes recensées dans les deux surveys (RippleNet, KGAT, RuleRec, TriRank…) ; P³ et RP³$_\beta$ par FastRP (§5) ; l'indice P3 de Kunegis par Daminelli et al. ; Read & Marcus-Newhall, Lombrozo et Hilton par T. Miller ; Petsiuk et al. par Borile et al. ; Cowan (2010) par la bibliographie de Rudin ; l'algorithme de Yen par la documentation NetworkX ; les références DP et Criage par Kelpie et eXpath ; GraphSVX par GNNShap ; UCPR, PLM et PEARLM par Balloccu et al. (ECIR 2023) et Pla Karidi & Pitoura.
12. **Aucun code n'a été exécuté** : les informations sur les dépôts viennent des métadonnées GitHub et de la lecture de fichiers, pas d'une reproduction.
13. **Travaux repérés par l'API arXiv mais non lus** (titres vérifiés dans l'API ; contenu non lu, sauf mention) : « GRainsaCK: a Comprehensive Software Library for Benchmarking Explanations of Link Prediction Tasks on Knowledge Graphs » (arXiv:2508.08815, résumé lu) ; « Self-Explainable Graph Neural Networks for Link Prediction » (arXiv:2305.12578) ; « Explaining Link Predictions in Knowledge Graph Embedding Models with Influential Examples » (arXiv:2212.02651) ; « xLP: Explainable Link Prediction for Master Data Management » (arXiv:2403.09806) ; « A Survey on Explainability of Graph Neural Networks » (arXiv:2306.01958) ; « Visualization for Recommendation Explainability: A Survey and New Perspectives » (arXiv:2305.11755) ; « Whom do Explanations Serve? A Systematic Literature Survey of User Characteristics in Explainable Recommender Systems Evaluation » (arXiv:2412.14193) ; « Display Content, Display Methods and Evaluation Methods of the HCI in Explainable Recommender Systems: A Survey » (arXiv:2505.09065). **Aucun survey consacré spécifiquement aux recommandeurs GNN explicables n'a été trouvé** par ces recherches par titre ; ce candidat de la demande reste donc sans fiche.
14. **Incohérences internes des articles, reproduites telles quelles dans les fiches** : PGPR annonce 7 types de relations mais sa Table 1 en liste 8 ; Kelpie parle de 36 prédictions dans le texte et de « 40 predictions » pour la figure de l'étude utilisateur ; Balloccu et al. écrivent que 63,3 % des répondants s'intéressent à la popularité de l'entité partagée alors que 40 % + 24,3 % = 64,3 %, et annoncent « two » modèles de factorisation en en citant trois (FM, NFM, BPR) ; l'Algorithme 1 de FastRP écrit « for i = 2 to n » là où le texte itère jusqu'à $k$ ; PaGE-Link écrit « maximum length $l_{max}$ » dans le Problème 4.2 et « shorter than […] $l_{max}$ » au §6.1.

---

<a id="f15"></a>

## 15. Synthèse

### (a) Tableau comparatif des approches d'explication pour la prédiction de liens et la recommandation

| Approche (fiche) | Unité d'explication | Factuelle ou contrefactuelle | Agnostique au modèle ? | Comment la qualité est évaluée | Coût |
|---|---|---|---|---|---|
| Voisinage du filtrage collaboratif (5) | utilisateurs voisins ou objets déjà aimés | factuelle | non (liée au filtrage collaboratif) | études utilisateur, tests en ligne | sous-produit du calcul des voisins (appréciation personnelle) |
| Heuristiques locales : CN, AA, RA, L3 (8) | voisins communs ou chemins de longueur 2–3 pondérés par les degrés | factuelle (le score est la somme des contributions) | sans objet : le prédicteur est sa propre explication | aucune évaluation d'explication ; seulement AUC, précision, AUPR de la prédiction | calcul local |
| GNNExplainer / PGExplainer adaptés aux liens (1, 10, 11a) | ensemble d'arêtes (masque appris) | factuelle (sous-graphe suffisant) | tout GNN (masque appliqué au passage de messages) | AUC du masque contre vérité terrain (PaGE-Link) ; $F^+$, $F^-$ (Power-Link) ; score d'aire d'insertion/suppression (Borile et al., GNNExplainer seul) | $O(\lvert\mathcal{E}_c\rvert T)$ par lien (GNNExplainer) ; $O(\lvert\mathcal{E}\rvert T)$ d'entraînement puis $O(\lvert\mathcal{E}_c\rvert)$ par lien (PGExplainer), d'après la Table 3 de PaGE-Link |
| IG, Deconvolution, LRP (10) | scores signés d'arêtes et d'attributs | factuelle (attribution) | non (accès aux gradients ou aux poids) | sensibilité/spécificité ; score d'aire insertion/suppression | non chiffré dans l'article |
| GNNShap (11d) | arêtes (valeurs de Shapley) | factuelle (attribution additive) | tout GNN ; évalué en classification de nœuds seulement | Fidelity+ / Fidelity− | 10 000 à 50 000 coalitions échantillonnées, GPU |
| PaGE-Link (1) | chemins $s$–$t$ courts, sans hubs | factuelle | GNN hétérogènes | AUC du masque et *hit rate* contre vérité terrain construite ; choix unique entre trois explications par des évaluateurs humains (78,79 %) | $O(\lvert\mathcal{E}_c\rvert + \lvert\mathcal{E}^k_c\rvert T)$ ; 7,99 s par lien mesurées par Power-Link |
| Power-Link (11a) | chemins de longueur ≤ 3 | factuelle | GNN de complétion de graphes de connaissances | $F^+$, $F^-$, parcimonie, $H\Delta R$ ; évaluation humaine | 2,369 s par lien |
| Kelpie (2) | 1 à 4 faits d'entraînement de l'entité source | les deux : nécessaire (retrait) et suffisante (ajout) | oui pour les modèles à plongements (un module dépend du modèle) | $\Delta H@1$, $\Delta MRR$ après réentraînement ; minimalité ; étude utilisateur | secondes à minutes ; dizaines à centaines de post-entraînements |
| eXpath (11b) | faits critiques + règles et chemins de relations qui les justifient | contrefactuelle (retrait de faits), justifiée par des règles | modèles à plongements (pertinence locale calculée par entités *mimic*, comme Kelpie) | $\delta H@1$, $\delta MRR$ après réentraînement | −61,4 % de temps par rapport à la meilleure méthode existante (résumé) |
| LinkLogic (11c) | chemins à 1–2 sauts avec coefficient | factuelle (modèle de substitution local) | oui pour les modèles à plongements (utilise leur fonction de score) | fidélité $R^2$, sélectivité, NDCG contre jeu de référence | moins de 10 s par requête |
| Recommandeurs à méta-chemins et à règles (4) | méta-chemin de référence, ou règle avec son poids | factuelle, intrinsèque | non (modèle dédié) | non traité dans le survey lu (explicabilité tenue pour acquise) | non chiffré ; méta-chemins à choisir à la main (Guo et al., §4.2) |
| PGPR, CAFE (3) | un chemin ≤ 3 par recommandation ; motifs relationnels (CAFE) | factuelle, intrinsèque (trace du raisonnement) | non (modèle dédié) | **aucune** dans les articles d'origine ; ensuite FID, LIR, SEP, PTD (7) | apprentissage par renforcement ou par imitation ; 27 s (CAFE) contre 287 s (PGPR) pour 1 000 utilisateurs |
| Ré-ordonnancement par qualité de chemin (7) | chemin choisi et son type | factuelle | tout modèle qui produit des chemins | LIR, SEP, ETD/PTD ; questionnaire (104 personnes) | $O(k\cdot n\log n)$ (*soft*) ou $O(m\log m)$ (*weighted*), après précalcul |
| PRINCE (6) | actions de l'utilisateur (arêtes sortantes) | contrefactuelle minimale | non (PageRank personnalisé) | taille de l'explication ; étude AMT | $O(\lvert I\rvert\,\lvert A\rvert\log\lvert A\rvert)$ + PPR ; millisecondes si précalcul |
| Résumés de chemins (11e) | sous-graphe (arbre de Steiner) couvrant plusieurs recommandations | factuelle | oui (post-traitement de chemins existants) | sept métriques structurelles ; préférence de 30 participants | $O(\lvert T\rvert(\lvert E\rvert + \lvert V\rvert\log\lvert V\rvert))$ |

### (b) Ce qui reste ouvert

*Lecture transversale du rédacteur ; les faits cités renvoient aux fiches.*

**Évaluer une explication par chemins**

1. Pas de protocole commun : chaque travail a sa mesure — AUC contre une vérité terrain fabriquée (PaGE-Link), $F^+$/$F^-$/$H\Delta R$ (Power-Link), réentraînement (Kelpie, eXpath), $R^2$ (LinkLogic) — ou aucune (PGPR, CAFE).
2. Vérité terrain circulaire : bâtie sur le même a priori que l'explicateur (chemins courts, faible degré), elle ne mesure pas la fidélité au modèle.
3. Fidélité d'un chemin mal définie : retirer un chemin entier perturbe trop le graphe (eXpath, §1) et une arête sert à plusieurs chemins ; les tests par retrait ou insertion sortent le modèle de sa distribution d'entraînement (fichier 01).
4. Résultats liés au modèle expliqué : décodeur et encodeur changent la qualité des explications à précision comparable (Borile et al.).
5. Stabilité presque jamais mesurée : seule la cohérence de Jaccard de Pla Karidi & Pitoura s'en approche.

**Redondance des chemins dans les graphes denses**

6. Trop de chemins : nombre exponentiel en la longueur (eXpath, §4.1), « usually too many paths » par lien prédit (PaGE-Link, §5.1) ; notés un par un, ils se répètent (LinkLogic, §5.2) et le motif de filtrage collaboratif domine (Balloccu et al., KBS).
7. Remèdes jamais comparés entre eux ni reliés à la fidélité : pénalité de degré, diversité des types, arbre de Steiner, motifs relationnels.

**Lisibilité**

8. Des préférences, pas des mesures de compréhension : petits échantillons, souvent des étudiants ou des chercheurs du domaine ; seule Kelpie teste une compréhension effective, et sur des faits.
9. Effet de la longueur et du nombre de chemins sur la compréhension non établi : « longueur 3 » et « 7 ± 2 » sont des conventions.
10. Objectifs contradictoires : la pénalité de hub s'oppose à la préférence de 40 % des répondants pour une entité populaire (Balloccu et al.) ; passer par d'autres utilisateurs pose un problème de vie privée (PRINCE).
11. Du lien à la liste : expliquer une liste entière reste à peine exploré, et l'optimalité contrefactuelle n'est prouvée que pour le PageRank personnalisé (PRINCE).
