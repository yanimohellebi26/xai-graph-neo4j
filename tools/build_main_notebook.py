"""Construit le notebook principal (autonome) : notebooks/XAI_Graph_Colab.ipynb."""
from __future__ import annotations

from pathlib import Path

from build_notebook import ROOT, WORKDIR, code, md, save, writefile

SRC_FILES = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "src" / "xaigraph").glob("*.py"))
CYPHER_FILES = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "cypher").glob("*.cypher"))


def build_main() -> Path:
    cells = [
        md("""
# Peut-on expliquer une prédiction à partir d'un graphe ?

**Sujet 5 — Property Graph Neo4j, prédiction de liens et explications fondées sur la structure du graphe.**

Ce notebook exécute toute la chaîne du projet, à échelle réduite pour tenir sur une machine Colab :

| Étape du sujet | Section |
|---|---|
| 1. Problème de prédiction, données, découpage | 2 |
| 2. Property Graph dans Neo4j, information disponible à l'instant de prédiction | 2 |
| 3. Méthodes de prédiction (transparente et boîte noire) et leur qualité | 3 |
| 4. Méthodes d'explication (voisins, chemins, faisceaux, méta-chemins, occlusion, contrefactuel) | 4 et 6 |
| 5. Qualité d'une explication (fidélité, compacité, stabilité, lisibilité, coût) | 6 |
| 6. Première expérimentation sur MovieLens | 6 |
| 7. Variation de la structure du graphe | 7 |
| 8. Règle adaptative de construction d'une explication | 8 et 9 |

Le code du projet (paquet `xaigraph`, scripts Cypher, tests) est recréé par les cellules de la section 1 :
le notebook n'a besoin d'aucun fichier externe. Les résultats complets (toutes les instances, toutes les
variantes) sont ceux du rapport ; le paramètre `PROFIL` ci-dessous choisit entre l'échelle réduite et le
protocole complet.
"""),
        md("## 0. Paramètres d'exécution"),
        code("""
import os, time
T0 = time.time()
N_JOBS = int(os.environ.get("XAI_JOBS", os.cpu_count() or 2))

# PROFIL = "reduit" : 40 utilisateurs de test, grilles réduites (une demi-heure environ sur une machine
#                     Colab à 8 coeurs, option High-RAM ; nettement plus sur la machine à 2 coeurs par défaut).
# PROFIL = "complet" : protocole du rapport. Ce profil n'a pas été exécuté dans le notebook : les mêmes
#                      étapes, lancées par les scripts du projet, ont demandé environ 2 h sur 12 coeurs.
PROFIL = os.environ.get("XAI_PROFIL", "reduit")
REDUIT = PROFIL == "reduit"
MAX_USERS = int(os.environ.get("XAI_MAX_USERS", 40)) if REDUIT else None   # utilisateurs de test expliqués par modèle
MODELES = ("chemins", "fastrp") if REDUIT else ("chemins", "fastrp", "fastrp_het")
ETUDE_PORTEE = not REDUIT                    # réentraînements supplémentaires de la boîte noire
print(f"coeurs : {N_JOBS} | profil : {PROFIL} | utilisateurs : {MAX_USERS} | modèles expliqués : {MODELES}")
"""),
        md("""
## 1. Installation : code du projet, Neo4j 5.26 et Graph Data Science

Les cellules `%%writefile` recréent le paquet Python, les scripts Cypher et les tests.
"""),
        code(f"!mkdir -p {WORKDIR}/src/xaigraph {WORKDIR}/cypher {WORKDIR}/tests {WORKDIR}/results {WORKDIR}/data"),
    ]
    cells += [writefile(f) for f in SRC_FILES]
    cells += [writefile(f) for f in CYPHER_FILES]
    cells.append(writefile("tests/test_core.py"))
    cells += [
        code(f"""
import sys, subprocess
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "neo4j", "pytest"], check=True)
os.environ["XAIGRAPH_ROOT"] = "{WORKDIR}"
os.environ["XAIGRAPH_JOBS"] = str(N_JOBS)
sys.path.insert(0, "{WORKDIR}/src")

import numpy as np, pandas as pd
from IPython.display import Image, display
pd.set_option("display.width", 220); pd.set_option("display.max_columns", 40)

from xaigraph import colab
info = colab.install()      # Java, Neo4j Community, plugin GDS, jeu "Recommendations", démarrage
info
"""),
        code("""
# Tests unitaires du coeur (chemins contre force brute, additivité du modèle transparent, etc.)
r = subprocess.run([sys.executable, "-m", "pytest", "-q", f"{os.environ['XAIGRAPH_ROOT']}/tests/test_core.py"],
                   capture_output=True, text=True)
print(r.stdout[-600:], r.stderr[-300:])
"""),
        md("""
## 2. Étapes 1 et 2 — Problème de prédiction et Property Graph

**Données.** Le jeu « Recommendations » de Neo4j : MovieLens (notes datées) enrichi de TMDB (acteurs, réalisateurs).

**Tâche.** Prédire qu'un utilisateur *aimera* un film (note ≥ 4) : prédiction de liens `(:User)-[:LIKES]->(:Movie)`.

**Information disponible au moment de la prédiction.** Chaque utilisateur `u` a un instant de prédiction
`u.tPred` (80 % de ses notes sont antérieures). Toute prédiction et toute explication pour `u` sont calculées sur
l'instantané `G(tPred)` : relations `LIKES` de date `< tPred`, films déjà présents dans la base. Les utilisateurs
sont répartis chronologiquement en train / validation / test selon `tPred`.
"""),
        code("""
from xaigraph import neo4j_io as nio
from xaigraph.config import PROTOCOL_PARAMS
from xaigraph.protocol import build_dataset

driver = nio.connect()
composants = nio.query(driver, "CALL dbms.components() YIELD name, versions, edition RETURN name, versions, edition")
VERSIONS = {"neo4j": composants[0]["versions"][0], "edition": composants[0]["edition"],
            "gds": nio.query(driver, "RETURN gds.version() AS gds")[0]["gds"]}
print("versions :", VERSIONS)
nio.run_script(driver, "01_schema.cypher")                       # contraintes d'unicité, index
nio.run_script(driver, "02_protocole_temporel.cypher", PROTOCOL_PARAMS)   # tPred, split, LIKES datées
"""),
        code("""
# Statistiques descriptives et contrôles d'absence de fuite temporelle (requêtes Cypher nommées)
stats = nio.load_queries("03_statistiques.cypher")
for name in ("volumes_noeuds", "volumes_relations", "notes", "duree_activite", "split_global_naif",
             "protocole", "cibles_par_periode", "degres", "controle_fuite_historique", "controle_fuite_cibles",
             "controle_fuite_etiquettes", "controle_likes"):
    params = {"likeThreshold": 4.0} if "$likeThreshold" in stats[name] else {}
    print(f"--- {name}"); display(nio.query_df(driver, stats[name], **params))
"""),
        md("""
**Lecture.** `duree_activite` montre que la plupart des utilisateurs notent tous leurs films en moins d'une
journée ; `split_global_naif` montre qu'une coupe temporelle unique ne laisserait qu'une vingtaine
d'utilisateurs testables. D'où le protocole par instant de prédiction. `cibles_par_periode` compte les notes
écartées parce qu'elles sont postérieures à la coupe de la période de leur auteur : ce qui est appris (resp.
sélectionné) ne dépend d'aucune relation de la période de validation (resp. de test). Les quatre contrôles
renvoient 0 violation.

Le script du protocole se termine par `CALL db.prepareForReplanning()`. Sur une base neuve, l'index sur
`LIKES.ts` est créé avant les relations `LIKES` : tant que ses statistiques ne sont pas recalculées, le
planificateur de Neo4j le croit vide et parcourt tout l'index dans chaque sous-requête (la requête `protocole`
passe alors d'une fraction de seconde à plus de dix minutes).
"""),
        code("""
tables = nio.export_tables(driver)          # Property Graph -> tables (cache parquet)
EMPREINTE = nio.fingerprint(tables)         # même empreinte = même graphe, arête pour arête
ds = build_dataset(tables)
g = ds.graph
print(g.describe())
print("empreinte des tables exportées :", EMPREINTE)
print({s: len(ds.split(s)) for s in ("train", "valid", "test")}, "| protocole :", ds.meta)
from xaigraph import plots_extra
display(Image(str(plots_extra.fig_schema())))
"""),
        md("""
## 3. Étape 3 — Deux familles de prédicteurs

* **Transparent** : score de chemins de longueur 3 (`u → film aimé → intermédiaire → film`), chaque chemin pesant
  `1 / (d(film aimé) · d(intermédiaire))` ; un coefficient positif par méta-chemin. Le score est la somme des
  contributions des chemins.
* **Boîte noire** : plongements **FastRP** (comme dans Neo4j GDS) + régression logistique sur le produit de
  Hadamard et la popularité. Les plongements sont recalculés sur le graphe fourni : retirer des arêtes change la prédiction.
"""),
        code("""
from xaigraph import pipeline
res = pipeline.predictor_study(ds, grid=pipeline.quick_grid() if REDUIT else None, n_jobs=N_JOBS)
models = res["models"]
display(res["quality"][res["quality"].split == "test"].round(3))
display(pipeline.training.describe_path_model(models["chemins"]).round(4))
print(res["info"])
"""),
        md("""
## 4. Le prédicteur transparent et ses explications, directement en Cypher

Le même score est calculé par une requête Cypher (propagation saut par saut) et par le code Python ; les
explications (chemins, voisins, méta-chemins) sont des requêtes ; une **intervention** (« et si ces relations
n'existaient pas ? ») est une transaction que l'on annule. La vérification compare tout cela terme à terme.
"""),
        code("""
from xaigraph.verification import verify_cypher, verify_gds
from xaigraph.cypher_xai import CypherExplainer

check = verify_cypher(ds, models["chemins"], driver, n_users=5 if REDUIT else 15)
os.makedirs(f"{os.environ['XAIGRAPH_ROOT']}/results/verification", exist_ok=True)
check.to_csv(f"{os.environ['XAIGRAPH_ROOT']}/results/verification/verification_cypher.csv", index=False)
display(check.drop(columns=["film"]).round(6))
"""),
        code("""
# Exemple d'explications produites par Cypher pour la première recommandation d'un utilisateur de test
cx = CypherExplainer(driver, models["chemins"])
row = check.iloc[0]
t = next(c.t for c in ds.cases if g.node_key[c.user] == row.userId)
print(f"Utilisateur {row.userId} -> « {row.film} » ({row.chemins} chemins)")
display(cx.top_paths(row.userId, row.movieId, t, 3))
display(cx.neighbors(row.userId, row.movieId, t, 3))
display(cx.meta_summary(row.userId, row.movieId, t)[["meta", "chemins", "films", "intermediaires", "phrase"]])
"""),
        md("""
## 5. La boîte noire dans Neo4j GDS

Projection de l'instantané `G(t)` dans GDS, `gds.fastRP.stream`, puis comparaison avec l'implémentation Python
(mêmes paires, mêmes hyperparamètres). Le pipeline natif de prédiction de liens de GDS est aussi entraîné ; son
découpage interne est aléatoire (il ne respecte pas le temps), ce qui justifie l'évaluation externe.
"""),
        code("""
import json
gds_check = {name: verify_gds(ds, driver, res["info"][name], n_train=25 if REDUIT else 60, n_test=15 if REDUIT else 40)
             for name in ("fastrp",)}
json.dump(gds_check, open(f"{os.environ['XAIGRAPH_ROOT']}/results/verification/verification_gds.json", "w"), indent=2)
"""),
        md("""
## 6. Étapes 4, 5 et 6 — Expliquer et mesurer

Pour chaque utilisateur de test, on explique ses premières recommandations avec chaque méthode et plusieurs
tailles `k`. Mesures, toutes obtenues en modifiant réellement le graphe puis en réinterrogeant le modèle :

* **nécessité** (Fid+) : part de l'effet perdue quand on retire l'explication ;
* **suffisance** (Fid−) : part de l'effet conservée quand, parmi tous les chemins candidats, on ne garde que l'explication ;
* **fidélité robuste** (Zheng et al., 2024) : mêmes mesures avec retrait partiel aléatoire, moins hors distribution ;
* **stabilité** : indice de Jaccard après retrait aléatoire de 1 à 5 % des arêtes ;
* **taille, lisibilité, coût** : unités présentées, arêtes, types de relations, temps, appels au modèle.
"""),
        code("""
from xaigraph import experiments, report, analysis
cfg = experiments.default_config(top_n=2 if REDUIT else 3, robust_samples=10 if REDUIT else 20)
out = pipeline.explanation_study(ds, models, "test", MODELES, cfg, n_jobs=N_JOBS, max_users=MAX_USERS)
"""),
        code("""
summary = {}
report.part_predictors(summary)
test_rows = report.part_movielens(summary)
s = analysis.summarize(test_rows)
cols = ["explainer", "k", "n_units", "n_edges", "nec_share", "suf_share", "equilibre", "flip_plus", "stab_units_5", "cost_ms", "cost_calls"]
for m in MODELES:
    print(f"=== {analysis.MODEL_LABELS[m]} (k = 3)")
    display(s[(s.model == m) & (s.k == 3)][cols].round(3))
display(pd.DataFrame(summary["movielens"]["instances"]).round(2))
"""),
        code("""
from xaigraph.plots import FIG_DIR
for name in ("fidelite_vs_k", "compromis_fidelite_taille", "redondance_movielens", "stabilite", "cout_vs_fidelite",
             "fidelite_robuste", "decomposition_score"):
    display(Image(str(FIG_DIR / f"{name}.png")))
"""),
        md("""
## 7. Étape 7 — Faire varier la structure du graphe

Graphes synthétiques à communautés plantées : on fait varier un paramètre à la fois (densité, force des
communautés, bruit…) et on répète le protocole. Variable centrale : la **redondance**, mesurée par le nombre
effectif de chemins `N_eff` entre l'utilisateur et le film.
"""),
        code("""
synth = pipeline.structure_study_synthetic(light=REDUIT, seeds=(0,) if REDUIT else (0, 1, 2), n_jobs=N_JOBS)
display(synth["quality"].groupby(["family", "value", "predicteur"])["auc_global"].mean().unstack().round(3))
"""),
        code("""
ml_var = pipeline.structure_study_movielens(ds, light=REDUIT, n_jobs=N_JOBS,
                                            max_users=min(MAX_USERS, 20) if REDUIT else None)
display(ml_var["quality"][["family", "value", "edges", "predicteur", "auc_global", "hit@10"]].round(3))
"""),
        code("""
synth_rows = report.part_structure(summary)
for name in ("structure_synthetique_chemins", "structure_synthetique_fastrp", "loi_redondance"):
    display(Image(str(FIG_DIR / f"{name}.png")))
print("loi de puissance nécessité ~ a * N_eff^(-b) :", summary["structure_synthetique"]["loi_puissance_necessite"])
"""),
        md("""
**Le bruit contamine-t-il les explications ?** On ajoute à MovieLens des relations `LIKES` aléatoires, on
réentraîne le modèle transparent, puis on regarde si les explications citent ces relations (`cite_du_bruit`) et
quelle part de leurs arêtes elles représentent, par rapport à leur part dans l'espace de recherche (`taux_de_base`).
"""),
        code("""
from xaigraph import structure
purete = structure.noise_study(ds, fracs=(0.5,) if REDUIT else (0.25, 0.5, 1.0), verbose=False)
purete.to_csv(f"{os.environ['XAIGRAPH_ROOT']}/results/structure/bruit_purete.csv", index=False)
display(purete.round(3))
"""),
        md("""
## 8. Étape 8 — Guider la construction d'une explication

**Règle.** Les explications candidates sont rangées de la plus fine à la plus agrégée (1 à 7 chemins, puis 1 à 7
faisceaux, puis 1 à 3 méta-chemins) ; on retient la **première** qui soit à la fois nécessaire et suffisante, en
7 unités au plus. « Nécessaire et suffisante » se lit de deux façons : *critère décisionnel* (sans elle le film
sort du top 10, avec elle seule il y reste) ou *critère en parts* (elle porte au moins 50 % de l'effet des chemins).

Trois façons de parcourir l'échelle : *guidée par le modèle* (chaque candidate est vérifiée par intervention),
*guidée par la structure* (aucun appel au modèle : couverture du poids des chemins, seuil réglé en validation),
*hybride* (si la prédiction est redondante, `N_eff ≥ n_min`, on commence directement aux faisceaux ; le modèle vérifie).
"""),
        code("""
cfg_valid = experiments.default_config(explainers=experiments.LIGHT_EXPLAINERS, robust_samples=0, top_n=2 if REDUIT else 3)
pipeline.explanation_study(ds, models, "valid", MODELES, cfg_valid, n_jobs=N_JOBS, max_users=MAX_USERS)
report.part_rules(summary, test_rows, synth_rows)
cols = ["model", "rule", "reussite", "unites", "aretes", "appels", "part_chemins", "part_faisceaux", "part_méta-chemins"]
for cle, titre in (("decision", "Critère décisionnel"), ("tau_0.5", "Critère en parts (tau = 0,5)")):
    r = summary["regles_movielens"][cle]
    print(f"=== {titre} | seuils de couverture : {r['seuils_couverture']} | seuils de redondance : {r['seuils_redondance']}")
    t = pd.DataFrame(r["table"])
    display(t[[c for c in cols if c in t.columns]].round(3))
for name in ("regles_adaptatives_decision", "regle_niveaux_neff_decision", "regle_seuil_couverture_decision",
             "regle_niveaux_densite_decision"):
    if (FIG_DIR / f"{name}.png").exists():
        display(Image(str(FIG_DIR / f"{name}.png")))
"""),
        md("""
## 9. La règle vérifiée dans Neo4j

Pour le modèle transparent, les vérifications de la règle hybride sont faites dans la base : `N_eff` vient de la
requête Cypher `redondance` ; chaque explication candidate est vérifiée par deux transactions annulées (retrait,
puis conservation seule) qui relancent la requête de recommandation — c'est Neo4j qui évalue le modèle sur le
graphe modifié ; le contenu des phrases vient des requêtes d'explication. Python construit les candidates à partir
du graphe exporté, parcourt l'échelle et met en forme les phrases des chemins et des faisceaux.
Le résultat est comparé à la même règle vérifiée en mémoire.
"""),
        code("""
from xaigraph.verification import verify_rule
n_min = summary["regles_movielens"]["decision"]["seuils_redondance"]["chemins"]
regle = verify_rule(ds, models["chemins"], driver, n_min, n_users=6 if REDUIT else 20)
regle.to_csv(f"{os.environ['XAIGRAPH_ROOT']}/results/verification/regle_neo4j.csv", index=False)
display(regle[["userId", "film", "n_eff", "niveau", "k", "aretes", "tests", "secondes", "reussite", "identique_en_memoire"]].round(2))
print("relations LIKES après les transactions annulées :",
      nio.query(driver, "MATCH ()-[l:LIKES]->() RETURN count(l) AS n")[0]["n"])
"""),
        md("""
## 10. Compléments : les poids structurels reflètent-ils le modèle ? Portée de la boîte noire. Robustesse aux graines
"""),
        code("""
imp = pipeline.path_importance_study(ds, models, MODELES, n_jobs=N_JOBS,
                                     max_users=min(MAX_USERS, 20) if REDUIT else None)
if ETUDE_PORTEE:
    reach = pipeline.reach_study(ds, n_jobs=N_JOBS, max_users=MAX_USERS)
    display(reach["quality"][["variante", "auc_global", "hit@10"]].round(3))
"""),
        md("""
**Les constats dépendent-ils des tirages aléatoires ?** Les deux prédicteurs sont réappris avec d'autres graines
(tirage des exemples négatifs d'apprentissage ; projection aléatoire de FastRP) et l'expérience d'explication est
refaite. La graine 0 est celle de l'étude principale.
"""),
        code("""
graines = pipeline.seed_study(ds, seeds=(0, 1) if REDUIT else (0, 1, 2, 3, 4), n_jobs=N_JOBS, max_users=MAX_USERS)
report.part_complements(summary)
t = pd.DataFrame(summary["sensibilite_graines"])
display(t[t["mesure"].isin(["auc_test", "instances_communes", "chemins_topk_3_nec_share", "chemins_topk_3_suf_share",
                            "aleatoire_3_nec_share", "faisceaux_3_nec_share", "faisceaux_3_flip_plus",
                            "faisceaux_3_kept_only"])].round(3))
"""),
        md("## 11. Bilan de l'exécution"),
        code("""
driver.close()
final = report.build_all(verbose=False)
regles = lambda cle: [{k: r[k] for k in ("model", "rule", "reussite", "unites", "aretes", "appels")}
                      for r in final.get("regles_movielens", {}).get(cle, {}).get("table", [])]
key = {
    "profil": PROFIL, "coeurs": N_JOBS, "minutes": round((time.time() - T0) / 60, 1),
    "utilisateurs": MAX_USERS, "versions": VERSIONS, "empreinte_export": EMPREINTE,
    "neo4j": info, "graphe": g.describe(),
    "auc_test": {k: v["auc_global"] for k, v in final["predicteurs"].items() if "appris (rw)" in k or "fastrp" in k or k == "popularite"},
    "verification_cypher": final.get("verification_cypher"),
    "verification_gds": {k: {a: round(b, 4) for a, b in v.items() if isinstance(b, float)} for k, v in final.get("verification_gds", {}).items()},
    "instances": final["movielens"]["instances"],
    "top3_chemins": [r for r in final["movielens"]["synthese_k3"] if r["explainer"] in ("aleatoire", "chemins_topk", "faisceaux")],
    "meta_chemin_k1": s[(s.explainer == "meta_chemins") & (s.k == 1)][["model", "nec_share", "suf_share"]].round(3).to_dict("records"),
    "loi_puissance": final.get("structure_synthetique", {}).get("loi_puissance_necessite"),
    "regles_decision": regles("decision"), "regles_parts": regles("tau_0.5"),
    "seuils": {c: {k: final["regles_movielens"][c][k] for k in ("seuils_couverture", "seuils_redondance")}
               for c in ("decision", "tau_0.5") if c in final.get("regles_movielens", {})},
    "regle_neo4j": {"predictions": int(len(regle)), "reussite": float(regle["reussite"].mean()),
                    "identique_en_memoire": float(regle["identique_en_memoire"].mean()),
                    "secondes_mediane": float(regle["secondes"].median())},
    "bruit_purete": final.get("bruit_purete"),
    "importance_chemins": final.get("importance_chemins"),
}
print("RESUME_JSON_DEBUT"); print(json.dumps(key, ensure_ascii=False, default=str)); print("RESUME_JSON_FIN")
!cd /content/xai_graph && zip -q -r /content/resultats_xai_graph.zip results && ls -la /content/resultats_xai_graph.zip
print("NOTEBOOK_OK")
"""),
    ]
    return save(cells, "XAI_Graph_Colab.ipynb")


if __name__ == "__main__":
    print(build_main())
