"""Témoins des faisceaux : les k meilleurs faisceaux font-ils mieux que le hasard ?

Trois chemins tirés au hasard (neuf arêtes) ne sont pas une référence équitable pour trois
faisceaux, qui comptent des centaines d'arêtes. Deux témoins sont donc tirés pour chaque prédiction :
  - `faisceaux_alea` : k films d'ancrage tirés au hasard, avec tous leurs chemins (même forme) ;
  - `chemins_alea_aretes` : des chemins tirés au hasard, ajoutés jusqu'à compter exactement autant
    d'arêtes que les k faisceaux choisis (même taille).
Chaque tirage subit les mêmes interventions que l'explication choisie, retrait strict compris.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import parallel
from .explainers import EMPTY, Explanation, _from_paths, explain_bundles
from .instance import Instance, ModelView, make_instance
from .metrics import add_derived, evaluate_explanation
from .protocol import Dataset, candidates, is_eligible

CHOSEN, RANDOM_BUNDLES, RANDOM_PATHS = "faisceaux", "faisceaux_alea", "chemins_alea_aretes"
CONTROLS = (RANDOM_BUNDLES, RANDOM_PATHS)
CONTROL_METRICS = ("nec_share", "suf_share", "flip_plus", "kept_only", "nec_share_strict", "flip_strict", "reussite")


def random_bundles(inst: Instance, k: int, rng: np.random.Generator) -> Explanation:
    """k faisceaux dont les films d'ancrage sont tirés au hasard, sans regarder les poids."""
    p = inst.paths
    anchors = np.unique(p.m1)
    top = rng.choice(anchors, size=min(k, anchors.size), replace=False) if anchors.size else EMPTY
    idx = np.flatnonzero(np.isin(p.m1, top))
    return Explanation(RANDOM_BUNDLES, "faisceau", p.edges_of(idx), [("faisceau", int(a)) for a in top],
                       idx, np.unique(p.e2[idx]) if idx.size else EMPTY)


def _draw_paths(triples: list, n_edges: int, order: list) -> tuple[list[int], int]:
    """Parcourt les chemins dans l'ordre donné et retient ceux qui tiennent dans le compte d'arêtes.

    Un chemin qui le ferait dépasser est réessayé au passage suivant : il peut partager entre-temps
    plus d'arêtes avec ceux déjà retenus."""
    kept: set[int] = set()
    chosen: list[int] = []
    pending = order
    while pending:
        skipped = []
        for i in pending:
            new = set(triples[i]) - kept
            if len(kept) + len(new) <= n_edges:
                kept |= new
                chosen.append(i)
                if len(kept) == n_edges:
                    return chosen, n_edges
            else:
                skipped.append(i)
        if len(skipped) == len(pending):
            break
        pending = skipped
    return chosen, len(kept)


def random_paths_with_edges(inst: Instance, n_edges: int, rng: np.random.Generator,
                            max_tries: int = 50) -> Explanation:
    """Chemins tirés au hasard dont l'union compte `n_edges` arêtes.

    Un tirage qui se bloque juste sous le compte est recommencé avec un autre ordre ; après
    `max_tries` essais, le plus proche est rendu (la colonne `aretes_egales` compte ces cas)."""
    p = inst.paths
    triples = np.stack([p.e1, p.e2, p.e3], axis=1).tolist()
    best, size = [], -1
    for _ in range(max_tries):
        chosen, n = _draw_paths(triples, n_edges, rng.permutation(len(p)).tolist())
        if n > size:
            best, size = chosen, n
        if size == n_edges:
            break
    return _from_paths(RANDOM_PATHS, inst, np.array(best, dtype=np.int64))


def _controls_user(task: dict) -> list[dict]:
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
    rows = []
    movies = task["movies"].get(case.user, []) if task["movies"] is not None else \
        cand[np.argsort(-z[cand], kind="stable")[:task["top_n"]]]
    for m in movies:
        inst = make_instance(pred, case, int(m), snap, cand, state)
        if len(inst.paths) == 0:
            continue
        mv = ModelView(pred, inst)
        base = {"model": task["model"], "user": case.user, "movie": int(m), "logit": inst.logit,
                "logit_noC": mv.logit_rank(snap.without(inst.C))[0], "n_eff": inst.paths.n_eff(),
                "n_anchors": int(np.unique(inst.paths.m1).size)}
        # une graine par prédiction : le tirage ne dépend ni de l'ordre des calculs ni du modèle voisin
        rng = np.random.default_rng([task["seed"], case.user, int(m)])
        for k in task["ks"]:
            chosen = explain_bundles(inst, k)
            draws = [(CHOSEN, 0, chosen)]
            for d in range(task["n_draws"]):
                draws.append((RANDOM_BUNDLES, d, random_bundles(inst, k, rng)))
                draws.append((RANDOM_PATHS, d, random_paths_with_edges(inst, chosen.edges.size, rng)))
            for name, d, expl in draws:
                rows.append({**base, "explainer": name, "k": k, "tirage": d, "n_units": len(expl.units),
                             "n_edges": int(expl.edges.size), "n_edges_strict": int(expl.strict_edges.size),
                             **evaluate_explanation(inst, mv, expl)})
    return rows


def bundle_controls(ds: Dataset, models: dict, names=("chemins", "fastrp"), split: str = "test", ks=(1, 3),
                    n_draws: int = 5, top_n: int = 3, seed: int = 0, n_jobs: int | None = None,
                    max_users: int | None = None, pairs: dict | None = None) -> pd.DataFrame:
    """Une ligne par (prédiction, k, tirage) pour les faisceaux choisis et leurs deux témoins.

    `pairs` : {modèle: table user, movie} des prédictions à reprendre ; par défaut, les `top_n`
    premières recommandations sont recalculées."""
    pairs = pairs or {}
    movies = {name: t.groupby("user")["movie"].apply(list).to_dict() for name, t in pairs.items()}
    cases = [i for i, c in enumerate(ds.cases) if c.split == split][:max_users]
    tasks = [{"case": i, "model": name, "ks": tuple(ks), "n_draws": n_draws, "top_n": top_n, "seed": seed,
              "movies": movies.get(name)}
             for name in names for i in cases]
    out = parallel.pmap(_controls_user, tasks, shared={"dataset": ds, "models": models}, n_jobs=n_jobs)
    return pd.DataFrame([r for part in out for r in part])


def _cluster_ci(values: pd.Series, users: pd.Series, n_boot: int, seed: int) -> tuple[float, float]:
    """Intervalle à 95 % de la moyenne, en rééchantillonnant les utilisateurs."""
    per = values.groupby(users.to_numpy()).agg(["sum", "count"])
    s, c = per["sum"].to_numpy(), per["count"].to_numpy()
    idx = np.random.default_rng(seed).integers(0, len(per), size=(n_boot, len(per)))
    lo, hi = np.percentile(s[idx].sum(1) / np.maximum(c[idx].sum(1), 1), [2.5, 97.5])
    return float(lo), float(hi)


def summarize_controls(rows: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> pd.DataFrame:
    """Moyennes par explication, avec intervalle, et écart apparié « choisis moins témoin ».

    Les tirages d'une même prédiction sont d'abord moyennés ; l'écart est calculé prédiction par
    prédiction, puis les utilisateurs sont rééchantillonnés."""
    df = add_derived(rows)
    df["reussite"] = df["flip_plus"] * df["kept_only"]        # critère décisionnel : bascule et maintien
    cols = ["n_edges", "n_edges_strict", *CONTROL_METRICS]
    per = df.groupby(["model", "k", "explainer", "user", "movie"], sort=False)[cols].mean()
    out = []
    for (model, k), g in per.groupby(["model", "k"], sort=False):
        g = g.droplevel(["model", "k"])
        chosen = g.xs(CHOSEN, level="explainer")
        for name in (CHOSEN, *CONTROLS):
            t = g.xs(name, level="explainer").reindex(chosen.index)
            users = t.index.get_level_values("user").to_series()
            row = {"model": model, "k": k, "explainer": name, "n": len(t), "n_edges": t["n_edges"].mean(),
                   "n_edges_strict": t["n_edges_strict"].mean(),
                   "aretes_egales": float((t["n_edges"] == chosen["n_edges"]).mean())}
            for metric in CONTROL_METRICS:
                row[metric] = t[metric].mean()
                row[f"{metric}_bas"], row[f"{metric}_haut"] = _cluster_ci(t[metric], users, n_boot, seed)
                if name != CHOSEN:
                    gap = chosen[metric] - t[metric]
                    row[f"ecart_{metric}"] = gap.mean()
                    row[f"ecart_{metric}_bas"], row[f"ecart_{metric}_haut"] = _cluster_ci(gap, users, n_boot, seed)
            out.append(row)
    return pd.DataFrame(out)
