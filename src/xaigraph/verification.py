"""Vérifications croisées Neo4j (Cypher, GDS) <-> Python.

Le même calcul fait dans la base et en mémoire doit donner le même résultat : c'est la
garantie que les expériences menées en Python portent bien sur le Property Graph."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from .cypher_xai import CypherExplainer, removal_params
from .evaluation import eligible_cases
from .explainers import explain_neighbors, explain_top_paths
from .instance import make_instance
from .paths import META_PATHS
from .protocol import Dataset


def _gds_embeddings(driver, queries: dict, graph: str, config: dict, user_ids, movie_ids) -> dict:
    from .neo4j_io import query
    rows = query(driver, queries["fastrp_noeuds"], graph=graph, config=config,
                 userIds=list(user_ids), movieIds=list(movie_ids))
    return {(r["label"], r["key"]): np.asarray(r["embedding"], dtype=float) for r in rows}


def verify_gds(ds: Dataset, driver, fastrp_params: dict, n_train: int = 60, n_test: int = 40,
               n_neg: int = 4, seed: int = 0, verbose: bool = True) -> dict:
    """Compare la boîte noire calculée par Neo4j GDS à l'implémentation Python.

    Même protocole (instantané par utilisateur), mêmes paires, mêmes hyperparamètres ; seule
    la matrice de projection aléatoire diffère. On compare (1) la géométrie des plongements
    (similarités cosinus utilisateur-film) et (2) l'AUC d'une régression logistique apprise
    sur chacun des deux jeux de plongements. Le pipeline natif GDS est aussi entraîné."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score

    from .neo4j_io import load_queries, query
    from .predictors import FastRPPredictor
    from .protocol import sample_negatives

    Q = load_queries("06_gds.cypher")
    g = ds.graph
    key = g.node_key
    hp = {k: v for k, v in fastrp_params.items() if k != "C"}
    het = hp.get("type_weights") is None or any(w > 0 for w in hp["type_weights"][1:])
    py = FastRPPredictor(g.n, **hp)
    config = {"embeddingDimension": int(hp["dim"]), "iterationWeights": [float(w) for w in hp["iter_weights"]],
              "normalizationStrength": float(hp["norm_strength"]), "randomSeed": 42}
    if het:
        config["relationshipWeightProperty"] = "weight"
        w_content = 1.0 if hp.get("type_weights") is None else float(hp["type_weights"][1])
    rng = np.random.default_rng(seed)
    data = {"train": {"py": [], "gds": [], "y": []}, "test": {"py": [], "gds": [], "y": []}}
    cos_py, cos_gds, secs = [], [], []
    name = "xai_verif"
    for split, n_users in (("train", n_train), ("test", n_test)):
        cases = list(eligible_cases(ds, split))
        if split == "train":                       # les utilisateurs d'entraînement les plus récents
            cases = cases[-n_users:]
        for case, snap, cand, pos in cases[:n_users]:
            neg = sample_negatives(case, cand, n_neg * pos.size, rng)
            items = np.concatenate([pos, neg])
            y = np.concatenate([np.ones(pos.size), np.zeros(neg.size)])
            E = py.embed_full(snap)
            pop = np.log1p(snap.like_degree())
            deg = np.column_stack([pop[items], np.full(items.size, pop[case.user])])
            t0 = time.perf_counter()
            query(driver, Q["supprimer_graphe"], graph=name)
            if het:
                query(driver, Q["projeter_instantane_hetero"], graph=name, t=int(case.t), wContent=w_content)
            else:
                query(driver, Q["projeter_instantane"], graph=name, t=int(case.t))
            emb = _gds_embeddings(driver, Q, name, config, [key[case.user]], [key[m] for m in items])
            secs.append(time.perf_counter() - t0)
            eu = emb[("User", key[case.user])]
            em = np.vstack([emb[("Movie", key[m])] for m in items])
            data[split]["gds"].append(np.hstack([eu * em * py.dim, deg]))
            data[split]["py"].append(np.hstack([py.pair_features(E[case.user], E[items]), deg]))
            data[split]["y"].append(y)
            unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
            cos_gds.append(unit(em) @ unit(eu))
            cos_py.append(unit(E[items]) @ unit(E[case.user]))
    query(driver, Q["supprimer_graphe"], graph=name)
    out = {"utilisateurs_train": n_train, "utilisateurs_test": n_test,
           "paires_test": int(sum(len(y) for y in data["test"]["y"])),
           "secondes_par_instantane_gds": float(np.mean(secs))}
    a, b = np.concatenate(cos_py), np.concatenate(cos_gds)
    out["correlation_cosinus_python_gds"] = float(np.corrcoef(a, b)[0, 1])
    ytr, yte = np.concatenate(data["train"]["y"]), np.concatenate(data["test"]["y"])
    for src in ("py", "gds"):
        lr = LogisticRegression(C=float(fastrp_params.get("C", 1.0)), max_iter=3000)
        lr.fit(np.vstack(data["train"][src]), ytr)
        out[f"auc_test_{'python' if src == 'py' else 'gds'}"] = float(
            roc_auc_score(yte, lr.decision_function(np.vstack(data["test"][src]))))

    # Pipeline natif GDS sur l'instantané précédant la période de test (découpage aléatoire interne).
    cut = float(ds.meta.get("cutValid", np.inf))
    query(driver, Q["pipeline_supprimer_modele"], model="xai_lp_model")
    query(driver, Q["pipeline_supprimer"], pipeline="xai_lp")
    query(driver, Q["supprimer_graphe"], graph=name)
    query(driver, Q["projeter_instantane"], graph=name, t=int(cut))
    for step in ("pipeline_creer", "pipeline_fastrp", "pipeline_feature", "pipeline_split", "pipeline_regression"):
        query(driver, Q[step], pipeline="xai_lp")
    res = query(driver, Q["pipeline_entrainer"], graph=name, pipeline="xai_lp", model="xai_lp_model")[0]
    out.update({"pipeline_gds_aucpr_validation": res["aucprValidation"], "pipeline_gds_aucpr_test": res["aucprTest"],
                "pipeline_gds_ms": res["trainMillis"]})
    query(driver, Q["pipeline_supprimer_modele"], model="xai_lp_model")
    query(driver, Q["pipeline_supprimer"], pipeline="xai_lp")
    query(driver, Q["supprimer_graphe"], graph=name)
    if verbose:
        for k, v in out.items():
            print(f"  {k}: {v:.4f}" if isinstance(v, float) else f"  {k}: {v}")
    return out


def verify_cypher(ds: Dataset, path_model, driver, n_users: int = 8, k: int = 3,
                  split: str = "test") -> pd.DataFrame:
    """Compare, pour la première recommandation de `n_users` utilisateurs :
    recommandations, score, chemins, voisins, méta-chemins, redondance et intervention."""
    cx = CypherExplainer(driver, path_model)
    g = ds.graph
    key = g.node_key
    rows = []
    for i, (case, snap, cand, _pos) in enumerate(eligible_cases(ds, split)):
        if i >= n_users:
            break
        uid, t = key[case.user], case.t
        z = path_model.logits_all(snap, case.user)
        top = cand[np.argsort(-z[cand], kind="stable")[:10]]
        m = int(top[0])
        mid = key[m]
        inst = make_instance(path_model, case, m, snap, cand)
        p = inst.paths

        t0 = time.perf_counter()
        rec = cx.recommend(uid, t, 10)
        t_rec = time.perf_counter() - t0
        same_top = list(rec["movieId"]) == [key[x] for x in top]
        d_logit = float(np.abs(rec["logit"].to_numpy() - z[top]).max()) if same_top else np.nan

        t0 = time.perf_counter()
        allp = cx.top_paths(uid, mid, t, k=10 ** 9)
        t_paths = time.perf_counter() - t0
        w_cy = np.sort(allp["poids"].to_numpy())[::-1]
        w_py = np.sort(p.w)[::-1]
        same_paths = len(allp) == len(p) and np.allclose(w_cy, w_py, rtol=1e-12, atol=0)
        cy_set = {(a, str(b)) for a, b in zip(allp["m1Id"], allp["x"])}
        name_or_key = lambda x: key[x] if g.node_type[x] == 0 else g.node_name[x]
        py_set = {(key[a], str(name_or_key(b))) for a, b in zip(p.m1, p.x)}

        nb = cx.neighbors(uid, mid, t, k)
        py_nb = explain_neighbors(inst, k)
        same_nb = set(nb["m1Id"]) == {key[a] for _, a in py_nb.units}

        meta = cx.meta_summary(uid, mid, t)
        py_meta = {META_PATHS[c]: int((p.meta == c).sum()) for c in np.unique(p.meta)}
        same_meta = dict(zip(meta["meta"], meta["chemins"])) == py_meta

        red = cx.redundancy(uid, mid, t)
        same_red = int(red["chemins"]) == len(p) and np.isclose(red["nEff"], p.n_eff(), rtol=1e-9)

        expl = explain_top_paths(inst, k)
        t0 = time.perf_counter()
        before, after = cx.score_without(uid, mid, t, removal_params(g, expl.edges))
        t_cf = time.perf_counter() - t0
        py_after = path_model.logit_pair(snap.without(expl.edges), case.user, m)

        rows.append({
            "userId": uid, "movieId": mid, "film": g.node_name[m], "chemins": len(p),
            "top10_identique": same_top, "ecart_logit_top10": d_logit,
            "chemins_identiques": same_paths and cy_set == py_set,
            "voisins_identiques": same_nb, "meta_chemins_identiques": same_meta,
            "redondance_identique": bool(same_red),
            "ecart_logit": abs(before - inst.logit),
            "ecart_logit_apres_retrait": abs(after - py_after),
            "fid_plus_logit": before - after,
            "ms_recommandation_cypher": t_rec * 1000, "ms_chemins_cypher": t_paths * 1000,
            "ms_intervention_cypher": t_cf * 1000,
        })
    return pd.DataFrame(rows)


def _rule_in_memory(model, inst, n_eff_min: float, budget: int = 7, top_n: int = 10) -> tuple[str, int]:
    """La règle hybride appliquée sur l'export Python : (niveau, k) retenus."""
    from .cypher_xai import LADDER
    from .explainers import run_explainer
    from .instance import ModelView

    mv, rng = ModelView(model, inst), np.random.default_rng(0)
    for level, ks in LADDER:
        if level == "chemins_topk" and inst.paths.n_eff() >= n_eff_min:
            continue
        for k in ks:
            expl = run_explainer(level, inst, mv, k, rng)
            if len(expl.units) > budget:
                continue
            if mv.logit_rank(inst.snap.without(expl.edges))[1] <= top_n:
                continue
            if mv.logit_rank(inst.snap.restricted(inst.C, expl.edges))[1] <= top_n:
                return level, k
    return LADDER[-1][0], LADDER[-1][1][-1]         # repli : le résumé par méta-chemins le plus complet


def verify_rule(ds: Dataset, path_model, driver, n_eff_min: float, n_users: int = 12,
                max_users: int | None = None, verbose: bool = True) -> pd.DataFrame:
    """Fait vérifier la règle hybride (étape 8) par Neo4j et la compare à la même règle vérifiée en mémoire.

    Les prédictions sont la première recommandation de `n_users` utilisateurs de test, choisis
    pour couvrir toute la gamme de redondance (du plus petit au plus grand N_eff)."""
    cx = CypherExplainer(driver, path_model)
    instances = []
    for case, snap, cand, _pos in list(eligible_cases(ds, "test"))[:max_users]:
        z = path_model.logits_all(snap, case.user)
        m = int(cand[np.argsort(-z[cand], kind="stable")[0]])
        instances.append(make_instance(path_model, case, m, snap, cand))
    instances.sort(key=lambda i: i.paths.n_eff())
    picked = np.unique(np.linspace(0, len(instances) - 1, min(n_users, len(instances))).round().astype(int))
    rows = []
    for inst in (instances[j] for j in picked):
        r = cx.adaptive_explanation(ds.graph, path_model, inst, n_eff_min)
        r["identique_en_memoire"] = _rule_in_memory(path_model, inst, n_eff_min) == (r["niveau"], r["k"])
        r["n_eff_identique"] = bool(np.isclose(r["n_eff"], inst.paths.n_eff(), rtol=1e-9))
        rows.append(r)
        if verbose:
            print(f"utilisateur {r['userId']:>4} | {r['film'][:34]:<34} | N_eff {r['n_eff']:7.1f} | "
                  f"{r['niveau']:<12} k={r['k']} | {r['aretes']:5d} arêtes | {r['tests']} tests | "
                  f"{r['secondes']:5.1f} s | identique : {r['identique_en_memoire']}")
            for phrase in r["phrases"]:
                print("      -", phrase)
    table = pd.DataFrame(rows)
    table["phrases"] = table["phrases"].map(lambda p: " ; ".join(p))
    return table
