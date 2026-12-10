"""Figures du rapport (matplotlib). Chaque fonction enregistre un PNG et un PDF."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .analysis import LABELS, MODEL_LABELS  # noqa: E402
from .config import RESULTS_DIR  # noqa: E402

FIG_DIR = RESULTS_DIR / "figures"
COLORS = {"aleatoire": "#8c8c8c", "chemins_topk": "#1f77b4", "chemins_topk_aa": "#7fb8e6", "exact": "#0b3c6d",
          "voisins": "#ff7f0e", "voisins_film": "#8c564b", "faisceaux": "#2ca02c", "meta_chemins": "#d62728",
          "occlusion": "#9467bd", "contrefactuel": "#111111"}
MARKERS = {"aleatoire": "x", "chemins_topk": "o", "chemins_topk_aa": "o", "exact": ".", "voisins": "s",
           "voisins_film": "D", "faisceaux": "^", "meta_chemins": "*", "occlusion": "P", "contrefactuel": "X"}
MAIN = ("aleatoire", "chemins_topk", "voisins", "voisins_film", "faisceaux", "meta_chemins", "occlusion")

plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 170, "font.size": 9, "axes.grid": True,
                     "grid.alpha": 0.25, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "axes.titlesize": 10})


def save(fig, name: str) -> Path:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIG_DIR / f"{name}.png", bbox_inches="tight")
    fig.savefig(FIG_DIR / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)
    return FIG_DIR / f"{name}.png"


def _legend(fig, axes, ncol: int = 4, y: float = -0.02):
    handles = {}
    for ax in np.ravel(axes):
        for handle, label in zip(*ax.get_legend_handles_labels()):
            handles.setdefault(label, handle)
    fig.legend(handles.values(), handles.keys(), loc="upper center", bbox_to_anchor=(0.5, y), ncol=ncol)


def fig_predictors(quality: pd.DataFrame) -> Path:
    q = quality[quality["split"] == "test"].copy()
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6), sharey=True)
    for ax, col, title in zip(axes, ("auc_global", "hit@10"), ("AUC (liens futurs vs films non notés)", "Hit@10")):
        colors = ["#d62728" if "fastrp" in p else "#1f77b4" if "appris" in p else "#9a9a9a" for p in q["predicteur"]]
        ax.barh(q["predicteur"], q[col], color=colors)
        for y, v in enumerate(q[col]):
            ax.text(v + 0.005, y, f"{v:.3f}", va="center", fontsize=7.5)
        ax.set_title(title)
        ax.set_xlim(0, max(1.0 if col == "auc_global" else 0.5, q[col].max() * 1.15))
    axes[0].invert_yaxis()
    return save(fig, "predicteurs_qualite")


def fig_fidelity_vs_k(summary: pd.DataFrame, models, explainers=MAIN, name: str = "fidelite_vs_k") -> Path:
    fig, axes = plt.subplots(2, len(models), figsize=(4.1 * len(models), 6.2), sharex=True, sharey="row", squeeze=False)
    for j, model in enumerate(models):
        s = summary[summary["model"] == model]
        for i, (col, ylabel) in enumerate((("nec_share", "Nécessité : part de l'effet perdue\nquand on retire l'explication"),
                                           ("suf_share", "Suffisance : part de l'effet conservée\navec l'explication seule"))):
            ax = axes[i, j]
            for e in explainers:
                d = s[s["explainer"] == e].sort_values("k")
                if len(d):
                    ax.plot(d["n_units"], d[col].clip(-0.05, 1.75), marker=MARKERS[e], color=COLORS[e],
                            label=LABELS[e], lw=1.4, ms=5)
            ax.axhline(1.0, color="k", lw=0.6, ls=":")
            ax.set_xscale("log")
            ax.set_xticks([1, 2, 3, 5, 7, 10, 20])
            ax.set_xticklabels(["1", "2", "3", "5", "7", "10", "20"])
            if j == 0:
                ax.set_ylabel(ylabel)
            if i == 0:
                ax.set_title(MODEL_LABELS.get(model, model))
            else:
                ax.set_xlabel("Taille de l'explication (nombre d'unités présentées)")
    _legend(fig, axes)
    return save(fig, name)


def fig_tradeoff(summary: pd.DataFrame, models, explainers=MAIN) -> Path:
    """Compromis fidélité / compacité : équilibre nécessité-suffisance contre taille (unités et arêtes)."""
    fig, axes = plt.subplots(2, len(models), figsize=(4.1 * len(models), 6.4), sharey=True, squeeze=False)
    for j, model in enumerate(models):
        s = summary[summary["model"] == model]
        for i, (xcol, xlabel) in enumerate((("n_units", "Unités présentées (lisibilité)"),
                                            ("n_edges", "Arêtes de l'explication (taille réelle)"))):
            ax = axes[i, j]
            for e in explainers:
                d = s[s["explainer"] == e].sort_values("k")
                if len(d):
                    ax.plot(d[xcol], d["equilibre"], marker=MARKERS[e], color=COLORS[e], label=LABELS[e], lw=1.2, ms=5)
            if i == 0:
                ax.axvspan(0.8, 7, color="#2ca02c", alpha=0.06)
                ax.axvline(7, color="#2ca02c", lw=0.8, ls="--")
                ax.set_title(MODEL_LABELS.get(model, model))
            ax.set_xscale("log")
            ax.set_xlabel(xlabel)
            if j == 0:
                ax.set_ylabel("Équilibre nécessité / suffisance\n(moyenne harmonique)")
    _legend(fig, axes)
    return save(fig, "compromis_fidelite_taille")


def fig_stability(summary: pd.DataFrame, models, k: int = 3) -> Path:
    fig, axes = plt.subplots(1, len(models), figsize=(4.0 * len(models), 3.3), sharey=True, squeeze=False)
    for j, model in enumerate(models):
        ax = axes[0, j]
        s = summary[summary["model"] == model]
        for e in ("aleatoire", "chemins_topk", "voisins", "voisins_film", "faisceaux", "meta_chemins"):
            d = s[(s["explainer"] == e) & (s["k"] == (1 if e == "meta_chemins" else k))]
            if len(d) and "stab_units_1" in d:
                ax.plot([1, 2, 5], d[["stab_units_1", "stab_units_2", "stab_units_5"]].iloc[0], marker=MARKERS[e],
                        color=COLORS[e], label=LABELS[e])
        ax.set_title(MODEL_LABELS.get(model, model))
        ax.set_xlabel("Arêtes du graphe retirées au hasard (%)")
        ax.set_xticks([1, 2, 5])
        ax.set_ylim(-0.03, 1.03)
    axes[0, 0].set_ylabel(f"Stabilité : indice de Jaccard\n(explications à k = {k})")
    _legend(fig, axes, ncol=3, y=0.0)
    return save(fig, "stabilite")


def fig_cost(summary: pd.DataFrame, models, k: int = 7) -> Path:
    fig, axes = plt.subplots(1, len(models), figsize=(4.0 * len(models), 3.5), sharey=True, squeeze=False)
    for j, model in enumerate(models):
        ax = axes[0, j]
        s = summary[summary["model"] == model]
        for e in (*MAIN, "contrefactuel"):
            kk = {"meta_chemins": 1, "contrefactuel": 10}.get(e, k)
            d = s[(s["explainer"] == e) & (s["k"] == kk)]
            if len(d):
                ax.scatter(d["cost_ms"], d["nec_share"], color=COLORS[e], marker=MARKERS[e], s=55,
                           label=f"{LABELS[e]} (k = {kk})")
        ax.set_xscale("log")
        ax.set_title(MODEL_LABELS.get(model, model))
        ax.set_xlabel("Coût de calcul de l'explication (ms, échelle log)")
    axes[0, 0].set_ylabel("Nécessité (part de l'effet)")
    _legend(fig, axes, ncol=3, y=0.0)
    return save(fig, "cout_vs_fidelite")


def fig_redundancy(rows: pd.DataFrame, models, k: int = 3) -> Path:
    """Fidélité en fonction de la redondance (nombre effectif de chemins) sur MovieLens."""
    fig, axes = plt.subplots(2, len(models), figsize=(4.1 * len(models), 5.8), sharex=True, sharey="row", squeeze=False)
    bins = np.array([1, 30, 100, 300, 1000, 1e5])
    names = ["< 30", "30-100", "100-300", "300-1000", "> 1000"]
    for j, model in enumerate(models):
        r = rows[rows["model"] == model].copy()
        r["bin"] = pd.cut(r["n_eff"], bins, labels=names)
        for i, (col, ylabel) in enumerate((("nec_share", "Nécessité"), ("suf_share", "Suffisance"))):
            ax = axes[i, j]
            for e in ("aleatoire", "chemins_topk", "voisins", "faisceaux", "meta_chemins"):
                d = r[(r["explainer"] == e) & (r["k"] == (1 if e == "meta_chemins" else k))]
                m = d.groupby("bin", observed=False)[col].mean().reindex(names)
                ax.plot(range(len(names)), m.clip(-0.05, 1.75), marker=MARKERS[e], color=COLORS[e],
                        label=f"{LABELS[e]} (k = {1 if e == 'meta_chemins' else k})")
            ax.axhline(1.0, color="k", lw=0.5, ls=":")
            if i == 0:
                counts = r.drop_duplicates(["user", "movie"]).groupby("bin", observed=False).size().reindex(names)
                ax.set_title(f"{MODEL_LABELS.get(model, model)}\n(n = {', '.join(str(int(c)) for c in counts)})", fontsize=8.5)
            else:
                ax.set_xticks(range(len(names)))
                ax.set_xticklabels(names)
                ax.set_xlabel("Nombre effectif de chemins $N_{eff}$ entre u et m")
            if j == 0:
                ax.set_ylabel(ylabel)
    _legend(fig, axes, ncol=3)
    return save(fig, "redondance_movielens")


def fig_robust(summary: pd.DataFrame, models) -> Path:
    """Fidélité classique contre fidélité robuste (Zheng et al.) : effet du décalage de distribution."""
    order = ["aleatoire", "chemins_topk", "voisins", "voisins_film", "faisceaux", "meta_chemins"]
    fig, axes = plt.subplots(2, len(models), figsize=(4.3 * len(models), 5.6), squeeze=False)
    for j, model in enumerate(models):
        s = summary[(summary["model"] == model) & summary["rfid_plus_10"].notna()].set_index("explainer").reindex(order)
        x = np.arange(len(order))
        for i, (cols, labels, title) in enumerate((
                (["fid_plus", "rfid_plus_50", "rfid_plus_10"], ["classique (α1 = 1)", "α1 = 0,5", "α1 = 0,1"],
                 "Fid+ : baisse de probabilité quand on retire l'explication"),
                (["fid_minus", "rfid_minus_50", "rfid_minus_90"], ["classique (α2 = 0)", "α2 = 0,5", "α2 = 0,9"],
                 "Fid− : baisse de probabilité avec l'explication seule"))):
            ax = axes[i, j]
            for n, (c, lab) in enumerate(zip(cols, labels)):
                ax.bar(x + (n - 1) * 0.27, s[c], width=0.26, label=lab, color=["#444444", "#1f77b4", "#9ecae1"][n])
            ax.set_xticks(x)
            ax.set_xticklabels([LABELS[e].split(" (")[0].replace(" de l'utilisateur", "\n(utilisateur)")
                               .replace(" du film", "\n(film)").replace(" par film aimé", "") for e in order],
                               rotation=30, ha="right", fontsize=7.5)
            ax.set_title(f"{MODEL_LABELS.get(model, model)}\n{title}", fontsize=8.5)
            ax.legend(fontsize=7.5)
    return save(fig, "fidelite_robuste")


def fig_decomposition(inst: pd.DataFrame) -> Path:
    """Décomposition exacte du score : d'où vient la prédiction ?"""
    models = [m for m in ("chemins", "fastrp", "fastrp_het") if m in set(inst["model"])]
    fig, axes = plt.subplots(1, len(models), figsize=(4.2 * len(models), 3.4), squeeze=False)
    nice = {"part_CF": "chemins collaboratifs", "part_GENRE": "chemins genre", "part_ACTOR": "chemins acteur",
            "part_DIRECTOR": "chemins réalisateur", "part_PERSON_MIXED": "chemins personne (mixte)",
            "part_plongements": "plongements (structure)", "part_popularite_film": "popularité du film",
            "part_activite_utilisateur": "activité de l'utilisateur", "part_biais": "biais"}
    for ax, model in zip(axes[0], models):
        d = inst[inst["model"] == model]
        cols = [c for c in nice if c in d.columns and d[c].notna().any()]
        means = d[cols].mean()
        ax.barh([nice[c] for c in cols], means, color=["#d62728" if v < 0 else "#1f77b4" for v in means])
        for y, v in enumerate(means):
            # valeur négative : étiquette dans la barre, pour ne pas chevaucher le nom de la ligne
            if v >= 0:
                ax.text(v, y, f" {v:+.2f}", va="center", ha="left", fontsize=8)
            else:
                ax.text(v / 2, y, f"{v:+.2f}", va="center", ha="center", fontsize=8, color="white")
        ax.margins(x=0.16)
        ax.axvline(0, color="k", lw=0.6)
        ax.set_title(f"{MODEL_LABELS.get(model, model)}\nlogit moyen = {d['logit'].mean():.2f}")
        ax.set_xlabel("Contribution moyenne au logit")
        ax.invert_yaxis()
    return save(fig, "decomposition_score")
