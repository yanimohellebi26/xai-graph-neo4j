# Peut-on expliquer une prédiction à partir d'un graphe ?

[![CI](https://github.com/yanimohellebi26/xai-graph-neo4j/actions/workflows/ci.yml/badge.svg)](https://github.com/yanimohellebi26/xai-graph-neo4j/actions/workflows/ci.yml)

**Démo en ligne : [xai-graph-neo4j.vercel.app](https://xai-graph-neo4j.vercel.app)**. Une visite en
trois étapes montre une vraie prédiction de l'étude, ses chemins, puis ce qui change quand on les retire ;
on explore ensuite librement les quinze prédictions, et le score du modèle transparent est recalculé dans
le navigateur. La démarche et les résultats suivent, sans rien installer.

**Live demo in English: [xai-graph-neo4j.vercel.app/en](https://xai-graph-neo4j.vercel.app/en/)**. A
three-step tour shows a real prediction, its paths, and what changes when they are removed.

Les quinze prédictions de la page sont exportées par `scripts/09_explorateur.py` ; pour l'ouvrir en local :
`python -m http.server -d site`.

> **In English — can a prediction be explained from the graph itself?**
> Link prediction (“will this user like this movie?”) on a Neo4j Property Graph — MovieLens enriched
> with TMDB metadata — with a transparent path-scoring model (in Cypher and Python) and a black box
> (FastRP embeddings + logistic regression). Graph-based explanations (neighbours, paths, path
> bundles, meta-paths, occlusion, counterfactual) are scored on necessity, sufficiency, stability,
> size and cost, on MovieLens and on synthetic graphs of controlled structure. Main findings:
> explanation quality is driven by **redundancy** (the effective number of user–movie paths): for the
> transparent model three paths explain almost everything below 30 effective paths and almost
> nothing above; for the black box, ranking paths with a hub-penalising weight does **no better than
> random**; and a **hybrid rule** (graph structure picks the aggregation level, the model checks it)
> gives explanations about four times smaller than a single fixed meta-path (364 and 240 edges against
> 1,613 and 1,014) for 5 to 6 model calls. It succeeds on every MovieLens test prediction, which is
> expected by construction: it stops on the very criterion used to grade it. Stack: Neo4j 5.26 + Graph Data Science, Cypher, Python (NumPy, SciPy,
> pandas, scikit-learn), pytest, Docker, Google Colab. Full report (in French):
> [rapport/rapport.pdf](rapport/rapport.pdf).

Projet « Sujet 5 » : prédiction de liens sur un Property Graph Neo4j (MovieLens enrichi) et étude
des explications fondées sur la structure du graphe — voisins, chemins, faisceaux de chemins,
méta-chemins, occlusion, contrefactuel — mesurées par nécessité, suffisance, stabilité, taille et coût.

*Yani Mohellebi — projet de bases de données orientées graphes, Université Paris Dauphine – PSL.*

- **Rapport** : [rapport/rapport.pdf](rapport/rapport.pdf) (sources LaTeX dans `rapport/`).
- **Notebook Colab autonome** : [notebooks/XAI_Graph_Colab.ipynb](notebooks/XAI_Graph_Colab.ipynb)
  (installe Neo4j + GDS, recrée le code, exécute toute la chaîne à échelle réduite).
  Son exécution sur Google Colab (8 cœurs, option « High-RAM », 27 minutes, avec toutes les sorties)
  est conservée dans
  [notebooks/XAI_Graph_Colab_execute.ipynb](notebooks/XAI_Graph_Colab_execute.ipynb) ; son résumé
  chiffré, extrait par `tools/extract_colab_summary.py`, est dans `results/colab/resume_colab.json`.
  Les tables exportées de Neo4j y ont la même empreinte que dans l'exécution locale.
- **État de l'art** : fiches de lecture dans [docs/etat_de_l_art/](docs/etat_de_l_art).
- **Résultats bruts, tableaux, figures** : [results/](results).

![Exemple d'explication par chemins : pourquoi recommander « Two Weeks Notice » à l'utilisateur 11](results/figures/exemple_explication_peu_redondante.png)

*Une explication produite par le projet pour le modèle transparent : les trois chemins de plus fort
poids (sur 12) entre l'utilisateur et le film recommandé, via des films qu'il a aimés puis un acteur
ou un réalisateur commun. La prédiction est peu redondante (`N_eff` = 1,4) et ces trois chemins
suffisent : leur nécessité vaut 0,996. Pour « American Beauty » recommandé à l'utilisateur 26
(1 122 chemins, `N_eff` ≈ 355), les trois meilleurs chemins n'ont plus qu'une nécessité de 0,10
(`results/exemples.json`).*

## Les huit étapes du sujet et où les trouver

| Étape | Contenu | Fichiers |
|---|---|---|
| 1. Problème de prédiction | « l'utilisateur aimera-t-il ce film ? » ; un instant de prédiction par utilisateur, une fenêtre d'observation des cibles par période (apprentissage, validation, test) | `cypher/02_protocole_temporel.cypher`, `src/xaigraph/protocol.py` |
| 2. Property Graph | schéma, contraintes, index, instantané `G(t)`, contrôles de fuite temporelle ; les statistiques du planificateur sont rafraîchies après la création des relations dérivées (`db.prepareForReplanning`) | `cypher/01_schema.cypher`, `cypher/02_protocole_temporel.cypher`, `cypher/03_statistiques.cypher` |
| 3. Prédiction | modèle transparent (score de chemins, en Cypher et en Python) et boîte noire (FastRP + régression logistique) | `cypher/04_prediction_transparente.cypher`, `src/xaigraph/predictors.py` |
| 4. Explication | sept stratégies, requêtes Cypher d'explication, interventions par transaction annulée | `cypher/05_explications.cypher`, `src/xaigraph/explainers.py`, `src/xaigraph/cypher_xai.py` |
| 5. Qualité | nécessité, suffisance, fidélité robuste, stabilité, lisibilité, coût | `src/xaigraph/metrics.py` |
| 6. Expérimentation | protocole sur MovieLens | `src/xaigraph/experiments.py`, `scripts/03_explications.py` |
| 7. Structure | graphes synthétiques, MovieLens sous-échantillonné ou bruité | `src/xaigraph/synthetic.py`, `src/xaigraph/structure.py`, `scripts/04_structure.py` |
| 8. Règle | choix adaptatif du niveau d'agrégation de l'explication ; les 399 prédictions de chaque modèle sont évaluées en mémoire sur l'export du graphe ; la règle a été rejouée dans Neo4j, par transactions annulées, sur 20 prédictions du modèle transparent (20 choix identiques), jamais pour la boîte noire | `src/xaigraph/adaptive.py`, `src/xaigraph/cypher_xai.py`, `scripts/08_regle_neo4j.py` |

![Schéma du Property Graph : User, Movie, Genre, Person, Protocol et la relation dérivée LIKES](results/figures/schema_property_graph.png)

## Principaux résultats

- La qualité d'une explication par chemins dépend d'abord de la **redondance** (nombre effectif de
  chemins `N_eff` entre l'utilisateur et le film) : pour le modèle transparent, trois chemins
  expliquent presque tout quand `N_eff < 30`, presque rien au-delà.
- Pour la boîte noire, **aucun avantage** du classement des chemins par un poids pénalisant les hubs
  **sur un tirage au hasard** n'est mesuré : pour les deux modèles étudiés, l'heuristique
  structurelle n'est fidèle qu'à celui qui calcule comme elle.
- **Faisceaux contre hasard, à nombre d'arêtes égal** (tableau ci-dessous) : leur nécessité tient surtout
  à leur taille. Des chemins tirés au hasard font presque aussi souvent sortir le film du top 10, et pour
  la boîte noire ils emportent même une plus grande part de l'effet (0,39 contre 0,28). Ce que les
  faisceaux apportent, c'est la suffisance : gardés seuls, ils maintiennent la recommandation bien plus
  souvent. En **retrait strict** (seules les arêtes propres aux chemins cités sont retirées), trois
  faisceaux ne font plus basculer que 26 % (transparent) et 3 % (boîte noire) des recommandations.
- La suffisance mesurée classiquement est en partie un artefact (décalage de distribution) ; des
  relations aléatoires ajoutées au graphe se glissent dans les explications sans que les mesures de
  fidélité le signalent.
- Une **règle hybride** (la structure choisit le niveau d'agrégation, le modèle vérifie) donne des
  explications bien plus petites qu'un méta-chemin fixe : 364 et 240 arêtes en moyenne (transparent,
  boîte noire) contre 1 613 et 1 014. Elle demande 5 à 6 appels au modèle, contre 13 à 16 pour la règle
  entièrement guidée par le modèle. Sa réussite de 100 % sur MovieLens (critère décisionnel) est
  **attendue par construction** : elle s'arrête sur le critère qui sert à la noter, et l'échelle finit
  par des méta-chemins qui réussissent presque toujours. L'oracle est à 100 %, un méta-chemin fixe à
  98,2 % et 100 %. Sur les graphes synthétiques, elle réussit dans 100 % et 98,7 % des cas et manque,
  pour la boîte noire, 2 prédictions de plus que l'oracle (140 contre 138).
- Ces constats se retrouvent quand on réapprend les prédicteurs avec cinq graines différentes.

![Nécessité et suffisance des explications selon la redondance N_eff, pour les trois prédicteurs](results/figures/redondance_movielens.png)

*Nécessité (en haut) et suffisance (en bas) des explications sur les utilisateurs de test de
MovieLens, selon le nombre effectif de chemins `N_eff` entre l'utilisateur et le film.*

### Qualité des prédicteurs

| Mesure | Popularité | Transparent | Écart à la popularité | Boîte noire | Écart à la popularité |
|---|--:|--:|--:|--:|--:|
| AUC, moyenne par utilisateur | 0,815 | 0,896 | +0,081 [0,068 ; 0,095] | 0,886 | +0,071 [0,056 ; 0,086] |
| Hit@10 | 0,256 | 0,323 | +0,068 [0,000 ; 0,135] | 0,346 | +0,090 [−0,015 ; 0,195] |
| NDCG@10 | 0,052 | 0,060 | +0,008 [−0,014 ; 0,026] | 0,083 | +0,032 [0,000 ; 0,064] |
| MRR | 0,108 | 0,134 | +0,026 [−0,006 ; 0,058] | 0,189 | +0,081 [0,021 ; 0,145] |

133 utilisateurs de test ; entre crochets, l'intervalle de confiance à 95 % de l'écart, apparié par
utilisateur. L'AUC oppose les films aimés à 100 films non notés tirés au hasard (calculée sur toutes les
paires réunies, elle vaut 0,779, 0,866 et 0,841) ; les autres mesures classent tous les films candidats.
En AUC, les deux modèles dépassent nettement la popularité. En tête de classement, l'avance du modèle
transparent n'est **pas établie** ; celle de la boîte noire est nette sur le MRR, à la limite sur le
NDCG@10 et non établie sur le Hit@10. Source : `results/tables/predicteurs_intervalles.csv`
(`scripts/05_complements.py classement`).

**Peu de films différents** : les 399 prédictions expliquées ne portent que sur 88 films (transparent) et
52 (boîte noire), et les cinq plus fréquents en couvrent 47 % dans les deux cas.

### Trois faisceaux contre le hasard

Sur les 399 prédictions de test de chaque modèle, cinq tirages par prédiction ; entre crochets,
l'intervalle de confiance à 95 % (utilisateurs rééchantillonnés).

| Modèle | Explication | Arêtes | Bascule (retirée) | Maintien (gardée seule) | Les deux | Bascule stricte |
|---|---|--:|--:|--:|--:|--:|
| Transparent | 3 faisceaux choisis | 312 | 99 % [97 ; 100] | 89 % [84 ; 93] | **88 %** [83 ; 93] | 26 % [20 ; 33] |
| | 3 faisceaux au hasard | 148 | 57 % [53 ; 62] | 46 % [41 ; 51] | 37 % [32 ; 42] | 7 % [4 ; 10] |
| | chemins au hasard, même taille | 312 | 91 % [88 ; 93] | 12 % [8 ; 16] | 12 % [8 ; 16] | 10 % [7 ; 14] |
| Boîte noire | 3 faisceaux choisis | 163 | 97 % [94 ; 99] | 70 % [64 ; 75] | **69 %** [63 ; 74] | 3 % [1 ; 5] |
| | 3 faisceaux au hasard | 99 | 69 % [65 ; 73] | 32 % [28 ; 37] | 30 % [25 ; 34] | 2 % [0 ; 3] |
| | chemins au hasard, même taille | 163 | 88 % [85 ; 91] | 15 % [11 ; 20] | 15 % [10 ; 20] | 3 % [1 ; 6] |

Source : `results/tables/temoins_faisceaux.csv` (`scripts/05_complements.py temoins`). Avec la bascule
stricte, la règle hybride présentée plus haut réussit encore dans 100 % des cas pour le modèle
transparent, mais avec 1 367 arêtes, et dans 88,5 % avec 978 arêtes pour la boîte noire
(`results/tables/regles_movielens_decision_stricte.csv`).

Les chiffres, tableaux et figures sont dans le rapport ; `results/resume.json` en est la source.
`tools/make_report_tables.py` produit tous les nombres cités et signale les affirmations du texte
que de nouveaux résultats contrediraient.

## Tests

Les tests unitaires n'ont besoin ni de Neo4j ni des données : chaque calcul vectorisé (instantanés,
chemins, prédicteurs, explicateurs, métriques) est comparé à une référence « force brute » sur un
petit graphe aléatoire.

```bash
pip install -r requirements.txt
python -m pytest tests -q          # 38 tests, quelques secondes (Node pour ceux de la page web)
```

L'intégration continue ([.github/workflows/ci.yml](.github/workflows/ci.yml)) rejoue à chaque push
sur `main` et à chaque pull request : le lint (`ruff check .`, règles dans `ruff.toml`), ces tests, et
la vérification que les notebooks Colab correspondent exactement au code du dépôt
(`python tools/build_notebook.py probe`, `python tools/build_notebook.py main`, puis aucun écart).

## Reproduire en local

Prérequis : Docker (pour Neo4j) et Python 3.12.

Sous Linux ou macOS :

```bash
# 1. Environnement Python
uv venv .venv --python 3.12                  # ou : python -m venv .venv
uv pip install --python .venv/bin/python -r requirements.txt

# 2. Neo4j 5.26 + GDS, jeu "Recommendations"
cp .env.example .env                        # puis choisir un mot de passe dans .env
# télécharger le dump (non fourni dans ce dépôt) :
mkdir -p data
curl -L -o data/recommendations-5.26.dump https://raw.githubusercontent.com/neo4j-graph-examples/recommendations/main/data/recommendations-5.26.dump
docker compose --profile init run --rm neo4j-load
docker compose up -d neo4j                    # Neo4j Browser : http://127.0.0.1:17474

# 3. Chaîne complète
.venv/bin/python scripts/01_graphe.py              # schéma, protocole temporel, export (+ empreinte des tables)
.venv/bin/python -m pytest tests -q                # tests unitaires
.venv/bin/python scripts/02_predicteurs.py         # étape 3 (grille d'hyperparamètres)
.venv/bin/python scripts/03_explications.py        # étapes 4 à 6, utilisateurs de test
.venv/bin/python scripts/03_explications.py --split valid --light
.venv/bin/python scripts/04_structure.py synthetic # étape 7 (graphes synthétiques)
.venv/bin/python scripts/04_structure.py movielens # étape 7 (variantes de MovieLens)
.venv/bin/python scripts/05_complements.py importance
.venv/bin/python scripts/05_complements.py portee
.venv/bin/python scripts/05_complements.py bruit
.venv/bin/python scripts/05_complements.py graines   # robustesse aux tirages aléatoires
.venv/bin/python scripts/05_complements.py temoins   # faisceaux contre hasard, à taille égale
.venv/bin/python scripts/05_complements.py classement  # tête de classement contre popularité
.venv/bin/python scripts/06_verification_neo4j.py  # Cypher / GDS contre Python
.venv/bin/python scripts/07_analyse.py             # tableaux, figures, results/resume.json
.venv/bin/python scripts/08_regle_neo4j.py         # étape 8 : la règle vérifiée dans Neo4j
.venv/bin/python scripts/09_explorateur.py         # prédictions de la page web (site/explorateur.json)

# 4. Rapport (tous les nombres et tableaux viennent de results/)
.venv/bin/python tools/make_report_tables.py
(cd rapport && tectonic rapport.tex)                        # ou pdflatex + bibtex
```

<details>
<summary>Les mêmes étapes sous Windows (PowerShell)</summary>

```powershell
# 1. Environnement Python
uv venv .venv --python 3.12                  # ou : python -m venv .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt

# 2. Neo4j 5.26 + GDS, jeu "Recommendations"
copy .env.example .env                        # puis choisir un mot de passe dans .env
# télécharger le dump (non fourni dans ce dépôt) :
mkdir -Force data
curl.exe -L -o data\recommendations-5.26.dump https://raw.githubusercontent.com/neo4j-graph-examples/recommendations/main/data/recommendations-5.26.dump
docker compose --profile init run --rm neo4j-load
docker compose up -d neo4j                    # Neo4j Browser : http://127.0.0.1:17474

# 3. Chaîne complète
.venv\Scripts\python.exe scripts\01_graphe.py              # schéma, protocole temporel, export (+ empreinte des tables)
.venv\Scripts\python.exe -m pytest tests -q                # tests unitaires
.venv\Scripts\python.exe scripts\02_predicteurs.py         # étape 3 (grille d'hyperparamètres)
.venv\Scripts\python.exe scripts\03_explications.py        # étapes 4 à 6, utilisateurs de test
.venv\Scripts\python.exe scripts\03_explications.py --split valid --light
.venv\Scripts\python.exe scripts\04_structure.py synthetic # étape 7 (graphes synthétiques)
.venv\Scripts\python.exe scripts\04_structure.py movielens # étape 7 (variantes de MovieLens)
.venv\Scripts\python.exe scripts\05_complements.py importance
.venv\Scripts\python.exe scripts\05_complements.py portee
.venv\Scripts\python.exe scripts\05_complements.py bruit
.venv\Scripts\python.exe scripts\05_complements.py graines   # robustesse aux tirages aléatoires
.venv\Scripts\python.exe scripts\05_complements.py temoins   # faisceaux contre hasard, à taille égale
.venv\Scripts\python.exe scripts\05_complements.py classement  # tête de classement contre popularité
.venv\Scripts\python.exe scripts\06_verification_neo4j.py  # Cypher / GDS contre Python
.venv\Scripts\python.exe scripts\07_analyse.py             # tableaux, figures, results\resume.json
.venv\Scripts\python.exe scripts\08_regle_neo4j.py         # étape 8 : la règle vérifiée dans Neo4j
.venv\Scripts\python.exe scripts\09_explorateur.py         # prédictions de la page web (site\explorateur.json)

# 4. Rapport (tous les nombres et tableaux viennent de results\)
.venv\Scripts\python.exe tools\make_report_tables.py
cd rapport ; tectonic rapport.tex                           # ou pdflatex + bibtex
```

</details>

Le nombre de processus se règle avec l'option `--jobs` ou la variable `XAIGRAPH_JOBS`.
Durée indicative du tout avec 12 processus : environ 2 h.

Pour arrêter Neo4j : `docker compose down` (ajouter `-v` pour supprimer aussi les données).

## Reproduire sur Google Colab

Ouvrir `notebooks/XAI_Graph_Colab.ipynb` dans Colab puis *Exécuter tout*. Le notebook n'a besoin
d'aucun fichier externe : il installe Java, Neo4j Community 5.26 et le plugin GDS dans la machine
Colab, charge le jeu « Recommendations », recrée le paquet `xaigraph`, lance les tests unitaires
puis les étapes 1 à 8. Le profil `reduit` (par défaut : 40 utilisateurs de test, grilles réduites)
a demandé 27 minutes sur une machine Colab à 8 cœurs (option « High-RAM », sans GPU) ; il n'a pas
été chronométré sur la machine à 2 cœurs proposée par défaut, où il sera nettement plus long. Le
profil `complet` reprend le protocole du rapport ; il n'a pas été exécuté dans le notebook : les
résultats complets viennent de la chaîne locale ci-dessus.

Pour vérifier qu'une exécution part bien du même graphe, le notebook affiche l'empreinte des tables
exportées de Neo4j (`empreinte_export` dans le résumé final) ; elle doit être égale à celle de
`results/graphe/empreinte_export.csv`. Après avoir téléchargé le notebook exécuté depuis Colab :

```bash
.venv/bin/python tools/extract_colab_summary.py notebooks/XAI_Graph_Colab_execute.ipynb <URL du notebook>
.venv/bin/python tools/make_report_tables.py     # met à jour le tableau de l'annexe A
```

(sous Windows, remplacer `.venv/bin/python` par `.venv\Scripts\python.exe`)

Le notebook est généré par `tools/build_notebook.py main`.

### Sans Colab : les notebooks dans un conteneur Docker

Les deux notebooks s'exécutent aussi hors de Colab, dans un conteneur jetable (Python 3.12 et
Java 17, image d'environ 1 Go) où ils installent eux-mêmes Neo4j et GDS comme sur Colab ; aucun
autre prérequis que Docker :

```bash
docker compose --profile notebook build notebook
# test d'infrastructure (Neo4j + GDS, chargement du jeu, FastRP) : moins d'une minute
docker compose --profile notebook run --rm notebook \
  python tools/execute_notebook.py notebooks/00_test_infrastructure_colab.ipynb sortie/00_test_execute.ipynb
# chaîne complète, étapes 1 à 8, profil réduit
docker compose --profile notebook run --rm -e XAI_JOBS=4 notebook
```

Le notebook exécuté est écrit dans `data/cache/notebooks/`. Exécution de contrôle du 2026-12-10
(4 processus, conteneur limité à 6 Go) : 29 tests passés, chaîne complète en 19 minutes, empreinte
des tables exportées identique à `results/graphe/empreinte_export.csv`.

## Organisation du dépôt

```
cypher/      scripts et requêtes Cypher (schéma, protocole, statistiques, prédiction, explications, GDS)
src/xaigraph bibliothèque Python (graphe temporel, prédicteurs, explicateurs, métriques, expériences)
scripts/     points d'entrée des étapes
tests/       tests unitaires (références « force brute » sur petits graphes)
notebooks/   notebook Colab autonome + test d'infrastructure
results/     résultats (parquet/CSV), tableaux, figures, résumé chiffré
rapport/     rapport LaTeX et PDF
docs/        fiches de lecture (état de l'art)
tools/       génération du notebook et des tableaux du rapport
```

## Données

Jeu « Recommendations » de Neo4j (<https://github.com/neo4j-graph-examples/recommendations>) :
MovieLens (GroupLens) enrichi de métadonnées TMDB. Les données ne sont pas redistribuées ici
(conditions de MovieLens) : le notebook Colab et la commande ci-dessus téléchargent le dump depuis
le dépôt d'origine.

## Licence

Code sous licence Apache-2.0. Les données gardent leur propre licence.
