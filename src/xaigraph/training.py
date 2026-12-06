"""Apprentissage des prédicteurs et sélection d'hyperparamètres sur les utilisateurs de validation."""
from __future__ import annotations

import copy
import itertools
import json

import numpy as np
import pandas as pd

from . import parallel
from .evaluation import evaluate, train_matrix
from .predictors import FastRPPredictor, PathPredictor
from .protocol import Dataset


def fit_path(ds: Dataset, weighting: str = "rw", split: str = "train", n_neg: int = 4,
             seed: int = 0) -> PathPredictor:
    pred = PathPredictor(weighting)
    X, y = train_matrix(pred, ds, split, n_neg, seed)
    return pred.fit(X, y)


def fit_fastrp(ds: Dataset, split: str = "train", n_neg: int = 4, seed: int = 0, **hp) -> FastRPPredictor:
    pred = FastRPPredictor(ds.graph.n, **hp)
    X, y = train_matrix(pred, ds, split, n_neg, seed)
    return pred.fit(X, y)


def _fastrp_task(task: dict) -> list[dict]:
    ds = parallel.state()["dataset"]
    hp = task["hp"]
    base = FastRPPredictor(ds.graph.n, **hp)
    X, y = train_matrix(base, ds, "train", task["n_neg"], task["seed"])
    preds = []
    for C in task["Cs"]:
        p = copy.copy(base)
        p.C = C
        preds.append(p.fit(X, y))
    rows = []
    for C, (summary, _) in zip(task["Cs"], evaluate(preds, ds, "valid")):
        rows.append({"config": json.dumps(hp), "C": C,
                     **{k: v for k, v in summary.items() if k not in ("predicteur", "split")}})
    return rows


def fastrp_configs(dims=(64, 128), iter_weights=((1.0, 1.0, 1.0),), norm_strengths=(0.0,),
                   type_weights=(None,), self_influences=(0.0,), degree_feats=(False,)) -> list[dict]:
    """Produit cartésien d'hyperparamètres FastRP."""
    return [{"dim": d, "iter_weights": list(w), "norm_strength": b,
             "type_weights": None if tw is None else list(tw), "self_influence": si,
             "degree_feats": df}
            for d, w, b, tw, si, df in itertools.product(dims, iter_weights, norm_strengths,
                                                         type_weights, self_influences, degree_feats)]


def grid_fastrp(ds: Dataset, configs: list[dict], Cs=(0.01, 0.1, 1.0, 10.0), n_neg: int = 4,
                seed: int = 0, n_jobs: int | None = None) -> pd.DataFrame:
    """Grille d'hyperparamètres FastRP, évaluée sur les utilisateurs de validation."""
    tasks = [{"hp": hp, "Cs": tuple(Cs), "n_neg": n_neg, "seed": seed} for hp in configs]
    out = parallel.pmap(_fastrp_task, tasks, shared={"dataset": ds}, n_jobs=n_jobs)
    table = pd.DataFrame([r for rows in out for r in rows])
    return table.sort_values("auc_global", ascending=False).reset_index(drop=True)


def best_fastrp_params(table: pd.DataFrame, metric: str = "auc_global") -> dict:
    row = table.sort_values(metric, ascending=False).iloc[0]
    return {**json.loads(row["config"]), "C": float(row["C"])}


def describe_path_model(pred: PathPredictor) -> pd.DataFrame:
    """Coefficients du modèle transparent (un par méta-chemin)."""
    from .paths import META_PATHS
    return pd.DataFrame({"meta_chemin": META_PATHS, "beta": pred.beta, "echelle": pred.scale,
                         "beta_par_unite": pred.beta / pred.scale})
