"""Étapes du projet sous forme de fonctions (utilisées par les scripts et par le notebook)."""
from __future__ import annotations

import json
import pickle
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import training
from .config import CACHE_DIR, RESULTS_DIR
from .evaluation import PopularityPredictor, RandomPredictor, evaluate
from .predictors import PathPredictor
from .protocol import Dataset

MODELS_FILE = CACHE_DIR / "models.pkl"

_CF_ONLY = (1.0, 0.0, 0.0, 0.0)          # relations LIKES seules
_HET_25 = (1.0, 0.25, 0.25, 0.25)        # relations de contenu pondérées à 0,25
FASTRP_NAME = "fastrp (LIKES seules) + rég. logistique"
FASTRP_HET_NAME = "fastrp hétérogène + rég. logistique"


def full_grid() -> list[dict]:
    """Grille FastRP complète (20 configurations) + deux références sans degré."""
    grid = training.fastrp_configs(
        dims=(128,), iter_weights=((1.0, 1.0, 1.0), (0.0, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0)),
        norm_strengths=(0.0, 0.5), type_weights=(_CF_ONLY, _HET_25, None), degree_feats=(True,))
    grid += training.fastrp_configs(dims=(128,), type_weights=(_HET_25, None), degree_feats=(False,))
    return grid


def quick_grid() -> list[dict]:
    """Grille réduite : les deux finalistes de la grille complète (collaboratif seul, hétérogène)."""
    return training.fastrp_configs(dims=(128,), iter_weights=((0.0, 1.0, 1.0),), norm_strengths=(0.5,),
                                   type_weights=(_CF_ONLY, _HET_25), degree_feats=(True,))


def _out(sub: str) -> Path:
    path = RESULTS_DIR / sub
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_models(models: dict, path: Path = MODELS_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as fh:
        pickle.dump(models, fh)


def load_models(path: Path = MODELS_FILE) -> dict:
    with open(path, "rb") as fh:
        return pickle.load(fh)


def explanation_study(ds: Dataset, models: dict | None = None, split: str = "test",
                      names=("chemins", "fastrp", "fastrp_het"), cfg: dict | None = None,
                      n_jobs: int | None = None, max_users: int | None = None,
                      tag: str = "movielens", verbose: bool = True) -> dict:
    """Étape 6 : explique les recommandations de chaque modèle et mesure les explications.

    Écrit results/<tag>/explications_<modèle>_<split>.parquet et instances_<modèle>_<split>.csv."""
    from .experiments import explanation_experiment

    models = models or load_models()
    out = _out(tag)
    res = {}
    for name in names:
        t0 = time.perf_counter()
        rows, inst = explanation_experiment(ds, models, name, split, cfg, n_jobs, max_users)
        rows.to_parquet(out / f"explications_{name}_{split}.parquet", index=False)
        inst.to_csv(out / f"instances_{name}_{split}.csv", index=False)
        res[name] = (rows, inst)
        if verbose:
            print(f"[explications] {name}/{split} : {len(inst)} instances, {len(rows)} explications "
                  f"en {time.perf_counter() - t0:.0f} s")
    return res


def structure_study_synthetic(light: bool = False, seeds=(0, 1, 2), n_jobs: int | None = None,
                              verbose: bool = True) -> dict:
    """Étape 7 (a) : grille de graphes synthétiques à structure contrôlée."""
    from . import structure

    out = _out("structure")
    t0 = time.perf_counter()
    families = structure.FAMILIES_LIGHT if light else structure.FAMILIES
    rows, inst, quality = structure.synthetic_study(families, seeds, n_jobs,
                                                    top_n=1 if light else 2)
    rows.to_parquet(out / "synth_explications.parquet", index=False)
    inst.to_parquet(out / "synth_instances.parquet", index=False)
    quality.to_csv(out / "synth_qualite.csv", index=False)
    if verbose:
        print(f"[structure] synthétique : {quality[['family', 'value', 'seed']].drop_duplicates().shape[0]} "
              f"graphes, {len(inst)} instances en {time.perf_counter() - t0:.0f} s")
    return {"rows": rows, "instances": inst, "quality": quality}


def structure_study_movielens(ds: Dataset, light: bool = False, n_jobs: int | None = None,
                              max_users: int | None = None, verbose: bool = True) -> dict:
    """Étape 7 (b) : MovieLens rendu moins dense (sous-échantillonnage) ou plus bruité."""
    from . import structure

    out = _out("structure")
    info = json.loads((_out("predicteurs") / "choix.json").read_text(encoding="utf-8"))
    kw = dict(keep_fracs=(0.5,), noise_fracs=(0.5,)) if light else {}
    rows, inst, quality = structure.movielens_structure_study(
        ds, info["fastrp"], n_jobs=n_jobs, max_users=max_users, top_n=1 if light else 2,
        verbose=verbose, **kw)
    rows.to_parquet(out / "ml_explications.parquet", index=False)
    inst.to_parquet(out / "ml_instances.parquet", index=False)
    quality.to_csv(out / "ml_qualite.csv", index=False)
    return {"rows": rows, "instances": inst, "quality": quality}


def path_importance_study(ds: Dataset, models: dict | None = None,
                          names=("chemins", "fastrp", "fastrp_het"), n_jobs: int | None = None,
                          max_users: int | None = None, max_paths: int = 600, tag: str = "movielens",
                          verbose: bool = True) -> pd.DataFrame:
    """Les poids structurels des chemins reflètent-ils leur importance pour chaque modèle ?"""
    from .experiments import path_importance_experiment

    models = models or load_models()
    frames = [path_importance_experiment(ds, models, name, "test", max_paths, n_jobs, max_users)
              for name in names]
    table = pd.concat(frames, ignore_index=True)
    table.to_csv(_out(tag) / "importance_chemins.csv", index=False)
    if verbose and len(table):
        cols = [c for c in table.columns if c.startswith(("spearman_", "prec10_"))]
        print(table.groupby("model")[["n_paths", *cols]].median().round(3).T.to_string())
    return table


REACH_VARIANTS = {
    "portee 2 (poids 1,1)": (1.0, 1.0),
    "portee 3 (poids 1,1,1)": (1.0, 1.0, 1.0),
    "portee 3 (poids 0,1,1)": (0.0, 1.0, 1.0),
    "portee 4 (poids 1,1,1,1)": (1.0, 1.0, 1.0, 1.0),
}


def reach_study(ds: Dataset, n_jobs: int | None = None, max_users: int | None = None,
                variants: dict | None = None, verbose: bool = True) -> dict:
    """Portée du modèle : la fidélité des chemins courts dépend-elle du nombre de sauts lus
    par la boîte noire ? On réentraîne FastRP avec différents poids d'itération."""
    from .experiments import LIGHT_EXPLAINERS, default_config, explanation_experiment, path_importance_experiment

    out = _out("portee")
    info = json.loads((_out("predicteurs") / "choix.json").read_text(encoding="utf-8"))
    cfg = default_config(explainers=LIGHT_EXPLAINERS, top_n=2, robust_samples=0, stability=False)
    quality, rows, inst, imp = [], [], [], []
    for name, weights in (variants or REACH_VARIANTS).items():
        t0 = time.perf_counter()
        hp = {**info["fastrp"], "iter_weights": list(weights)}
        pred = training.fit_fastrp(ds, **hp)
        pred.name = name
        quality.append({"variante": name, **evaluate(pred, ds, "test")[0]})
        models = {name: pred}
        r, i = explanation_experiment(ds, models, name, "test", cfg, n_jobs, max_users)
        rows.append(r)
        inst.append(i)
        imp.append(path_importance_experiment(ds, models, name, "test", 600, n_jobs, max_users))
        if verbose:
            print(f"[portee] {name} : AUC test {quality[-1]['auc_global']:.3f}, {len(i)} instances, "
                  f"{time.perf_counter() - t0:.0f} s")
    res = {"quality": pd.DataFrame(quality), "rows": pd.concat(rows, ignore_index=True),
           "instances": pd.concat(inst, ignore_index=True), "importance": pd.concat(imp, ignore_index=True)}
    res["quality"].to_csv(out / "qualite.csv", index=False)
    res["rows"].to_parquet(out / "explications.parquet", index=False)
    res["instances"].to_csv(out / "instances.csv", index=False)
    res["importance"].to_csv(out / "importance_chemins.csv", index=False)
    return res


def seed_study(ds: Dataset, seeds=(0, 1, 2, 3, 4), n_jobs: int | None = None,
               max_users: int | None = None, verbose: bool = True) -> dict:
    """Robustesse aux tirages aléatoires. Les deux prédicteurs principaux sont réappris avec
    d'autres graines (tirage des exemples négatifs d'apprentissage pour les deux, projection
    aléatoire pour FastRP), puis une version allégée de l'expérience d'explication est refaite
    sur les utilisateurs de test. La graine 0 redonne les modèles de l'étude principale."""
    from .evaluation import train_matrix
    from .experiments import default_config, explanation_experiment, spec
    from .paths import META_PATHS
    from .predictors import FastRPPredictor

    out = _out("graines")
    info = json.loads((_out("predicteurs") / "choix.json").read_text(encoding="utf-8"))
    explainers = (spec("aleatoire", (3,)), spec("chemins_topk", (3,)), spec("voisins", (3,)),
                  spec("faisceaux", (1, 3)), spec("meta_chemins", (1,)))
    cfg = default_config(explainers=explainers, top_n=3, robust_samples=0, stability=False)
    quality, rows, inst, coefs = [], [], [], []
    for seed in seeds:
        t0 = time.perf_counter()
        path = training.fit_path(ds, info["ponderation_chemins"], seed=seed)
        frp = FastRPPredictor(ds.graph.n, seed=42 + seed, **info["fastrp"])     # 42 : étude principale
        frp.fit(*train_matrix(frp, ds, "train", 4, seed))
        coefs.append({"graine": seed, **dict(zip(META_PATHS, path.beta.tolist()))})
        models = {"chemins": path, "fastrp": frp}
        for name, pred in models.items():
            pred.name = name
            summary = evaluate(pred, ds, "test")[0]
            quality.append({"graine": seed, "model": name,
                            **{k: v for k, v in summary.items() if k not in ("predicteur", "split")}})
            r, i = explanation_experiment(ds, models, name, "test", cfg, n_jobs, max_users)
            rows.append(r.assign(graine=seed))
            inst.append(i.assign(graine=seed))
        if verbose:
            print(f"[graines] graine {seed} : AUC test {quality[-2]['auc_global']:.3f} (chemins), "
                  f"{quality[-1]['auc_global']:.3f} (fastrp), {time.perf_counter() - t0:.0f} s", flush=True)
    res = {"quality": pd.DataFrame(quality), "rows": pd.concat(rows, ignore_index=True),
           "instances": pd.concat(inst, ignore_index=True), "coefficients": pd.DataFrame(coefs)}
    res["quality"].to_csv(out / "qualite.csv", index=False)
    res["rows"].to_parquet(out / "explications.parquet", index=False)
    res["instances"].to_csv(out / "instances.csv", index=False)
    res["coefficients"].to_csv(out / "coefficients.csv", index=False)
    return res


def bundle_control_study(ds: Dataset, models: dict | None = None, names=("chemins", "fastrp"), ks=(1, 3),
                         n_draws: int = 5, n_jobs: int | None = None, max_users: int | None = None,
                         verbose: bool = True) -> pd.DataFrame:
    """Témoins des faisceaux (voir `controls`) : faisceaux au hasard, chemins au hasard de même taille.

    Reprend les prédictions déjà expliquées à l'étape 6 quand leur liste est enregistrée. Écrit
    results/temoins/faisceaux_<modèle>_test.parquet, une ligne par tirage évalué."""
    from .controls import bundle_controls, summarize_controls

    models = models or load_models()
    t0 = time.perf_counter()
    files = {name: RESULTS_DIR / "movielens" / f"instances_{name}_test.csv" for name in names}
    pairs = {name: pd.read_csv(f, usecols=["user", "movie"]) for name, f in files.items() if f.exists()}
    rows = bundle_controls(ds, models, names, "test", ks, n_draws, n_jobs=n_jobs, max_users=max_users, pairs=pairs)
    for name, g in rows.groupby("model"):
        g.to_parquet(_out("temoins") / f"faisceaux_{name}_test.parquet", index=False)
    if verbose:
        n = rows[["model", "user", "movie"]].drop_duplicates().groupby("model").size().to_dict()
        print(f"[temoins] prédictions : {n}, {len(rows)} explications en {time.perf_counter() - t0:.0f} s")
        cols = ["model", "k", "explainer", "n_edges", "aretes_egales", "nec_share", "flip_plus", "kept_only", "flip_strict"]
        print(summarize_controls(rows)[cols].round(3).to_string(index=False))
    return rows


def ranking_study(ds: Dataset, models: dict | None = None, verbose: bool = True) -> pd.DataFrame:
    """Qualité par utilisateur de test des modèles expliqués et de la popularité.

    Écrit results/predicteurs/qualite_par_utilisateur.csv, d'où viennent les écarts appariés."""
    from .evaluation import HEAD_METRICS, paired_gaps

    models = models or load_models()
    frames = [evaluate(pred, ds, "test")[1].assign(predicteur=name)
              for name, pred in (("popularite", PopularityPredictor()), *models.items())]
    table = pd.concat(frames, ignore_index=True)[["predicteur", "user", "n_pos", "n_cand", *HEAD_METRICS]]
    table.to_csv(_out("predicteurs") / "qualite_par_utilisateur.csv", index=False, float_format="%.6g")
    if verbose:
        print(paired_gaps(table).round(4).to_string(index=False))
    return table


def _uses_content(config_json: str) -> bool:
    tw = json.loads(config_json).get("type_weights")
    return tw is None or any(w > 0 for w in tw[1:])


def predictor_study(ds: Dataset, grid: list[dict] | None = None, n_jobs: int | None = None,
                    verbose: bool = True, reuse_selection: bool = False) -> dict:
    """Étape 3 : construit les prédicteurs, mesure leur qualité, sauvegarde les modèles.

    Trois modèles sont conservés : `chemins` (transparent), `fastrp` (meilleure boîte noire en
    validation parmi celles qui ne lisent que les relations LIKES) et `fastrp_het` (meilleure
    boîte noire lisant aussi les relations de contenu)."""
    out = _out("predicteurs")
    t0 = time.perf_counter()
    rows = []

    def record(pred, splits=("valid", "test")):
        for split in splits:
            rows.append(evaluate(pred, ds, split)[0])

    record(RandomPredictor())
    record(PopularityPredictor())

    # Scores de chemins sans apprentissage (chemins collaboratifs seulement).
    for wgt in ("count", "aa", "l3", "rw"):
        p = PathPredictor(wgt)
        p.beta = np.array([1.0, 0.0, 0.0, 0.0, 0.0])
        p.name = f"chemins CF sans apprentissage ({wgt})"
        record(p)

    # Modèle transparent appris : un coefficient positif par méta-chemin.
    path_models = {}
    for wgt in ("aa", "l3", "rw"):
        p = training.fit_path(ds, wgt)
        p.name = f"chemins appris ({wgt})"
        path_models[wgt] = (p, evaluate(p, ds, "valid")[0]["auc_global"])
    best_w = max(path_models, key=lambda w: path_models[w][1])
    for wgt, (p, _) in path_models.items():
        record(p)
    path_model = path_models[best_w][0]
    training.describe_path_model(path_model).to_csv(out / "modele_chemins.csv", index=False)
    if verbose:
        print(f"[predicteurs] modèle transparent retenu : pondération {best_w}")

    # Boîte noire : FastRP + régression logistique, grille évaluée en validation.
    sel_file = out / "selection_fastrp.csv"
    if reuse_selection and sel_file.exists():
        table = pd.read_csv(sel_file)
    else:
        table = training.grid_fastrp(ds, grid or full_grid(), Cs=(0.1, 1.0, 10.0), n_jobs=n_jobs)
        table.to_csv(sel_file, index=False)
    with_degree = table["config"].str.contains('"degree_feats": true')
    content = table["config"].map(_uses_content)
    cf_table = table[~content & with_degree]
    hp = training.best_fastrp_params(cf_table if len(cf_table) else table)
    fastrp = training.fit_fastrp(ds, **hp)
    fastrp.name = FASTRP_NAME
    record(fastrp)
    het_table = table[content & with_degree]
    hp_het = training.best_fastrp_params(het_table if len(het_table) else table)
    fastrp_het = training.fit_fastrp(ds, **hp_het)
    fastrp_het.name = FASTRP_HET_NAME
    record(fastrp_het)
    if verbose:
        print(f"[predicteurs] FastRP (LIKES seules) : {hp}\n[predicteurs] FastRP hétérogène : {hp_het}")

    quality = pd.DataFrame(rows)
    quality.to_csv(out / "qualite.csv", index=False)
    path_model.name, fastrp.name, fastrp_het.name = "chemins", "fastrp", "fastrp_het"
    models = {"chemins": path_model, "fastrp": fastrp, "fastrp_het": fastrp_het}
    save_models(models)
    info = {"ponderation_chemins": best_w, "fastrp": hp, "fastrp_het": hp_het,
            "secondes": round(time.perf_counter() - t0, 1)}
    (out / "choix.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return {"quality": quality, "selection": table, "models": models, "info": info}
