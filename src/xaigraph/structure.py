"""Étape 7 : la qualité des explications dépend-elle de la structure du graphe ?

On répète le protocole de l'étape 6 sur des graphes dont on fait varier une caractéristique
à la fois : densité, structure communautaire, bruit, hétérogénéité des degrés, taille.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from . import parallel, training
from .evaluation import PopularityPredictor, evaluate
from .experiments import LIGHT_EXPLAINERS, default_config, explanation_experiment
from .protocol import Dataset
from .synthetic import add_noise, make_synthetic, sparsify

BASE = dict(n_users=400, n_items=600, avg_deg=20.0, n_comm=8, mixing=0.2, pop_exponent=0.8, noise=0.0)

# Chaque famille fait varier un seul paramètre autour de la configuration de base.
FAMILIES = {
    "densite": ("avg_deg", (8.0, 12.0, 20.0, 40.0, 80.0)),
    "communautes": ("mixing", (0.0, 0.2, 0.5, 0.8, 1.0)),
    "bruit": ("noise", (0.0, 0.1, 0.25, 0.5, 1.0)),
    "hubs": ("pop_exponent", (0.0, 0.4, 0.8, 1.2)),
    "taille": ("n_users", (200, 400, 800, 1600)),
}
FAMILIES_LIGHT = {
    "densite": ("avg_deg", (8.0, 20.0, 60.0)),
    "communautes": ("mixing", (0.0, 0.5, 1.0)),
    "bruit": ("noise", (0.0, 0.5, 1.0)),
}

# Boîte noire utilisée sur les graphes synthétiques : la configuration hétérogène (les arêtes
# d'attribut sont lues avec un poids 0,25), pour qu'elle lise les mêmes arêtes que le modèle transparent.
FASTRP_SYNTH = dict(dim=128, iter_weights=(0.0, 1.0, 1.0), norm_strength=0.5,
                    type_weights=(1.0, 0.25, 0.25, 0.25), degree_feats=True, C=1.0)


def synthetic_grid(families: dict | None = None, seeds=(0, 1, 2)) -> list[dict]:
    tasks = []
    for family, (param, values) in (families or FAMILIES).items():
        for value in values:
            for seed in seeds:
                params = {**BASE, param: value, "seed": seed}
                if param == "n_users":
                    params["n_items"] = int(1.5 * value)
                tasks.append({"family": family, "param": param, "value": value, "params": params})
    return tasks


def fit_models(ds: Dataset, fastrp_params: dict | None = None) -> dict:
    path = training.fit_path(ds, "rw")
    path.name = "chemins"
    frp = training.fit_fastrp(ds, **(fastrp_params or FASTRP_SYNTH))
    frp.name = "fastrp"
    return {"chemins": path, "fastrp": frp}


def study_dataset(ds: Dataset, models: dict, cfg: dict, n_jobs: int = 1,
                  max_users: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame, list[dict]]:
    """Qualité des prédicteurs et expérience d'explication sur un jeu de données."""
    quality = []
    for pred in [PopularityPredictor(), *models.values()]:
        summary = evaluate(pred, ds, "test")[0]
        quality.append({"dataset": ds.name, **summary})
    rows, insts = [], []
    for name in models:
        r, i = explanation_experiment(ds, models, name, "test", cfg, n_jobs=n_jobs, max_users=max_users)
        rows.append(r)
        insts.append(i)
    return pd.concat(rows, ignore_index=True), pd.concat(insts, ignore_index=True), quality


def config_id(params: dict) -> str:
    """Identifiant d'une configuration du générateur, indépendant de la famille et de la graine."""
    keys = ("n_users", "n_items", "avg_deg", "n_comm", "mixing", "pop_exponent", "noise")
    return "-".join(f"{k}={params[k]:g}" for k in keys)


def distinct(df: pd.DataFrame) -> pd.DataFrame:
    """Retire les copies d'une même configuration recopiée dans plusieurs familles (la configuration
    de base figure dans chacune) : à utiliser pour toute statistique calculée sur l'ensemble des graphes."""
    if "config" not in df.columns:
        return df
    keys = [c for c in ("config", "seed", "model", "predicteur", "user", "movie", "explainer", "k") if c in df.columns]
    return df.drop_duplicates(subset=keys)


def _synthetic_task(task: dict):
    t0 = time.perf_counter()
    params, cfg = task["params"], task["cfg"]
    config = config_id(params)
    ds = make_synthetic(**params, name=f"synth-{config}-s{params['seed']}")
    models = fit_models(ds)
    rows, inst, quality = study_dataset(ds, models, cfg, n_jobs=1)
    g = ds.graph
    hist = g.ts < 0.5
    likes = hist & (g.etype == 0)
    desc = {"config": config, "seed": params["seed"], "edges": int(likes.sum()),
            "density": float(likes.sum() / (params["n_users"] * params["n_items"])),
            "seconds": round(time.perf_counter() - t0, 1)}
    for frame in (rows, inst):
        for k, v in desc.items():
            frame[k] = v
    return rows, inst, [{**desc, **q} for q in quality]


def synthetic_study(families: dict | None = None, seeds=(0, 1, 2), n_jobs: int | None = None,
                    top_n: int = 2, explainers=LIGHT_EXPLAINERS):
    """Lance l'étude sur la grille de graphes synthétiques (un processus par graphe).

    Une configuration commune à plusieurs familles (la configuration de base) n'est calculée
    qu'une fois ; ses résultats sont recopiés dans chaque famille avec la même colonne `config`."""
    cfg = default_config(explainers=explainers, top_n=top_n, robust_samples=0)
    grid = synthetic_grid(families, seeds)
    key = lambda t: (config_id(t["params"]), t["params"]["seed"])
    unique = {}
    for t in grid:
        unique.setdefault(key(t), t)
    out = parallel.pmap(_synthetic_task, [{"params": t["params"], "cfg": cfg} for t in unique.values()],
                        n_jobs=n_jobs)
    done = dict(zip(unique, out))
    rows, inst, quality = [], [], []
    for t in grid:
        r, i, q = done[key(t)]
        label = {"family": t["family"], "param": t["param"], "value": t["value"],
                 "dataset": f"synth-{t['family']}-{t['value']}-s{t['params']['seed']}"}
        rows.append(r.assign(**label))
        inst.append(i.assign(**label))
        quality += [{**x, **label} for x in q]
    return pd.concat(rows, ignore_index=True), pd.concat(inst, ignore_index=True), pd.DataFrame(quality)


def noise_purity(ds: Dataset, model, k: int = 3, top_n: int = 2, seed: int = 0) -> pd.DataFrame:
    """Sur un graphe bruité : part des explications qui citent une arête de bruit, comparée à la
    part d'arêtes de bruit dans l'espace de recherche (taux de base)."""
    from .evaluation import eligible_cases
    from .explainers import run_explainer
    from .instance import ModelView, make_instance

    noise = ds.meta["noise_edge"]
    rng = np.random.default_rng(seed)
    rows = []
    for case, snap, cand, _pos in eligible_cases(ds, "test"):
        z = model.logits_all(snap, case.user)
        for m in cand[np.argsort(-z[cand], kind="stable")[:top_n]]:
            inst = make_instance(model, case, int(m), snap, cand, evaluate=False)
            if len(inst.paths) == 0:
                continue
            mv = ModelView(model, inst)
            base = float(noise[inst.C].mean())
            for name in ("aleatoire", "chemins_topk", "voisins", "voisins_film", "faisceaux"):
                e = run_explainer(name, inst, mv, k, rng).edges
                rows.append({"explainer": name, "cite_du_bruit": float(noise[e].any()),
                             "part_aretes_bruit": float(noise[e].mean()), "taux_de_base": base})
    return pd.DataFrame(rows)


def noise_study(ds: Dataset, fracs=(0.25, 0.5, 1.0), seed: int = 0, verbose: bool = True) -> pd.DataFrame:
    """Les explications s'appuient-elles sur les arêtes de bruit ajoutées à MovieLens ?"""
    out = []
    for f in fracs:
        noisy = add_noise(ds, f, seed)
        model = training.fit_path(noisy, "rw")
        t = noise_purity(noisy, model).groupby("explainer").mean().reset_index()
        t.insert(0, "bruit", f)
        out.append(t)
        if verbose:
            print(t.round(3).to_string(index=False))
    return pd.concat(out, ignore_index=True)


def movielens_variants(ds: Dataset, keep_fracs=(0.25, 0.5, 0.75), noise_fracs=(0.25, 0.5, 1.0),
                       seed: int = 0) -> list[tuple[dict, Dataset]]:
    """Variantes de MovieLens : graphe moins dense (sous-échantillonnage) ou plus bruité."""
    out = [({"family": "densite", "param": "keep_frac", "value": 1.0}, ds)]
    for f in keep_fracs:
        out.append(({"family": "densite", "param": "keep_frac", "value": f}, sparsify(ds, f, seed)))
    for f in noise_fracs:
        out.append(({"family": "bruit", "param": "noise_frac", "value": f}, add_noise(ds, f, seed)))
    return out


def movielens_structure_study(ds: Dataset, fastrp_params: dict, n_jobs: int | None = None,
                              max_users: int | None = None, top_n: int = 2,
                              explainers=LIGHT_EXPLAINERS, verbose: bool = True, **variant_kw):
    """Réentraîne les deux prédicteurs sur chaque variante puis mesure les explications."""
    cfg = default_config(explainers=explainers, top_n=top_n, robust_samples=0)
    all_rows, all_inst, all_quality = [], [], []
    for desc, variant in movielens_variants(ds, **variant_kw):
        t0 = time.perf_counter()
        models = fit_models(variant, fastrp_params)
        rows, inst, quality = study_dataset(variant, models, cfg, n_jobs=n_jobs or parallel.default_jobs(),
                                            max_users=max_users)
        likes = int((variant.graph.etype == 0).sum())
        desc = {**desc, "edges": likes, "seconds": round(time.perf_counter() - t0, 1)}
        for frame in (rows, inst):
            for k, v in desc.items():
                frame[k] = v
        all_rows.append(rows)
        all_inst.append(inst)
        all_quality += [{**desc, **q} for q in quality]
        if verbose:
            print(f"[structure] {variant.name} : {likes} LIKES, {len(inst)} instances, {desc['seconds']} s")
    return (pd.concat(all_rows, ignore_index=True), pd.concat(all_inst, ignore_index=True),
            pd.DataFrame(all_quality))
