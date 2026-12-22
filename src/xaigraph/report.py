"""Production de tous les tableaux et figures à partir des résultats enregistrés.

    from xaigraph import report
    report.build_all()

Chaque partie est ignorée (avec un message) si ses fichiers de résultats sont absents.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import adaptive, analysis, plots, plots_extra, structure
from .config import RESULTS_DIR
from .controls import summarize_controls
from .evaluation import paired_gaps
from .metrics import add_derived

MODELS = ("chemins", "fastrp", "fastrp_het")
BUDGET = 7


def _models_present(tag: str = "movielens", split: str = "test"):
    return tuple(m for m in MODELS if (RESULTS_DIR / tag / f"explications_{m}_{split}.parquet").exists())


def _power_law(x: np.ndarray, y: np.ndarray) -> dict:
    """Ajuste y = a * x^(-b) par régression linéaire en log-log."""
    ok = (x > 0) & (y > 0)
    if ok.sum() < 5:
        return {}
    lx, ly = np.log(x[ok]), np.log(y[ok])
    slope, intercept = np.polyfit(lx, ly, 1)
    r = np.corrcoef(lx, ly)[0, 1]
    return {"a": float(np.exp(intercept)), "b": float(-slope), "r2": float(r * r), "points": int(ok.sum())}


def part_predictors(summary: dict) -> None:
    path = RESULTS_DIR / "predicteurs" / "qualite.csv"
    if not path.exists():
        return print("[rapport] prédicteurs : résultats absents")
    q = pd.read_csv(path)
    plots.fig_predictors(q)
    summary["predicteurs"] = q[q["split"] == "test"].set_index("predicteur")[
        ["auc_global", "ap_global", "hit@10", "ndcg@10", "mrr", "auc_aime_vs_non_aime"]].round(4).to_dict("index")
    per_user = RESULTS_DIR / "predicteurs" / "qualite_par_utilisateur.csv"
    if per_user.exists():
        gaps = paired_gaps(pd.read_csv(per_user))
        analysis.save_table(gaps, "predicteurs_intervalles", decimals=5)
        summary["predicteurs_ecart_popularite"] = gaps[gaps["ecart"].notna()].round(4).to_dict("records")
    summary["choix"] = json.loads((RESULTS_DIR / "predicteurs" / "choix.json").read_text(encoding="utf-8"))


def part_movielens(summary: dict):
    models = _models_present()
    if not models:
        print("[rapport] MovieLens : résultats absents")
        return None
    rows, inst = analysis.load_explanations(models=models)
    s = analysis.summarize(rows)
    analysis.save_table(s, "movielens_synthese")
    analysis.save_table(analysis.instance_overview(inst), "movielens_instances")
    for m in models:
        analysis.save_table(analysis.tradeoff_table(s, m), f"movielens_compromis_{m}")
    # Fidélité classique et robuste comparées sur les mêmes prédictions (celles où la version
    # robuste a été mesurée : la première recommandation de chaque utilisateur).
    s_robust = analysis.summarize(rows[rows["rfid_plus_10"].notna()])
    robust = s_robust[["model", "explainer", "k", "n", "fid_plus", "rfid_plus_50", "rfid_plus_10",
                       "fid_minus", "rfid_minus_50", "rfid_minus_90"]]
    analysis.save_table(robust, "movielens_fidelite_robuste", decimals=4)
    analysis.save_table(analysis.share_sensitivity(rows), "movielens_parts_brutes")
    ci = pd.concat([analysis.bootstrap_ci(rows[rows["k"].isin([1, 3, 7])], metric)
                    .rename(columns={metric: "valeur", f"{metric}_lo": "ic_bas", f"{metric}_hi": "ic_haut"})
                    .assign(metrique=metric) for metric in ("nec_share", "suf_share")], ignore_index=True)
    analysis.save_table(ci, "movielens_intervalles_confiance")
    plots.fig_fidelity_vs_k(s, models)
    plots.fig_tradeoff(s, models)
    plots.fig_stability(s, models)
    plots.fig_cost(s, models)
    plots.fig_redundancy(rows, models)
    plots.fig_robust(s_robust, models)
    plots.fig_decomposition(inst)
    summary["movielens"] = {
        "instances": analysis.instance_overview(inst).set_index("model").round(3).to_dict("index"),
        "synthese_k3": s[s["k"] == 3].set_index(["model", "explainer"])[
            ["n_units", "n_edges", "nec_share", "suf_share", "equilibre", "fid_plus", "fid_minus", "charact",
             "flip_plus", "kept_only", "stab_units_1", "stab_units_5", "cost_ms", "cost_calls"]].round(3)
            .reset_index().to_dict("records"),
        "contrefactuel": rows[rows["explainer"] == "contrefactuel"].groupby("model").agg(
            bascule=("cf_flipped", "mean"), taille=("n_edges", "mean"), appels=("cost_calls", "mean"),
            ms=("cost_ms", "mean")).round(3).to_dict("index"),
        "correlation_neff_necessite": {
            m: float(np.corrcoef(np.log(g["n_eff"].clip(lower=1)), g["nec_share"])[0, 1])
            for m, g in rows[(rows["explainer"] == "chemins_topk") & (rows["k"] == 3)]
            .dropna(subset=["nec_share"]).groupby("model")},
    }
    return rows


def part_structure(summary: dict):
    base = RESULTS_DIR / "structure"
    if not (base / "synth_explications.parquet").exists():
        print("[rapport] structure synthétique : résultats absents")
        return None
    rows = add_derived(pd.read_parquet(base / "synth_explications.parquet"))
    inst = pd.read_parquet(base / "synth_instances.parquet")
    quality = pd.read_csv(base / "synth_qualite.csv")
    for m in ("chemins", "fastrp"):
        plots_extra.fig_structure(rows, inst, m)
    sel = rows[((rows["explainer"].isin(["aleatoire", "chemins_topk", "voisins", "faisceaux"])) & (rows["k"] == 3))
               | ((rows["explainer"] == "meta_chemins") & (rows["k"] == 1))]
    table = sel.groupby(["family", "value", "model", "explainer"])[["nec_share", "suf_share", "stab_units_5"]].mean()
    neff = inst.groupby(["family", "value", "model"])[["n_eff", "n_paths", "deg_m", "n_anchors"]].median()
    auc = quality.groupby(["family", "value", "predicteur"])["auc_global"].mean().unstack()
    analysis.save_table(table.reset_index(), "structure_synthetique")
    analysis.save_table(neff.reset_index(), "structure_synthetique_redondance", decimals=2)
    analysis.save_table(auc.reset_index(), "structure_synthetique_auc")

    # Statistiques sur l'ensemble des graphes : chaque graphe compte une fois, même si sa
    # configuration (celle de base) figure dans plusieurs familles.
    d_rows, d_inst = structure.distinct(rows), structure.distinct(inst)
    ckey = ["config"] if "config" in d_rows.columns else ["family", "value"]
    gkey = ckey + ["seed", "model"]
    top = d_rows[(d_rows["explainer"] == "chemins_topk") & (d_rows["k"] == 3)]
    graph = top.groupby(gkey)[["nec_share", "suf_share"]].mean().reset_index().merge(
        d_inst.groupby(gkey)["n_eff"].median().rename("n_eff_graph").reset_index(), on=gkey)
    fkey = ["family", "value", "seed", "model"]
    dens_top = rows[(rows["explainer"] == "chemins_topk") & (rows["k"] == 3) & (rows["family"] == "densite")]
    dens = dens_top.groupby(fkey)[["nec_share", "suf_share"]].mean().reset_index().merge(
        inst.groupby(fkey)["n_eff"].median().rename("n_eff_graph").reset_index(), on=fkey)
    extra = None
    if (base / "ml_explications.parquet").exists():
        ml_rows = add_derived(pd.read_parquet(base / "ml_explications.parquet"))
        ml_inst = pd.read_parquet(base / "ml_instances.parquet")
        k2 = ["family", "value", "model"]
        t = ml_rows[(ml_rows["explainer"] == "chemins_topk") & (ml_rows["k"] == 3)]
        extra = t.groupby(k2)[["nec_share", "suf_share"]].mean().reset_index().merge(
            ml_inst.groupby(k2)["n_eff"].median().rename("n_eff_graph").reset_index(), on=k2)
        sel = ml_rows[((ml_rows["explainer"].isin(["aleatoire", "chemins_topk", "voisins", "faisceaux"])) & (ml_rows["k"] == 3))
                      | ((ml_rows["explainer"] == "meta_chemins") & (ml_rows["k"] == 1))]
        ml_table = sel.groupby(["family", "value", "model", "explainer"])[["nec_share", "suf_share", "stab_units_5"]].mean()
        ml_table = ml_table.reset_index().merge(extra[k2 + ["n_eff_graph"]], on=k2)
        analysis.save_table(ml_table, "structure_movielens")
        ml_q = pd.read_csv(base / "ml_qualite.csv")
        analysis.save_table(ml_q, "structure_movielens_qualite", decimals=4)
        summary["structure_movielens"] = {
            "table": ml_table.round(3).to_dict("records"),
            "qualite": ml_q[["family", "value", "edges", "predicteur", "auc_global", "hit@10"]].round(3).to_dict("records")}
    plots_extra.fig_redundancy_law(d_rows, d_inst, extra)
    graphs = d_inst[ckey + ["seed"]].drop_duplicates()
    summary["structure_synthetique"] = {
        "graphes": int(len(graphs)), "configurations": int(len(graphs[ckey].drop_duplicates())),
        "instances": int(len(d_inst)),
        "loi_puissance_necessite": {m: _power_law(g["n_eff_graph"].to_numpy(), g["nec_share"].to_numpy())
                                    for m, g in graph.groupby("model")},
        "loi_puissance_necessite_densite": {
            m: _power_law(g["n_eff_graph"].to_numpy(), g["nec_share"].to_numpy())
            for m, g in dens.groupby("model")},
        "table": table.round(3).reset_index().to_dict("records"),
        "redondance": neff.round(1).reset_index().to_dict("records"),
        "auc": auc.round(3).reset_index().to_dict("records"),
    }
    return rows


RULE_SETTINGS = (          # (clé du résumé, suffixe des fichiers, tau, critère de réussite)
    ("tau_0.5", "tau50", 0.5, "parts"),
    ("tau_0.8", "tau80", 0.8, "parts"),
    ("decision", "decision", 0.5, "decision"),
)


def part_rules(summary: dict, test_rows, synth_rows) -> None:
    if test_rows is None or not _models_present(split="valid"):
        return print("[rapport] règles : résultats de validation absents")
    models = _models_present()
    valid, _ = analysis.load_explanations(split="valid", models=_models_present(split="valid"))
    out, out_synth = {}, {}
    for key, suffix, tau, criterion in RULE_SETTINGS:
        tc = adaptive.calibrate_tau_c(valid, tau=tau, budget=BUDGET, criterion=criterion)
        nmin = adaptive.calibrate_n_eff_min(valid, tau=tau, budget=BUDGET, criterion=criterion)
        applied = adaptive.apply_rules(test_rows, tau=tau, budget=BUDGET, tau_c=tc, criterion=criterion,
                                       n_eff_min=nmin)
        rs = adaptive.summarize_rules(applied)
        analysis.save_table(rs, f"regles_movielens_{suffix}")
        out[key] = {"seuils_couverture": tc, "seuils_redondance": nmin, "table": rs.round(3).to_dict("records")}
        if key != "tau_0.8":
            tag = "" if key == "tau_0.5" else "_decision"
            plots_extra.fig_rules(rs, models, name=f"regles_adaptatives{tag}")
            binned = applied.assign(tranche=pd.cut(applied["n_eff"], bins=[0, 30, 100, 300, 1000, np.inf],
                                                   labels=["< 30", "30-100", "100-300", "300-1000", "> 1000"],
                                                   right=False))
            plots_extra.fig_rule_levels(binned, by="tranche", rule=adaptive.RULE_MODEL,
                                        name=f"regle_niveaux_neff{tag}",
                                        xlabel="Nombre effectif de chemins $N_{eff}$ (MovieLens, test)")
            levels = adaptive.summarize_rules(binned[binned["rule"] == adaptive.RULE_MODEL],
                                              by=("model", "tranche"))
            analysis.save_table(levels, f"regle_niveaux_neff{tag}")
            sweep = adaptive.sweep_tau_c(test_rows, tau=tau, budget=BUDGET, criterion=criterion)
            analysis.save_table(sweep, f"regle_seuil_couverture{tag}")
            plots_extra.fig_threshold_sweep(
                adaptive.sweep_tau_c(valid, tau=tau, budget=BUDGET, criterion=criterion), sweep, tc, models,
                name=f"regle_seuil_couverture{tag}")
        if synth_rows is None or key == "tau_0.8":
            continue
        tc_s = {"chemins": tc.get("chemins", 0.8), "fastrp": tc.get("fastrp_het", tc.get("fastrp", 0.9))}
        nmin_s = {"chemins": nmin.get("chemins", 30.0), "fastrp": nmin.get("fastrp_het", nmin.get("fastrp", 30.0))}
        applied = adaptive.apply_rules(synth_rows, tau=tau, budget=BUDGET, tau_c=tc_s, criterion=criterion,
                                       n_eff_min=nmin_s)
        cols = [c for c in ("dataset", "family", "value", "config", "seed") if c in synth_rows.columns]
        meta = synth_rows.drop_duplicates("dataset")[cols]
        applied = applied.merge(meta, on="dataset")
        tag = "" if key == "tau_0.5" else "_decision"
        rs = adaptive.summarize_rules(applied, by=("family", "value", "model", "rule"))
        analysis.save_table(rs, f"regles_synthetique{tag}")
        dens = applied[applied["family"] == "densite"]
        plots_extra.fig_rule_levels(dens, by="value", rule="adaptative (modèle)", name=f"regle_niveaux_densite{tag}",
                                    xlabel="Degré moyen des utilisateurs (graphes synthétiques)")
        # bilan global : chaque prédiction compte une fois (configuration de base non répétée)
        once = (applied.drop_duplicates(subset=["config", "seed", "model", "user", "movie", "rule"])
                if "config" in applied.columns else applied)
        overall = adaptive.summarize_rules(once, by=("model", "rule"))
        analysis.save_table(overall, f"regles_synthetique_global{tag}", decimals=6)   # effectifs exacts
        out_synth[key] = {"seuils_couverture": tc_s, "global": overall.round(3).to_dict("records"),
                          "densite": rs[rs["family"] == "densite"].round(3).to_dict("records")}
    summary["regles_movielens"] = out
    if out_synth:
        summary["regles_synthetique"] = out_synth


def part_controls(summary: dict, test_rows) -> None:
    """Les faisceaux contre le hasard, et les règles jugées avec la bascule stricte."""
    files = sorted((RESULTS_DIR / "temoins").glob("faisceaux_*_test.parquet"))
    if files:
        table = summarize_controls(pd.concat([pd.read_parquet(f) for f in files], ignore_index=True))
        analysis.save_table(table, "temoins_faisceaux")
        summary["temoins_faisceaux"] = table.round(3).to_dict("records")
    if test_rows is None:
        return
    # Films distincts parmi les prédictions expliquées : elles se concentrent sur peu de titres.
    pairs = test_rows.drop_duplicates(["model", "user", "movie"])
    summary["films_expliques"] = {
        m: {"predictions": int(len(g)), "films": int(g["movie"].nunique()),
            "part_cinq_premiers": round(float(g["movie"].value_counts().head(5).sum() / len(g)), 4)}
        for m, g in pairs.groupby("model")}
    if "regles_movielens" in summary:
        # Bascule stricte : on ne retire que les arêtes médianes, propres aux chemins cités. Les seuils
        # restent ceux du critère décisionnel.
        kept = summary["regles_movielens"]["decision"]
        strict = test_rows.assign(flip_plus=test_rows["flip_strict"].fillna(0.0))
        rs = adaptive.summarize_rules(adaptive.apply_rules(
            strict, budget=BUDGET, tau_c=kept["seuils_couverture"], criterion="decision",
            n_eff_min=kept["seuils_redondance"]))
        analysis.save_table(rs, "regles_movielens_decision_stricte")
        summary["regles_movielens_strict"] = rs.round(3).to_dict("records")


def part_complements(summary: dict) -> None:
    imp = RESULTS_DIR / "movielens" / "importance_chemins.csv"
    if imp.exists():
        t = pd.read_csv(imp)
        cols = [c for c in t.columns if c.startswith(("spearman_", "prec10_"))]
        med = t.groupby("model")[["n_paths", "share_negative", *cols]].median()
        med.insert(0, "instances", t.groupby("model").size())
        analysis.save_table(med.reset_index(), "importance_chemins")
        summary["importance_chemins"] = med.round(3).to_dict("index")
    reach = RESULTS_DIR / "portee"
    if (reach / "explications.parquet").exists():
        rows = add_derived(pd.read_parquet(reach / "explications.parquet"))
        s = analysis.summarize(rows)
        q = pd.read_csv(reach / "qualite.csv")
        sel = s[((s["explainer"].isin(["aleatoire", "chemins_topk", "voisins", "faisceaux"])) & (s["k"] == 3))
                | ((s["explainer"] == "meta_chemins") & (s["k"] == 1))]
        table = sel[["model", "explainer", "k", "nec_share", "suf_share", "flip_plus", "kept_only"]]
        analysis.save_table(table, "portee_modele")
        analysis.save_table(q, "portee_qualite", decimals=4)
        out = {"qualite": q.set_index("variante")[["auc_global", "hit@10"]].round(4).to_dict("index"),
               "table": table.round(3).to_dict("records")}
        if (reach / "importance_chemins.csv").exists():
            t = pd.read_csv(reach / "importance_chemins.csv")
            cols = [c for c in t.columns if c.startswith(("spearman_", "prec10_"))]
            med = t.groupby("model")[cols].median()
            analysis.save_table(med.reset_index(), "portee_importance_chemins")
            out["importance"] = med.round(3).to_dict("index")
        summary["portee"] = out
    purity = RESULTS_DIR / "structure" / "bruit_purete.csv"
    if purity.exists():
        t = pd.read_csv(purity)
        analysis.save_table(t, "bruit_purete")
        summary["bruit_purete"] = t.round(3).to_dict("records")
    seeds = RESULTS_DIR / "graines"
    if (seeds / "explications.parquet").exists():
        long, table = analysis.seed_sensitivity(
            add_derived(pd.read_parquet(seeds / "explications.parquet")), pd.read_csv(seeds / "instances.csv"),
            pd.read_csv(seeds / "qualite.csv"), pd.read_csv(seeds / "coefficients.csv"))
        analysis.save_table(long, "sensibilite_graines_detail")
        analysis.save_table(table, "sensibilite_graines")
        summary["sensibilite_graines"] = table.round(3).to_dict("records")
    for name in ("verification_cypher.csv", "verification_gds.json"):
        path = RESULTS_DIR / "verification" / name
        if path.exists():
            if name.endswith(".json"):
                summary["verification_gds"] = json.loads(path.read_text(encoding="utf-8"))
            else:
                v = pd.read_csv(path)
                bool_cols = [c for c in v.columns if v[c].dtype == bool]
                summary["verification_cypher"] = {
                    "instances": int(len(v)), "tout_identique": bool(v[bool_cols].all().all()),
                    "ecart_max_logit": float(v[["ecart_logit", "ecart_logit_apres_retrait"]].max().max()),
                    "ms_recommandation": float(v["ms_recommandation_cypher"].median()),
                    "ms_chemins": float(v["ms_chemins_cypher"].median()),
                    "ms_intervention": float(v["ms_intervention_cypher"].median())}


def build_all(verbose: bool = True) -> dict:
    summary: dict = {}
    plots_extra.fig_schema()
    part_predictors(summary)
    test_rows = part_movielens(summary)
    synth_rows = part_structure(summary)
    part_rules(summary, test_rows, synth_rows)
    part_controls(summary, test_rows)
    part_complements(summary)
    out = RESULTS_DIR / "resume.json"
    out.write_text(json.dumps(summary, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    if verbose:
        print(f"[rapport] tableaux : {RESULTS_DIR / 'tables'}\n[rapport] figures : {RESULTS_DIR / 'figures'}\n"
              f"[rapport] résumé chiffré : {out}")
    return summary
