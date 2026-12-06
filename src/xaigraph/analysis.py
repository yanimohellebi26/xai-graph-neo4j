"""Analyse des résultats : tableaux de synthèse, intervalles de confiance, compromis."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .config import RESULTS_DIR
from .metrics import add_derived, characterization

LABELS = {
    "aleatoire": "Chemins aléatoires",
    "chemins_topk": "Top-k chemins (pénalité hubs)",
    "chemins_topk_aa": "Top-k chemins (Adamic-Adar)",
    "exact": "Top-k chemins (contribution exacte)",
    "voisins": "Voisins de l'utilisateur",
    "voisins_film": "Voisins du film",
    "faisceaux": "Faisceaux par film aimé",
    "meta_chemins": "Méta-chemins",
    "occlusion": "Occlusion (guidée par le modèle)",
    "contrefactuel": "Contrefactuel glouton",
}
MODEL_LABELS = {"chemins": "Transparent (chemins)", "fastrp": "Boîte noire FastRP",
                "fastrp_het": "Boîte noire FastRP hétérogène"}

MEAN_COLS = ["n_units", "n_edges", "n_paths_covered", "weight_coverage", "fid_plus", "fid_minus",
             "fid_plus_strict", "nec_share", "suf_share", "nec_share_strict", "flip_plus", "flip_strict",
             "kept_only", "readable", "n_meta", "n_rel_types", "hub_degree", "cost_ms", "cost_calls",
             "stab_units_1", "stab_units_2", "stab_units_5", "stab_edges_1", "stab_edges_2",
             "stab_edges_5", "rfid_plus_10", "rfid_plus_50", "rfid_minus_50", "rfid_minus_90",
             "cf_flipped"]


def load_explanations(tag: str = "movielens", split: str = "test",
                      models=("chemins", "fastrp", "fastrp_het")) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Charge les résultats de l'étape 6 (toutes les explications, toutes les instances)."""
    base = RESULTS_DIR / tag
    rows = pd.concat([pd.read_parquet(base / f"explications_{m}_{split}.parquet") for m in models],
                     ignore_index=True)
    inst = pd.concat([pd.read_csv(base / f"instances_{m}_{split}.csv") for m in models],
                     ignore_index=True)
    return add_derived(rows), inst


def summarize(df: pd.DataFrame, by=("model", "explainer", "k")) -> pd.DataFrame:
    """Moyennes par groupe + score de caractérisation calculé sur les moyennes (GraphFramEx)."""
    by = list(by)
    cols = [c for c in MEAN_COLS if c in df.columns]
    out = df.groupby(by, sort=True)[cols].mean()
    out.insert(0, "n", df.groupby(by).size())
    out["charact"] = [characterization(a, b) for a, b in zip(out["fid_plus"], out["fid_minus"])]
    nec = out["nec_share"].clip(0, 1)
    suf = out["suf_share"].clip(0, 1)
    out["equilibre"] = np.where((nec > 0) & (suf > 0), 2 * nec * suf / (nec + suf).replace(0, np.nan), 0.0)
    return out.reset_index()


def bootstrap_ci(df: pd.DataFrame, metric: str, by=("model", "explainer", "k"), cluster: str = "user",
                 n_boot: int = 500, seed: int = 0) -> pd.DataFrame:
    """Intervalle de confiance à 95 % par rééchantillonnage des utilisateurs (les instances d'un
    même utilisateur ne sont pas indépendantes)."""
    rng = np.random.default_rng(seed)
    rows = []
    for key, grp in df.groupby(list(by), sort=True):
        per = grp.groupby(cluster)[metric].agg(["sum", "count"])
        s, c = per["sum"].to_numpy(), per["count"].to_numpy()
        idx = rng.integers(0, len(per), size=(n_boot, len(per)))
        means = s[idx].sum(1) / np.maximum(c[idx].sum(1), 1)
        lo, hi = np.nanpercentile(means, [2.5, 97.5])
        key = key if isinstance(key, tuple) else (key,)
        rows.append({**dict(zip(by, key)), metric: grp[metric].mean(), f"{metric}_lo": lo, f"{metric}_hi": hi})
    return pd.DataFrame(rows)


def instance_overview(inst: pd.DataFrame) -> pd.DataFrame:
    """Portrait des prédictions expliquées : redondance, effet total des chemins."""
    def one(g):
        e = g[g["explained"] == 1]
        return pd.Series({
            "instances": len(g), "expliquees": float(g["explained"].mean()),
            "vraies_positives": float(g["is_hit"].mean()),
            "chemins_mediane": float(e["n_paths"].median()), "chemins_p90": float(e["n_paths"].quantile(0.9)),
            "n_eff_mediane": float(e["n_eff"].median()), "n_eff_p10": float(e["n_eff"].quantile(0.1)),
            "aretes_candidates_mediane": float(e["n_cand_edges"].median()),
            "films_ancres_mediane": float(e["n_anchors"].median()),
            "proba_mediane": float((1 / (1 + np.exp(-e["logit"]))).median()),
            "proba_sans_chemins_mediane": float((1 / (1 + np.exp(-e["logit_noC"]))).median()),
            "sort_du_top10_sans_chemins": float((e["rank_noC"] > 10).mean()),
        })
    return inst.groupby("model").apply(one, include_groups=False).reset_index()


def tradeoff_table(summary: pd.DataFrame, model: str, ks=(1, 3, 7)) -> pd.DataFrame:
    """Tableau compact fidélité / taille / stabilité / coût pour un modèle."""
    s = summary[(summary["model"] == model) & (summary["k"].isin(ks) | (summary["explainer"] == "contrefactuel"))]
    cols = ["explainer", "k", "n_units", "n_edges", "nec_share", "suf_share", "equilibre", "fid_plus",
            "fid_minus", "charact", "flip_plus", "kept_only", "stab_units_5", "cost_ms", "cost_calls"]
    out = s[[c for c in cols if c in s.columns]].copy()
    out["explainer"] = out["explainer"].map(LABELS).fillna(out["explainer"])
    return out


def share_sensitivity(rows: pd.DataFrame, pairs=(("aleatoire", 3), ("chemins_topk", 3), ("voisins", 3),
                                                  ("faisceaux", 3), ("meta_chemins", 1))) -> pd.DataFrame:
    """Sensibilité des parts d'effet à leur bornage : moyenne bornée (celle des tableaux), moyenne
    brute, médiane, et proportion de valeurs touchées par les bornes."""
    from .metrics import SHARE_BOUNDS

    lo, hi = SHARE_BOUNDS
    out = []
    for explainer, k in pairs:
        for model, g in rows[(rows["explainer"] == explainer) & (rows["k"] == k)].groupby("model", sort=False):
            for measure, raw in (("necessite", "nec_raw"), ("suffisance", "suf_raw")):
                v = g[raw].dropna()
                out.append({"model": model, "explainer": explainer, "k": k, "mesure": measure,
                            "moyenne_bornee": v.clip(lo, hi).mean(), "moyenne_brute": v.mean(),
                            "mediane": v.median(), "q25": v.quantile(0.25), "q75": v.quantile(0.75),
                            "part_bornee": ((v < lo) | (v > hi)).mean(), "maximum": v.max()})
    return pd.DataFrame(out)


SEED_MEASURES = (
    ("aleatoire", 3, "nec_share"), ("aleatoire", 3, "suf_share"),
    ("chemins_topk", 3, "nec_share"), ("chemins_topk", 3, "suf_share"),
    ("chemins_topk", 3, "flip_plus"), ("chemins_topk", 3, "kept_only"),
    ("voisins", 3, "nec_share"), ("faisceaux", 1, "flip_plus"),
    ("faisceaux", 3, "nec_share"), ("faisceaux", 3, "suf_share"),
    ("faisceaux", 3, "flip_plus"), ("faisceaux", 3, "kept_only"),
    ("meta_chemins", 1, "nec_share"), ("meta_chemins", 1, "flip_plus"), ("meta_chemins", 1, "kept_only"),
)


def seed_sensitivity(rows: pd.DataFrame, inst: pd.DataFrame, quality: pd.DataFrame,
                     coefficients: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Robustesse aux tirages : une ligne par (modèle, graine, mesure), puis le résumé entre graines
    (moyenne, écart-type, extrêmes, valeur de la graine 0, qui est celle de l'étude principale)."""
    out = []
    for (model, seed), q in quality.groupby(["model", "graine"], sort=False):
        out.append({"model": model, "graine": seed, "mesure": "auc_test", "valeur": float(q["auc_global"].iloc[0])})
        out.append({"model": model, "graine": seed, "mesure": "hit10_test", "valeur": float(q["hit@10"].iloc[0])})
    pairs = {(m, s): set(zip(g["user"], g["movie"])) for (m, s), g in inst.groupby(["model", "graine"], sort=False)}
    for (model, seed), g in inst.groupby(["model", "graine"], sort=False):
        out.append({"model": model, "graine": seed, "mesure": "n_eff_mediane", "valeur": float(g["n_eff"].median())})
        ref = pairs.get((model, 0))
        if ref:
            out.append({"model": model, "graine": seed, "mesure": "instances_communes",
                        "valeur": len(pairs[(model, seed)] & ref) / len(ref)})
    for (model, seed), g in rows.groupby(["model", "graine"], sort=False):
        for explainer, k, metric in SEED_MEASURES:
            sel = g[(g["explainer"] == explainer) & (g["k"] == k)]
            if len(sel):
                out.append({"model": model, "graine": seed, "mesure": f"{explainer}_{k}_{metric}",
                            "valeur": float(sel[metric].mean())})
    if coefficients is not None:
        for _, r in coefficients.iterrows():
            for name in coefficients.columns.drop("graine"):
                out.append({"model": "chemins", "graine": int(r["graine"]), "mesure": f"beta_{name}",
                            "valeur": float(r[name])})
    long = pd.DataFrame(out)
    summary = long.groupby(["model", "mesure"], sort=False)["valeur"].agg(
        moyenne="mean", ecart_type="std", minimum="min", maximum="max", graines="count").reset_index()
    ref = long[long["graine"] == 0].set_index(["model", "mesure"])["valeur"]
    summary["graine_0"] = [ref.get((m, x), np.nan) for m, x in zip(summary["model"], summary["mesure"])]
    return long, summary


def save_table(df: pd.DataFrame, name: str, sub: str = "tables", decimals: int = 4) -> Path:
    path = RESULTS_DIR / sub
    path.mkdir(parents=True, exist_ok=True)
    df.round(decimals).to_csv(path / f"{name}.csv", index=False)
    return path / f"{name}.csv"
