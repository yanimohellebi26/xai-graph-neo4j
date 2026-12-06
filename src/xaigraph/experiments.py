"""Protocole expérimental (étape 6) : expliquer les prédictions et mesurer les explications."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from . import parallel
from .explainers import run_explainer
from .instance import ModelView, make_instance
from .metrics import comprehensibility, evaluate_explanation, robust_fidelity, stability_block
from .paths import structure_stats
from .protocol import Dataset, candidates, is_eligible

KS = (1, 2, 3, 5, 7, 10, 20)
KS_GROUP = (1, 2, 3, 5, 7)


def spec(name: str, ks, stability: bool = False, top_only: bool = False, robust=(), **kwargs) -> dict:
    """Décrit un explicateur à exécuter : valeurs de k, options, mesure de stabilité,
    valeurs de k pour la fidélité robuste, et `top_only` pour ne traiter que la première
    recommandation de chaque utilisateur."""
    return {"name": name, "ks": tuple(ks), "kwargs": kwargs, "stability": stability,
            "top_only": top_only, "robust": tuple(robust)}


DEFAULT_EXPLAINERS = (
    spec("aleatoire", KS, stability=True, robust=(3,)),
    spec("chemins_topk", KS, stability=True, robust=(3,)),
    spec("chemins_topk", KS, weighting="aa"),
    spec("voisins", KS, stability=True, robust=(3,)),
    spec("voisins_film", KS, stability=True, robust=(3,)),
    spec("faisceaux", KS_GROUP, stability=True, robust=(3,)),
    spec("meta_chemins", (1, 2, 3), stability=True, robust=(1,)),
    spec("exact", KS),
    spec("occlusion", (1, 2, 3, 5, 7, 10)),
    spec("contrefactuel", (10,), top_only=True),
)
LIGHT_EXPLAINERS = (
    spec("aleatoire", (1, 3, 7), stability=True),
    spec("chemins_topk", (1, 2, 3, 5, 7), stability=True),
    spec("voisins", (1, 3, 7), stability=True),
    spec("voisins_film", (1, 3, 7), stability=True),
    spec("faisceaux", KS_GROUP, stability=True),
    spec("meta_chemins", (1, 2), stability=True),
    spec("occlusion", (3,)),
)


def default_config(**over) -> dict:
    cfg = {"top_n": 3, "seed": 0, "explainers": DEFAULT_EXPLAINERS, "stability": True,
           "stab_fracs": (0.01, 0.02, 0.05), "stab_reps": 3, "max_paths": 200_000,
           "robust_samples": 20, "robust_top_only": True}
    cfg.update(over)
    return cfg


def _explain_user(task: dict) -> tuple[list[dict], list[dict]]:
    """Traite un utilisateur : ses top-n recommandations, leurs explications, leurs mesures."""
    st = parallel.state()
    ds: Dataset = st["dataset"]
    pred = st["models"][task["model"]]
    cfg = task["cfg"]
    case = ds.cases[task["case"]]
    snap = ds.graph.snapshot(case.t)
    cand = candidates(snap, case)
    if not is_eligible(snap, case, cand):
        return [], []
    state = pred.prepare(snap, case.user)
    z = pred.logits_all(snap, case.user, state)
    top = cand[np.argsort(-z[cand], kind="stable")[:cfg["top_n"]]]
    rng = np.random.default_rng([cfg["seed"], case.user])
    rows, inst_rows = [], []
    for pos_in_top, m in enumerate(top):
        t0 = time.perf_counter()
        inst = make_instance(pred, case, int(m), snap, cand, state)
        t_paths = (time.perf_counter() - t0) * 1000
        base = {"dataset": ds.name, "model": task["model"], "user": case.user, "movie": int(m),
                "is_hit": int(inst.is_hit), "logit": inst.logit, "rank": inst.rank,
                "t_instance_ms": t_paths, **structure_stats(snap, inst.paths)}
        if hasattr(pred, "decompose"):
            base.update(pred.decompose(snap, case.user, int(m)))
        if len(inst.paths) == 0 or len(inst.paths) > cfg["max_paths"]:
            inst_rows.append({**base, "explained": 0})
            continue
        mv = ModelView(pred, inst)
        base["logit_noC"], base["rank_noC"] = mv.logit_rank(snap.without(inst.C))
        inst_rows.append({**base, "explained": 1})
        stab_runs, index = [], {}
        for sp_ in cfg["explainers"]:
            name, kwargs = sp_["name"], sp_["kwargs"]
            if name == "exact" and not getattr(pred, "transparent", False):
                continue
            if sp_["top_only"] and pos_in_top > 0:
                continue
            for k in sp_["ks"]:
                expl = run_explainer(name, inst, mv, k, rng, **kwargs)
                row = {**base, "explainer": expl.method, "unit_kind": expl.unit_kind, "k": k,
                       "cost_ms": expl.seconds * 1000, "cost_calls": expl.calls,
                       **comprehensibility(inst, expl), **evaluate_explanation(inst, mv, expl)}
                if "flipped" in expl.extra:
                    row["cf_flipped"] = int(expl.extra["flipped"])
                if (k in sp_["robust"] and cfg["robust_samples"] > 0
                        and (pos_in_top == 0 or not cfg["robust_top_only"])):
                    row.update(robust_fidelity(inst, mv, expl, rng, n_samples=cfg["robust_samples"]))
                key = (expl.method, k)
                index[key] = len(rows)
                rows.append(row)
                if cfg["stability"] and sp_["stability"]:
                    stab_runs.append((key, name, k, kwargs, expl))
        if stab_runs:
            res = stability_block(inst, pred, stab_runs, rng, cfg["stab_fracs"], cfg["stab_reps"])
            for key, vals in res.items():
                rows[index[key]].update(vals)
    return rows, inst_rows


def _spearman(a: np.ndarray, b: np.ndarray) -> float:
    if a.size < 3 or np.ptp(a) == 0 or np.ptp(b) == 0:
        return np.nan
    ra, rb = pd.Series(a).rank().to_numpy(), pd.Series(b).rank().to_numpy()
    return float(np.corrcoef(ra, rb)[0, 1])


def _path_importance_user(task: dict) -> list[dict]:
    """Importance réelle de chaque chemin pour le modèle (retrait de son arête médiane, la seule
    qui lui soit propre), comparée aux poids structurels utilisés pour classer les chemins."""
    st = parallel.state()
    ds: Dataset = st["dataset"]
    pred = st["models"][task["model"]]
    case = ds.cases[task["case"]]
    snap = ds.graph.snapshot(case.t)
    cand = candidates(snap, case)
    if not is_eligible(snap, case, cand):
        return []
    state = pred.prepare(snap, case.user)
    z = pred.logits_all(snap, case.user, state)
    m = int(cand[np.argsort(-z[cand], kind="stable")[0]])
    inst = make_instance(pred, case, m, snap, cand, state)
    p = inst.paths
    if not 10 <= len(p) <= task["max_paths"]:
        return []
    mv = ModelView(pred, inst)
    cache: dict[int, float] = {}
    delta = np.empty(len(p))
    for i, e in enumerate(p.e2.tolist()):
        if e not in cache:
            cache[e] = inst.logit - mv.logit(snap.without([e]))
        delta[i] = cache[e]
    deg = snap.deg
    scores = {"rw": p.w, "aa": 1.0 / (np.log(np.maximum(deg[p.m1], 2)) * np.log(np.maximum(deg[p.x], 2))),
              "inv_deg_film_aime": 1.0 / deg[p.m1], "inv_deg_intermediaire": 1.0 / deg[p.x],
              "deg_film_aime": deg[p.m1], "deg_intermediaire": deg[p.x]}
    row = {"model": task["model"], "user": case.user, "movie": m, "n_paths": len(p), "n_eff": p.n_eff(),
           "delta_total": float(delta.sum()), "delta_max": float(delta.max()),
           "share_negative": float((delta < 0).mean())}
    true_top = set(np.argsort(-delta, kind="stable")[:10].tolist())
    for name, s in scores.items():
        row[f"spearman_{name}"] = _spearman(s, delta)
        top = np.argsort(-s, kind="stable")[:10]
        row[f"prec10_{name}"] = len(true_top & set(top.tolist())) / 10.0
    row["prec10_hasard"] = 10.0 / len(p)
    return [row]


def path_importance_experiment(ds: Dataset, models: dict, model: str, split: str = "test",
                               max_paths: int = 600, n_jobs: int | None = None,
                               max_users: int | None = None) -> pd.DataFrame:
    """Les poids structurels des chemins prédisent-ils leur importance réelle pour le modèle ?"""
    cases = [i for i, c in enumerate(ds.cases) if c.split == split][:max_users]
    tasks = [{"case": i, "model": model, "max_paths": max_paths} for i in cases]
    out = parallel.pmap(_path_importance_user, tasks, shared={"dataset": ds, "models": models}, n_jobs=n_jobs)
    return pd.DataFrame([r for part in out for r in part])


def explanation_experiment(ds: Dataset, models: dict, model: str, split: str = "test",
                           cfg: dict | None = None, n_jobs: int | None = None,
                           max_users: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Explique les top-n recommandations de chaque utilisateur du `split`.

    Retourne (une ligne par explication, une ligne par instance)."""
    cfg = cfg or default_config()
    cases = [i for i, c in enumerate(ds.cases) if c.split == split]
    if max_users is not None:
        cases = cases[:max_users]
    tasks = [{"case": i, "model": model, "cfg": cfg} for i in cases]
    out = parallel.pmap(_explain_user, tasks, shared={"dataset": ds, "models": models}, n_jobs=n_jobs)
    rows = [r for part, _ in out for r in part]
    inst = [r for _, part in out for r in part]
    return pd.DataFrame(rows), pd.DataFrame(inst)
