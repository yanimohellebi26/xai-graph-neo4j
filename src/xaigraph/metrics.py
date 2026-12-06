"""Qualité d'une explication (étape 5) : fidélité, compacité, stabilité, lisibilité, coût.

Fidélité par intervention sur le graphe, relativement à l'espace de recherche C(u, m)
(union des arêtes de tous les chemins u - m1 - x - m) :
  - nécessité  (Fid+) : f(G) - f(G \\ S)          on retire l'explication ;
  - suffisance (Fid-) : f(G) - f((G \\ C) U S)    on ne garde que l'explication parmi C.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .explainers import Explanation, run_explainer
from .instance import TOP_N, Instance, ModelView, make_instance

READABLE_MAX_UNITS = 7     # "nombre magique" de Miller (7 +/- 2) : seuil de lisibilité retenu


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -50, 50)))


def evaluate_explanation(inst: Instance, mv: ModelView, expl: Explanation) -> dict:
    """Mesures brutes : logit et rang de m après retrait de S, puis avec S seul parmi C."""
    out = {}
    out["logit_minus"], out["rank_minus"] = mv.logit_rank(inst.snap.without(expl.edges))
    out["logit_only"], out["rank_only"] = mv.logit_rank(inst.snap.restricted(inst.C, expl.edges))
    if expl.strict_edges is not None and expl.strict_edges.size:
        out["logit_strict"], out["rank_strict"] = mv.logit_rank(inst.snap.without(expl.strict_edges))
    else:
        out["logit_strict"], out["rank_strict"] = np.nan, np.nan
    return out


def comprehensibility(inst: Instance, expl: Explanation) -> dict:
    """Indicateurs de taille et de lisibilité (approximations sans étude utilisateur)."""
    g, p, idx = inst.snap.g, inst.paths, expl.path_idx
    nodes = np.unique(np.concatenate([g.src[expl.edges], g.dst[expl.edges]])) if expl.edges.size else []
    inter = np.concatenate([p.m1[idx], p.x[idx]]) if idx.size else np.zeros(0, np.int64)
    total_w = p.w.sum()
    return {
        "n_units": len(expl.units),
        "n_edges": int(expl.edges.size),
        "n_nodes": int(len(nodes)),
        "n_rel_types": int(np.unique(g.etype[expl.edges]).size) if expl.edges.size else 0,
        "n_meta": int(np.unique(p.meta[idx]).size) if idx.size else 0,
        "n_paths_covered": int(idx.size),
        "weight_coverage": float(p.w[idx].sum() / total_w) if total_w > 0 else 0.0,
        "hub_degree": float(np.median(inst.snap.deg[inter])) if inter.size else np.nan,
        "readable": int(len(expl.units) <= READABLE_MAX_UNITS),
    }


def jaccard(a, b) -> float:
    a, b = set(a), set(b)
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def stability_block(inst: Instance, pred, runs: list, rng: np.random.Generator,
                    fracs=(0.01, 0.02, 0.05), reps: int = 3) -> dict:
    """Stabilité : indice de Jaccard entre l'explication d'origine et celle recalculée après
    retrait aléatoire d'une fraction des arêtes du graphe (GNNX-Bench utilise le même indice).

    `runs` : liste de (clé, nom, k, kwargs, explication d'origine). Les graphes perturbés
    sont partagés par tous les explicateurs. Retourne {clé: {stab_edges_1: ..., ...}}.
    """
    acc = {key: {} for key, *_ in runs}
    for frac in fracs:
        tag = f"{int(round(frac * 100))}"
        je = {key: [] for key, *_ in runs}
        ju = {key: [] for key, *_ in runs}
        for _ in range(reps):
            snap2 = inst.snap.dropout(frac, rng)
            inst2 = make_instance(pred, inst.case, inst.m, snap2, inst.cand, state=inst.state,
                                  evaluate=False)
            inst2.logit = inst.logit
            for key, name, k, kwargs, expl in runs:
                if len(inst2.paths) == 0:
                    je[key].append(0.0)
                    ju[key].append(0.0)
                    continue
                expl2 = run_explainer(name, inst2, ModelView(pred, inst2), k, rng, **kwargs)
                je[key].append(jaccard(expl.edges.tolist(), expl2.edges.tolist()))
                ju[key].append(jaccard(expl.units, expl2.units))
        for key in acc:
            acc[key][f"stab_edges_{tag}"] = float(np.mean(je[key]))
            acc[key][f"stab_units_{tag}"] = float(np.mean(ju[key]))
    return acc


def robust_fidelity(inst: Instance, mv: ModelView, expl: Explanation, rng: np.random.Generator,
                    alphas_plus=(0.1, 0.5), alphas_minus=(0.5, 0.9), n_samples: int = 20) -> dict:
    """Fidélité robuste (Zheng et al., ICLR 2024), pour limiter le décalage de distribution.

    Fid_{a1,+} : on ne retire que chaque arête de l'explication avec probabilité a1 ;
    Fid_{a2,-} : on garde l'explication et chaque arête de C hors explication avec probabilité a2.
    (a1 = 1 et a2 = 0 redonnent Fid+ et Fid-.) Moyenne sur `n_samples` tirages, en probabilité."""
    p0 = sigmoid(inst.logit)
    S = np.asarray(expl.edges, dtype=np.int64)
    rest = np.setdiff1d(inst.C, S)
    out = {}
    for a in alphas_plus:
        drops = []
        for _ in range(n_samples):
            removed = S[rng.random(S.size) < a]
            drops.append(p0 - sigmoid(mv.logit(inst.snap.without(removed))) if removed.size else 0.0)
        out[f"rfid_plus_{int(round(a * 100))}"] = float(np.mean(drops))
    for a in alphas_minus:
        drops = []
        for _ in range(n_samples):
            kept = np.concatenate([S, rest[rng.random(rest.size) < a]])
            drops.append(p0 - sigmoid(mv.logit(inst.snap.restricted(inst.C, kept))))
        out[f"rfid_minus_{int(round(a * 100))}"] = float(np.mean(drops))
    return out


def characterization(fid_plus: float, fid_minus: float, w_plus: float = 0.5, w_minus: float = 0.5) -> float:
    """Score de caractérisation (GraphFramEx) : moyenne harmonique pondérée de Fid+ et 1 - Fid-."""
    a, b = float(np.clip(fid_plus, 0, 1)), float(np.clip(1.0 - fid_minus, 0, 1))
    if a <= 0 or b <= 0:
        return 0.0
    return (w_plus + w_minus) / (w_plus / a + w_minus / b)


SHARE_BOUNDS = (-1.0, 2.0)   # bornes appliquées aux parts d'effet avant de les moyenner


def add_derived(df: pd.DataFrame, top_n: int = TOP_N) -> pd.DataFrame:
    """Ajoute les métriques dérivées des mesures brutes (probabilités, parts d'effet, bascules).

    Les parts (`nec_share`, `suf_share`) sont bornées à SHARE_BOUNDS pour que quelques valeurs
    extrêmes ne dominent pas les moyennes ; `nec_raw` et `suf_raw` conservent les valeurs brutes.
    Elles ne sont définies que si l'effet total des chemins est positif : quand retirer tous les
    chemins ne fait pas baisser le score, « la part de l'effet portée par l'explication » n'a pas
    de sens (valeur manquante, exclue des moyennes et comptée comme un échec du critère en parts)."""
    df = df.copy()
    p = sigmoid(df["logit"])
    df["proba"] = p
    df["fid_plus"] = p - sigmoid(df["logit_minus"])
    df["fid_minus"] = p - sigmoid(df["logit_only"])
    df["fid_plus_strict"] = p - sigmoid(df["logit_strict"])
    effect = (df["logit"] - df["logit_noC"]).where(lambda s: s > 1e-9)
    df["nec_raw"] = (df["logit"] - df["logit_minus"]) / effect
    df["suf_raw"] = (df["logit_only"] - df["logit_noC"]) / effect
    df["nec_share"] = df["nec_raw"].clip(*SHARE_BOUNDS)
    df["suf_share"] = df["suf_raw"].clip(*SHARE_BOUNDS)
    df["nec_share_strict"] = ((df["logit"] - df["logit_strict"]) / effect).clip(*SHARE_BOUNDS)
    df["flip_plus"] = (df["rank_minus"] > top_n).astype(float)
    df["flip_strict"] = (df["rank_strict"] > top_n).where(df["rank_strict"].notna()).astype(float)
    df["kept_only"] = (df["rank_only"] <= top_n).astype(float)
    df["charact"] = [characterization(a, b) for a, b in zip(df["fid_plus"], df["fid_minus"])]
    return df
