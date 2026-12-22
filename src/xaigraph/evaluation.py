"""Apprentissage et mesure de la qualité des prédicteurs (étape 3 du sujet)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from .protocol import Dataset, candidates, is_eligible, like_degree, sample_negatives


class PopularityPredictor:
    """Référence : recommander les films les plus aimés à l'instant t."""
    name = "popularite"
    transparent = True

    def logits_all(self, snap, u, state=None):
        return like_degree(snap).astype(float)


class RandomPredictor:
    name = "aleatoire"
    transparent = True

    def __init__(self, seed: int = 0):
        self.rng = np.random.default_rng(seed)

    def logits_all(self, snap, u, state=None):
        return self.rng.random(snap.g.n)


def eligible_cases(dataset: Dataset, split: str):
    """Itère sur (cas, instantané, candidats, positifs chauds) des utilisateurs évaluables."""
    for case in dataset.split(split):
        snap = dataset.graph.snapshot(case.t)
        cand = candidates(snap, case)
        if is_eligible(snap, case, cand):
            yield case, snap, cand, np.intersect1d(case.pos, cand)


def train_matrix(pred, dataset: Dataset, split: str = "train", n_neg: int = 4, seed: int = 0):
    """Paires d'apprentissage : cibles aimées (1) contre films non notés tirés au hasard (0).
    Les caractéristiques de chaque paire sont calculées sur l'instantané G(t_u)."""
    rng = np.random.default_rng(seed)
    X, y = [], []
    for case, snap, cand, pos in eligible_cases(dataset, split):
        neg = sample_negatives(case, cand, n_neg * pos.size, rng)
        items = np.concatenate([pos, neg])
        X.append(pred.train_features(snap, case.user, items))
        y.append(np.concatenate([np.ones(pos.size), np.zeros(neg.size)]))
    return np.vstack(X), np.concatenate(y)


def _dcg(rel: np.ndarray) -> float:
    return float((rel / np.log2(np.arange(2, rel.size + 2))).sum())


def _user_metrics(z: np.ndarray, case, cand: np.ndarray, pos: np.ndarray, neg: np.ndarray, k: int):
    order = np.argsort(-z[cand], kind="stable")
    rank = np.empty(cand.size, dtype=np.int64)
    rank[order] = np.arange(1, cand.size + 1)
    pos_rank = rank[np.searchsorted(cand, pos)]
    hits = pos_rank <= k
    rel = np.zeros(k)
    rel[pos_rank[hits] - 1] = 1.0
    yy = np.concatenate([np.ones(pos.size), np.zeros(neg.size)])
    zz = np.concatenate([z[pos], z[neg]])
    row = {
        "user": case.user, "n_pos": pos.size, "n_cand": cand.size,
        "auc": roc_auc_score(yy, zz),
        f"hit@{k}": float(hits.any()),
        f"recall@{k}": float(hits.sum() / pos.size),
        f"ndcg@{k}": _dcg(rel) / _dcg(np.ones(min(k, pos.size))),
        "mrr": float(1.0 / pos_rank.min()),
    }
    dis = np.intersect1d(case.neg, cand)
    if dis.size:
        row["auc_aime_vs_non_aime"] = roc_auc_score(
            np.concatenate([np.ones(pos.size), np.zeros(dis.size)]), np.concatenate([z[pos], z[dis]]))
    return row, yy, zz


HEAD_METRICS = ("auc", "hit@10", "ndcg@10", "mrr")


def paired_gaps(per_user: pd.DataFrame, reference: str = "popularite", metrics=HEAD_METRICS,
                n_boot: int = 5000, seed: int = 0) -> pd.DataFrame:
    """Écart de chaque prédicteur à la référence, apparié par utilisateur, avec un intervalle à 95 %.

    `per_user` : une ligne par (prédicteur, utilisateur). Les mêmes rééchantillonnages d'utilisateurs
    servent à toutes les mesures. `gagnants` et `perdants` comptent les utilisateurs pour qui le
    prédicteur fait mieux, ou moins bien, que la référence."""
    wide = per_user.pivot(index="user", columns="predicteur", values=list(metrics))
    idx = np.random.default_rng(seed).integers(0, len(wide), size=(n_boot, len(wide)))
    out = []
    for name in per_user["predicteur"].unique():
        for metric in metrics:
            values = wide[(metric, name)].to_numpy()
            row = {"predicteur": name, "mesure": metric, "utilisateurs": len(wide), "moyenne": values.mean()}
            if name != reference:
                gap = values - wide[(metric, reference)].to_numpy()
                lo, hi = np.percentile(gap[idx].mean(1), [2.5, 97.5])
                row.update(ecart=gap.mean(), ecart_bas=lo, ecart_haut=hi, gagnants=int((gap > 0).sum()),
                           perdants=int((gap < 0).sum()))
            out.append(row)
    return pd.DataFrame(out)


def evaluate(preds, dataset: Dataset, split: str = "test", n_neg: int = 100, k: int = 10,
             seed: int = 0):
    """Qualité de prédiction : AUC/AP (négatifs tirés), classement complet, aimé vs non aimé.

    `preds` peut être une liste de prédicteurs partageant le même état préparé (mêmes
    plongements, lecture différente) : les négatifs tirés sont alors identiques pour tous.
    Retourne (résumé, détail par utilisateur), ou une liste de tels couples.
    """
    single = not isinstance(preds, (list, tuple))
    plist = [preds] if single else list(preds)
    rng = np.random.default_rng(seed)
    acc = [{"rows": [], "y": [], "z": []} for _ in plist]
    for case, snap, cand, pos in eligible_cases(dataset, split):
        neg = sample_negatives(case, cand, n_neg, rng)
        state = plist[0].prepare(snap, case.user) if hasattr(plist[0], "prepare") else None
        for p, a in zip(plist, acc):
            row, yy, zz = _user_metrics(p.logits_all(snap, case.user, state), case, cand, pos, neg, k)
            a["rows"].append(row)
            a["y"].append(yy)
            a["z"].append(zz)
    out = []
    for p, a in zip(plist, acc):
        per_user = pd.DataFrame(a["rows"])
        y_all, z_all = np.concatenate(a["y"]), np.concatenate(a["z"])
        summary = {"predicteur": p.name, "split": split, "utilisateurs": len(per_user),
                   "auc_global": roc_auc_score(y_all, z_all),
                   "ap_global": average_precision_score(y_all, z_all)}
        for col in per_user.columns:
            if col not in ("user", "n_pos", "n_cand"):
                summary[col] = float(per_user[col].mean())
        out.append((summary, per_user))
    return out[0] if single else out
