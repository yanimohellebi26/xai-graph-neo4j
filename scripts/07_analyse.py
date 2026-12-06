"""Tableaux, figures et résumé chiffré à partir des résultats enregistrés.

    python scripts/07_analyse.py
"""
import _common  # noqa: F401
import numpy as np


def example_figures() -> None:
    """Deux explications dessinées et chiffrées : une prédiction peu redondante, une très redondante."""
    import json

    from xaigraph import pipeline, plots_extra
    from xaigraph.config import RESULTS_DIR
    from xaigraph.explainers import run_explainer
    from xaigraph.instance import ModelView, make_instance
    from xaigraph.metrics import evaluate_explanation
    from xaigraph.paths import CF
    from xaigraph.protocol import candidates

    ds = _common.load_dataset()
    g = ds.graph
    model = pipeline.load_models()["chemins"]
    rng = np.random.default_rng(0)
    facts = {}
    for user_id, name in (("11", "exemple_explication_peu_redondante"), ("26", "exemple_explication_redondante")):
        case = next(c for c in ds.cases if g.node_key[c.user] == user_id)
        snap = g.snapshot(case.t)
        cand = candidates(snap, case)
        z = model.logits_all(snap, case.user)
        m = int(cand[np.argsort(-z[cand], kind="stable")[0]])
        inst = make_instance(model, case, m, snap, cand)
        p = inst.paths
        n_eff = p.n_eff()
        shown = f"{n_eff:.1f}".replace(".", ",") if n_eff < 10 else f"{n_eff:.0f}"
        title = (f"Pourquoi recommander « {g.node_name[m]} » à l'utilisateur {user_id} ? "
                 f"Top-3 des {len(p)} chemins ($N_{{eff}}$ = {shown})")
        print(plots_extra.fig_example(snap, p, p.order()[:3], title, name))

        mv = ModelView(model, inst)
        logit_no_c = mv.logit(snap.without(inst.C))
        delta = inst.logit - logit_no_c
        anchors, counts = np.unique(p.m1, return_counts=True)
        weights = np.bincount(np.searchsorted(anchors, p.m1), weights=p.w)
        best = int(np.argmax(weights))
        cf = p.meta == CF
        fact = {"utilisateur": user_id, "film": g.node_name[m], "chemins": len(p), "n_eff": n_eff,
                "films_ancres": int(anchors.size), "probabilite": float(1 / (1 + np.exp(-inst.logit))),
                "probabilite_sans_chemins": float(1 / (1 + np.exp(-logit_no_c))),
                "meilleur_film_ancre": g.node_name[int(anchors[best])], "chemins_du_meilleur_film": int(counts[best]),
                "cf_utilisateurs": int(np.unique(p.x[cf]).size), "cf_films": int(np.unique(p.m1[cf]).size),
                "cf_chemins": int(cf.sum())}
        for label, explainer, k in (("top3_chemins", "chemins_topk", 3), ("un_faisceau", "faisceaux", 1),
                                    ("un_meta_chemin", "meta_chemins", 1)):
            expl = run_explainer(explainer, inst, mv, k, rng)
            r = evaluate_explanation(inst, mv, expl)
            fact[label] = {"aretes": int(expl.edges.size),
                           "necessite": float((inst.logit - r["logit_minus"]) / delta),
                           "suffisance": float((r["logit_only"] - logit_no_c) / delta)}
        facts[name] = fact
    (RESULTS_DIR / "exemples.json").write_text(json.dumps(facts, indent=1, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    from xaigraph import report

    report.build_all()
    try:
        example_figures()
    except FileNotFoundError as exc:
        print("[rapport] figures d'exemple ignorées :", exc)


if __name__ == "__main__":
    main()
