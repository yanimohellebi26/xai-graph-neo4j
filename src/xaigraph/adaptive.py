"""Étape 8 : peut-on guider automatiquement la construction d'une explication ?

Règle proposée : choisir l'unité d'explication la plus fine (chemin, puis faisceau, puis
méta-chemin) et le plus petit k tels que l'explication soit à la fois nécessaire et
suffisante sans dépasser un budget de lisibilité (7 unités). « Nécessaire et suffisante »
se lit de deux façons (voir CRITERIA) : en part de l'effet (>= tau) ou en décision
(le film sort du top 10 sans l'explication, y reste avec elle seule).

Trois variantes :
  - guidée par le modèle   : teste réellement nécessité et suffisance (appels au modèle) ;
  - guidée par la structure : n'utilise que la couverture du poids des chemins (0 appel) ;
  - hybride                : la structure (N_eff) choisit le niveau de départ, le modèle vérifie.
Les règles sont simulées à partir des mesures de l'expérience (étape 6 ou 7).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

LEVELS = ("chemins_topk", "faisceaux", "meta_chemins")
LEVEL_NAMES = {"chemins_topk": "chemins", "faisceaux": "faisceaux", "meta_chemins": "méta-chemins",
               "voisins": "voisins"}
KEYS = ["dataset", "model", "user", "movie"]
FIXED = (("chemins_topk", 3), ("chemins_topk", 7), ("voisins", 3), ("faisceaux", 3), ("meta_chemins", 1))
COLS = ("nec_share", "suf_share", "n_units", "n_edges", "weight_coverage", "flip_plus", "kept_only")
RULE_MODEL, RULE_STRUCT, RULE_ORACLE = "adaptative (modèle)", "adaptative (structure)", "oracle"
RULE_HYBRID = "adaptative (hybride)"
# Deux définitions d'une explication réussie :
#   "parts"    : elle porte au moins tau de l'effet des chemins, en nécessité et en suffisance ;
#   "decision" : la retirer fait sortir le film des 10 recommandations, la garder seule l'y maintient.
CRITERIA = ("parts", "decision")


def _is_success(nec, suf, flip, kept, units, tau: float, budget: int, criterion: str):
    with np.errstate(invalid="ignore"):
        readable = units <= budget
        if criterion == "decision":
            return readable & (flip >= 0.5) & (kept >= 0.5)
        return readable & (nec >= tau) & (suf >= tau)


class _Grid:
    """Mesures rangées en tableaux (instances x explications candidates), dans l'ordre de la règle :
    niveau le plus fin d'abord, k croissant."""

    def __init__(self, df: pd.DataFrame, budget: int):
        missing = [c for c in COLS if c not in df.columns]
        if missing:
            df = df.assign(**{c: np.nan for c in missing})
        keys = [k for k in KEYS if k in df.columns]
        ids = df.groupby(keys, sort=False).ngroup().to_numpy()
        self.index = df.assign(_i=ids).drop_duplicates("_i").sort_values("_i")[
            keys + [c for c in ("n_eff", "n_paths") if c in df.columns]].reset_index(drop=True)
        self.n = len(self.index)
        present = df[["explainer", "k"]].drop_duplicates()
        self.cands = [(lvl, int(k)) for lvl in LEVELS
                      for k in sorted(present.loc[present["explainer"] == lvl, "k"])]
        col = {c: j for j, c in enumerate(self.cands)}
        j = np.array([col.get((e, int(k)), -1) for e, k in zip(df["explainer"], df["k"])])
        keep = j >= 0
        self.data = {}
        for name in COLS:
            arr = np.full((self.n, len(self.cands)), np.nan)
            arr[ids[keep], j[keep]] = df[name].to_numpy()[keep]
            self.data[name] = arr
        self.valid = ~np.isnan(self.data["n_units"]) & (self.data["n_units"] <= budget)
        self.level = np.array([lvl for lvl, _ in self.cands])
        meta = np.where(self.level == "meta_chemins")[0]
        present_meta = ~np.isnan(self.data["n_units"][:, meta])
        # repli : l'explication par méta-chemins la plus complète disponible
        last = present_meta.shape[1] - 1 - np.argmax(present_meta[:, ::-1], axis=1)
        self.fallback = np.where(present_meta.any(axis=1), meta[last], -1)
        self.fixed = {}
        for e, k in FIXED:
            mask = ((df["explainer"] == e) & (df["k"] == k)).to_numpy()
            arr = np.full((self.n, len(COLS)), np.nan)
            arr[ids[mask]] = df.loc[mask, list(COLS)].to_numpy()
            self.fixed[(e, k)] = arr

    def success(self, tau: float, criterion: str = "parts") -> np.ndarray:
        d = self.data
        return self.valid & _is_success(d["nec_share"], d["suf_share"], d["flip_plus"], d["kept_only"],
                                        d["n_units"], tau, np.inf, criterion)

    def pick(self, mask: np.ndarray) -> np.ndarray:
        """Premier candidat satisfaisant `mask` dans l'ordre de la règle, sinon le repli."""
        first = np.argmax(mask, axis=1)
        return np.where(mask.any(axis=1), first, self.fallback)

    def frame(self, rule: str, chosen: np.ndarray, tau: float, budget: int, calls,
              criterion: str = "parts") -> pd.DataFrame:
        rows = np.arange(self.n)
        ok = chosen >= 0
        safe = np.where(ok, chosen, 0)
        out = self.index.copy()
        out["rule"] = rule
        out["level"] = np.where(ok, [LEVEL_NAMES[x] for x in self.level[safe]], "aucun")
        for name in ("n_units", "n_edges", "nec_share", "suf_share", "flip_plus", "kept_only"):
            out[name] = np.where(ok, self.data[name][rows, safe], np.nan)
        out["success"] = _is_success(out["nec_share"], out["suf_share"], out["flip_plus"], out["kept_only"],
                                     out["n_units"], tau, budget, criterion).astype(float)
        out["calls"] = calls
        return out


def _per_model(value, models) -> np.ndarray:
    return np.asarray([value[m] if isinstance(value, dict) else value for m in models], dtype=float)


def _first_success(grid: _Grid, ok: np.ndarray, allowed: np.ndarray):
    """Parcourt les candidats autorisés dans l'ordre : explication retenue et nombre de tests."""
    ok = ok & allowed
    chosen = grid.pick(ok)
    tested = np.cumsum(allowed, axis=1)
    n_tested = np.where(ok.any(axis=1), tested[np.arange(grid.n), np.maximum(chosen, 0)], allowed.sum(axis=1))
    return chosen, n_tested


def _apply(grid: _Grid, tau: float, budget: int, tau_c, criterion: str = "parts",
           n_eff_min=None) -> list[pd.DataFrame]:
    ok = grid.success(tau, criterion)
    frames = []
    # guidée par le modèle : on teste les candidats dans l'ordre jusqu'au premier succès
    chosen, n_tested = _first_success(grid, ok, grid.valid)
    frames.append(grid.frame(RULE_MODEL, chosen, tau, budget, 1 + 2 * n_tested, criterion))
    # hybride : la structure choisit le niveau de départ (pas de chemins isolés quand la prédiction
    # est trop redondante), le modèle vérifie
    if n_eff_min is not None and "n_eff" in grid.index:
        redundant = grid.index["n_eff"].to_numpy() >= _per_model(n_eff_min, grid.index["model"])
        allowed = grid.valid & ~(redundant[:, None] & (grid.level == "chemins_topk")[None, :])
        chosen, n_tested = _first_success(grid, ok, allowed)
        frames.append(grid.frame(RULE_HYBRID, chosen, tau, budget, 1 + 2 * n_tested, criterion))
    # guidée par la structure : premier candidat dont la couverture du poids atteint le seuil
    tc = _per_model(tau_c, grid.index["model"])
    with np.errstate(invalid="ignore"):
        cov = grid.valid & (grid.data["weight_coverage"] >= tc[:, None])
    frames.append(grid.frame(RULE_STRUCT, grid.pick(cov), tau, budget, 0, criterion))
    # oracle : plus petite explication réussie
    units = np.where(ok, grid.data["n_units"], np.inf)
    best = np.argmin(units, axis=1)
    frames.append(grid.frame(RULE_ORACLE, np.where(ok.any(axis=1), best, grid.fallback), tau, budget, 0,
                             criterion))
    return frames


def apply_rules(df: pd.DataFrame, tau: float = 0.5, budget: int = 7, tau_c: float | dict = 0.5,
                fixed=FIXED, criterion: str = "parts", n_eff_min: float | dict | None = None) -> pd.DataFrame:
    """Applique toutes les règles à chaque instance ; une ligne par (instance, règle)."""
    df = df.reset_index(drop=True)
    grid = _Grid(df, budget)
    frames = _apply(grid, tau, budget, tau_c, criterion, n_eff_min)
    for e, k in fixed:
        arr = grid.fixed[(e, k)]
        out = grid.index.copy()
        out["rule"] = f"fixe : {k} {LEVEL_NAMES.get(e, e)}"
        out["level"] = LEVEL_NAMES.get(e, e)
        for j, name in enumerate(COLS):
            if name != "weight_coverage":
                out[name] = arr[:, j]
        out["success"] = _is_success(out["nec_share"], out["suf_share"], out["flip_plus"], out["kept_only"],
                                     out["n_units"], tau, budget, criterion).astype(float)
        out["calls"] = 0
        frames.append(out)
    return pd.concat(frames, ignore_index=True)


def summarize_rules(applied: pd.DataFrame, by=("model", "rule")) -> pd.DataFrame:
    by = list(by)
    # observed=True : seules les modalités présentes comptent, quelle que soit la version de pandas
    # (la valeur par défaut a changé entre pandas 2 et pandas 3 pour les colonnes catégorielles)
    g = applied.groupby(by, sort=False, observed=True)
    out = g.agg(instances=("success", "size"), reussite=("success", "mean"), unites=("n_units", "mean"),
                aretes=("n_edges", "mean"), necessite=("nec_share", "mean"), suffisance=("suf_share", "mean"),
                bascule=("flip_plus", "mean"), maintien=("kept_only", "mean"),
                appels=("calls", "mean")).reset_index()
    levels = applied.pivot_table(index=by, columns="level", values="success", aggfunc="size", fill_value=0,
                                 observed=True)
    levels = levels.div(levels.sum(axis=1), axis=0).add_prefix("part_").reset_index()
    return out.merge(levels, on=by, how="left")


def calibrate_n_eff_min(df: pd.DataFrame, tau: float = 0.5, budget: int = 7, grid=(10, 30, 100, 300),
                        max_rate: float = 0.05, criterion: str = "parts") -> dict:
    """Seuil de redondance de la règle hybride (sur validation) : le plus petit N_eff au-delà duquel
    une explication par chemins isolés réussit dans moins de `max_rate` des cas."""
    g = _Grid(df.reset_index(drop=True), budget)
    paths_ok = (g.success(tau, criterion) & (g.level == "chemins_topk")[None, :]).any(axis=1)
    n_eff = g.index["n_eff"].to_numpy()
    best = {}
    for model in g.index["model"].unique():
        rows = (g.index["model"] == model).to_numpy()
        best[str(model)] = float(grid[-1])
        for n in grid:
            above = rows & (n_eff >= n)
            if above.any() and paths_ok[above].mean() <= max_rate:
                best[str(model)] = float(n)
                break
    return best


DEFAULT_GRID = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)


def sweep_tau_c(df: pd.DataFrame, tau: float = 0.5, budget: int = 7, grid=DEFAULT_GRID,
                criterion: str = "parts") -> pd.DataFrame:
    """Réussite et taille des explications de la règle guidée par la structure, pour chaque
    seuil de couverture : une ligne par (modèle, seuil)."""
    g = _Grid(df.reset_index(drop=True), budget)
    frames = []
    for tc in grid:
        with np.errstate(invalid="ignore"):
            chosen = g.pick(g.valid & (g.data["weight_coverage"] >= tc))
        frames.append(g.frame(RULE_STRUCT, chosen, tau, budget, 0, criterion).assign(tau_c=tc))
    return summarize_rules(pd.concat(frames, ignore_index=True), by=("model", "tau_c"))


def calibrate_tau_c(df: pd.DataFrame, tau: float = 0.5, budget: int = 7, grid=DEFAULT_GRID,
                    tolerance: float = 0.01, criterion: str = "parts") -> dict:
    """Choisit, par modèle, le seuil de couverture (sur validation) : le plus petit seuil dont la
    réussite est à moins de `tolerance` de la meilleure, pour préférer les unités les plus fines."""
    sweep = sweep_tau_c(df, tau, budget, grid, criterion)
    best = {}
    for model, s in sweep.groupby("model", sort=False):
        ok = s[s["reussite"] >= s["reussite"].max() - tolerance]
        best[str(model)] = float(ok["tau_c"].min())
    return best
