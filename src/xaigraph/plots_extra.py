"""Figures complémentaires : étude de structure, règles adaptatives, schéma, exemple."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

from .analysis import LABELS, MODEL_LABELS  # noqa: E402
from .plots import COLORS, MARKERS, _legend, save  # noqa: E402

FAMILY_LABELS = {
    "densite": "Densité\n(degré moyen des utilisateurs)",
    "communautes": "Mélange des communautés\n(part d'arêtes tirées sans égard à la communauté)",
    "bruit": "Bruit\n(arêtes aléatoires ajoutées / arêtes vraies)",
    "hubs": "Hétérogénéité des degrés\n(exposant de popularité)",
    "taille": "Taille\n(nombre d'utilisateurs, à degré moyen constant)",
}
SHOWN = (("aleatoire", 3), ("chemins_topk", 3), ("voisins", 3), ("faisceaux", 3), ("meta_chemins", 1))


def _graph_level(rows: pd.DataFrame, metric: str) -> pd.DataFrame:
    """Moyenne par graphe (famille, valeur, graine), puis moyenne et écart-type entre graines."""
    per_graph = rows.groupby(["family", "value", "seed", "model", "explainer", "k"])[metric].mean().reset_index()
    return per_graph.groupby(["family", "value", "model", "explainer", "k"])[metric].agg(["mean", "std"]).reset_index()


def fig_structure(rows: pd.DataFrame, inst: pd.DataFrame, model: str, name: str | None = None) -> Path:
    families = [f for f in FAMILY_LABELS if f in set(rows["family"])]
    fig, axes = plt.subplots(2, len(families), figsize=(3.3 * len(families), 6.0), sharey="row", squeeze=False)
    neff = inst[inst["model"] == model].groupby(["family", "value"])["n_eff"].median()
    for i, (metric, ylabel) in enumerate((("nec_share", "Nécessité"), ("suf_share", "Suffisance"))):
        agg = _graph_level(rows[rows["model"] == model], metric)
        for j, fam in enumerate(families):
            ax = axes[i, j]
            a = agg[agg["family"] == fam]
            values = sorted(a["value"].unique())
            for e, k in SHOWN:
                d = a[(a["explainer"] == e) & (a["k"] == k)].set_index("value").reindex(values)
                x = np.arange(len(values))
                ax.plot(x, d["mean"].clip(-0.05, 1.75), marker=MARKERS[e], color=COLORS[e], lw=1.3, ms=5,
                        label=f"{LABELS[e]} (k = {k})")
                ax.fill_between(x, (d["mean"] - d["std"].fillna(0)).clip(-0.05, 1.75),
                                (d["mean"] + d["std"].fillna(0)).clip(-0.05, 1.75), color=COLORS[e], alpha=0.12)
            ax.axhline(1.0, color="k", lw=0.5, ls=":")
            ax.set_xticks(np.arange(len(values)))
            if i == 1:
                ax.set_xticklabels([f"{v:g}\n($N_{{eff}}$≈{neff.get((fam, v), np.nan):.0f})" for v in values], fontsize=7.5)
                ax.set_xlabel(FAMILY_LABELS[fam], fontsize=8.5)
            else:
                ax.set_xticklabels([])
            if j == 0:
                ax.set_ylabel(ylabel)
    fig.suptitle(f"Graphes synthétiques — {MODEL_LABELS.get(model, model)}", y=1.0, fontsize=10.5)
    _legend(fig, axes, ncol=3)
    return save(fig, name or f"structure_synthetique_{model}")


def fig_redundancy_law(rows: pd.DataFrame, inst: pd.DataFrame, extra: pd.DataFrame | None = None,
                       k: int = 3) -> Path:
    """Courbe maîtresse : nécessité et suffisance du top-k chemins contre N_eff, un point par graphe."""
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.9), sharex=True)
    key = ["family", "value", "seed", "model"]
    med = inst.groupby(key)["n_eff"].median().rename("n_eff_graph").reset_index()
    d = rows[(rows["explainer"] == "chemins_topk") & (rows["k"] == k)]
    g = d.groupby(key)[["nec_share", "suf_share"]].mean().reset_index().merge(med, on=key)
    styles = {"chemins": ("#1f77b4", "o"), "fastrp": ("#d62728", "s")}
    for ax, col, title in zip(axes, ("nec_share", "suf_share"), ("Nécessité", "Suffisance")):
        for model, (color, marker) in styles.items():
            s = g[g["model"] == model]
            ax.scatter(s["n_eff_graph"], s[col].clip(-0.05, 1.75), s=22, color=color, marker=marker, alpha=0.55,
                       label=f"synthétique — {MODEL_LABELS[model]}")
            if extra is not None and len(extra):
                e = extra[extra["model"] == model]
                ax.scatter(e["n_eff_graph"], e[col].clip(-0.05, 1.75), s=90, facecolors="none", edgecolors=color,
                           marker=marker, lw=1.6, label=f"MovieLens et variantes — {MODEL_LABELS[model]}")
        ax.set_xscale("log")
        ax.set_xlabel("Nombre effectif de chemins $N_{eff}$ (médiane du graphe)")
        ax.set_title(f"{title} du top-{k} chemins")
        ax.axhline(1.0, color="k", lw=0.5, ls=":")
    axes[0].set_ylabel("Part de l'effet")
    _legend(fig, axes, ncol=2, y=0.0)
    return save(fig, "loi_redondance")


def fig_rules(rule_summary: pd.DataFrame, models, name: str = "regles_adaptatives") -> Path:
    order = ["fixe : 3 chemins", "fixe : 7 chemins", "fixe : 3 voisins", "fixe : 3 faisceaux",
             "fixe : 1 méta-chemins", "adaptative (structure)", "adaptative (hybride)", "adaptative (modèle)",
             "oracle"]
    order = [r for r in order if r in set(rule_summary["rule"])]
    palette = {"fixe : 3 chemins": "#9ecae1", "fixe : 7 chemins": "#6baed6", "fixe : 3 voisins": "#fdae6b",
               "fixe : 3 faisceaux": "#a1d99b", "fixe : 1 méta-chemins": "#fc9272",
               "adaptative (structure)": "#bcbddc", "adaptative (hybride)": "#756bb1",
               "adaptative (modèle)": "#3f007d", "oracle": "#252525"}
    colors = [palette[r] for r in order]
    fig, axes = plt.subplots(2, len(models), figsize=(4.4 * len(models), 6.2), sharey="row", squeeze=False)
    for j, model in enumerate(models):
        s = rule_summary[rule_summary["model"] == model].set_index("rule").reindex(order)
        for i, (col, ylabel) in enumerate((("reussite", "Explications nécessaires, suffisantes\net lisibles (part des instances)"),
                                           ("unites", "Nombre moyen d'unités présentées"))):
            ax = axes[i, j]
            ax.bar(np.arange(len(order)), s[col], color=colors)
            for x, v in enumerate(s[col]):
                if pd.notna(v):
                    ax.text(x, v, f"{v:.2f}" if i == 0 else f"{v:.1f}", ha="center", va="bottom", fontsize=7.5)
            ax.set_xticks(np.arange(len(order)))
            ax.set_xticklabels(order if i == 1 else [], rotation=40, ha="right", fontsize=7.5)
            if j == 0:
                ax.set_ylabel(ylabel)
            if i == 0:
                ax.set_title(MODEL_LABELS.get(model, model))
                ax.set_ylim(0, 1.12)
    return save(fig, name)


def fig_threshold_sweep(valid: pd.DataFrame, test: pd.DataFrame, chosen: dict, models,
                        name: str = "regle_seuil_couverture") -> Path:
    """Règle guidée par la structure : réussite et taille des explications selon le seuil de couverture."""
    fig, axes = plt.subplots(1, len(models), figsize=(4.4 * len(models), 3.5), squeeze=False)
    for j, (ax, model) in enumerate(zip(axes[0], models)):
        v, t = valid[valid["model"] == model], test[test["model"] == model]
        ax.plot(v["tau_c"], v["reussite"], "o--", color="#1f77b4", ms=4, label="réussite (validation)")
        ax.plot(t["tau_c"], t["reussite"], "o-", color="#1f77b4", ms=4, label="réussite (test)")
        ax.set_ylim(0, 1.05)
        ax.set_xlabel("Seuil de couverture du poids des chemins")
        ax.set_title(MODEL_LABELS.get(model, model))
        if j == 0:
            ax.set_ylabel("Réussite (part des prédictions)", color="#1f77b4")
        right = ax.twinx()
        right.plot(t["tau_c"], t["aretes"], "s-", color="#d62728", ms=4, label="arêtes par explication (test)")
        right.set_yscale("log")
        right.spines["right"].set_visible(True)
        if j == len(models) - 1:
            right.set_ylabel("Arêtes par explication", color="#d62728")
        if model in chosen:
            ax.axvline(chosen[model], color="k", ls=":", lw=1.0, label="seuil retenu")
        if j == 0:
            lines = ax.get_lines() + right.get_lines()
            fig.legend(lines, [ln.get_label() for ln in lines], loc="lower center", ncol=4, frameon=False,
                       fontsize=8, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    return save(fig, name)


def fig_rule_levels(applied: pd.DataFrame, by: str = "value", rule: str = "adaptative (modèle)",
                    name: str = "regle_niveaux", xlabel: str = "") -> Path:
    """Niveau d'explication choisi par la règle adaptative selon la structure du graphe."""
    models = [m for m in ("chemins", "fastrp") if m in set(applied["model"])]
    fig, axes = plt.subplots(1, len(models), figsize=(4.6 * len(models), 3.4), sharey=True, squeeze=False)
    levels = ["chemins", "faisceaux", "méta-chemins"]
    colors = ["#1f77b4", "#2ca02c", "#d62728"]
    for ax, model in zip(axes[0], models):
        a = applied[(applied["model"] == model) & (applied["rule"] == rule)]
        share = a.pivot_table(index=by, columns="level", values="success", aggfunc="size", fill_value=0,
                              observed=True)
        share = share.div(share.sum(axis=1), axis=0).reindex(columns=levels, fill_value=0)
        bottom = np.zeros(len(share))
        for level, color in zip(levels, colors):
            ax.bar(np.arange(len(share)), share[level], bottom=bottom, color=color, label=level)
            bottom += share[level].to_numpy()
        ax.set_xticks(np.arange(len(share)))
        ax.set_xticklabels([f"{v:g}" if isinstance(v, (int, float)) else str(v) for v in share.index])
        ax.set_title(MODEL_LABELS.get(model, model))
        ax.set_xlabel(xlabel)
    axes[0, 0].set_ylabel("Unité retenue par la règle\n(part des instances)")
    _legend(fig, axes, ncol=3, y=0.02)
    return save(fig, name)


def _box(ax, xy, w, h, title, lines, color):
    x, y = xy
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=color, ec="#333333", lw=1.2))
    ax.text(x + w / 2, y + h - 0.16, title, ha="center", va="top", fontsize=10, fontweight="bold")
    ax.text(x + 0.08, y + h - 0.48, "\n".join(lines), ha="left", va="top", fontsize=7.6, family="monospace")


def _arrow(ax, a, b, label, color="#333333", rad=0.0, style="-", offset=(0, 0.1)):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=13, lw=1.4, color=color,
                                 connectionstyle=f"arc3,rad={rad}", linestyle=style))
    mx, my = (a[0] + b[0]) / 2 + offset[0], (a[1] + b[1]) / 2 + offset[1]
    ax.text(mx, my, label, ha="center", va="center", fontsize=7.6, color=color,
            bbox=dict(fc="white", ec="none", pad=1.0, alpha=0.85))


def fig_schema() -> Path:
    """Schéma du Property Graph (types de noeuds, relations, propriétés, identifiants)."""
    fig, ax = plt.subplots(figsize=(10.5, 5.4))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    _box(ax, (0.3, 2.3), 2.7, 2.3, ":User", ["userId   (clé unique)", "name", "tPred    instant de prédiction",
                                            "split    train|valid|test", "tLabel   fin d'observation", "nRatings"],
         "#dbe9f6")
    _box(ax, (5.0, 2.2), 3.0, 2.5, ":Movie", ["movieId  (clé unique)", "title, year, runtime", "availableFrom  1re note",
                                             "nRatings", "-- a posteriori, exclus --", "imdbRating, imdbVotes,", "revenue"], "#e5f5e0")
    _box(ax, (9.5, 4.2), 2.3, 1.2, ":Genre", ["name  (clé unique)"], "#fee6ce")
    _box(ax, (9.5, 1.2), 2.3, 1.7, ":Person", ["étiquettes :Actor, :Director", "tmdbId  (clé unique)", "name, born, died"], "#f2e2f5")
    _box(ax, (5.2, 0.2), 2.6, 1.1, ":Protocol", ["likeThreshold, histFrac", "cutTrain, cutValid"], "#f0f0f0")
    _arrow(ax, (3.0, 4.05), (5.0, 4.05), ":RATED\n{rating, timestamp, phase}", offset=(0, 0.33))
    _arrow(ax, (3.0, 3.0), (5.0, 3.0), ":LIKES {ts, phase}\n(dérivée : rating ≥ 4)", color="#1f77b4", offset=(0, -0.33))
    _arrow(ax, (8.0, 4.3), (9.5, 4.8), ":IN_GENRE", offset=(-0.1, 0.28))
    _arrow(ax, (9.5, 2.5), (8.0, 3.2), ":ACTED_IN {role}", offset=(0.0, 0.33))
    _arrow(ax, (9.5, 1.9), (8.0, 2.6), ":DIRECTED {role}", offset=(0.0, -0.36))
    ax.text(6.0, 5.75, "Instantané G(t) : relations LIKES telles que ts < t  et  films tels que availableFrom < t",
            ha="center", fontsize=9, style="italic", color="#1f77b4")
    return save(fig, "schema_property_graph")


def fig_example(snap, paths, idx, title: str, name: str = "exemple_explication") -> Path:
    """Dessine une explication par chemins : u -> films aimés -> intermédiaires -> film recommandé."""
    g = snap.g
    idx = np.asarray(idx)
    anchors = list(dict.fromkeys(paths.m1[idx].tolist()))
    inters = list(dict.fromkeys(paths.x[idx].tolist()))
    pos = {paths.u: (0.0, 0.0), paths.m: (3.0, 0.0)}
    for nodes, x in ((anchors, 1.0), (inters, 2.0)):
        for i, n in enumerate(nodes):
            pos[n] = (x, (len(nodes) - 1) / 2 - i)
    type_color = {0: "#dbe9f6", 1: "#e5f5e0", 2: "#fee6ce", 3: "#f2e2f5"}
    edge_color = {0: "#1f77b4", 1: "#e6550d", 2: "#756bb1", 3: "#756bb1"}
    fig, ax = plt.subplots(figsize=(10.5, max(2.6, 0.95 * max(len(anchors), len(inters)) + 1.0)))
    for a, x_, e1, e2, e3, w in zip(paths.m1[idx], paths.x[idx], paths.e1[idx], paths.e2[idx], paths.e3[idx], paths.w[idx]):
        for (p, q, e) in ((paths.u, a, e1), (a, x_, e2), (x_, paths.m, e3)):
            ax.plot([pos[p][0], pos[q][0]], [pos[p][1], pos[q][1]], color=edge_color[int(g.etype[e])], lw=1.6, zorder=1)
    for n, (x, y) in pos.items():
        label = g.node_name[n]
        label = label if len(label) <= 30 else label[:28] + "…"
        ax.text(x, y, f"{label}\n(degré {int(snap.deg[n])})", ha="center", va="center", fontsize=8, zorder=3,
                bbox=dict(boxstyle="round,pad=0.35", fc=type_color[int(g.node_type[n])], ec="#333333", lw=1.0))
    for x, lab in zip((0, 1, 2, 3), ("utilisateur", "films aimés (historique)", "intermédiaires", "film recommandé")):
        ax.text(x, max(p[1] for p in pos.values()) + 0.75, lab, ha="center", fontsize=8.5, style="italic")
    ax.set_xlim(-0.6, 3.6)
    ax.set_ylim(min(p[1] for p in pos.values()) - 0.7, max(p[1] for p in pos.values()) + 1.05)
    ax.axis("off")
    ax.set_title(title, fontsize=9.5)
    return save(fig, name)
