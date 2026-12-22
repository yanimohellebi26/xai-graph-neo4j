"""Analyses complémentaires sur MovieLens.

    python scripts/05_complements.py importance [--jobs N]   # poids structurels vs importance réelle
    python scripts/05_complements.py portee [--jobs N] [--max-users N]   # portée de la boîte noire
    python scripts/05_complements.py bruit                   # les explications citent-elles le bruit ?
    python scripts/05_complements.py graines [--jobs N] [--seeds N]      # robustesse aux tirages
    python scripts/05_complements.py temoins [--jobs N] [--draws N] [--models chemins fastrp]
    python scripts/05_complements.py classement              # tête de classement contre popularité
"""
import argparse

import _common  # noqa: F401


def main() -> None:
    from xaigraph import pipeline

    ap = argparse.ArgumentParser()
    ap.add_argument("target", choices=["importance", "portee", "bruit", "graines", "temoins", "classement"])
    ap.add_argument("--jobs", type=int, default=None)
    ap.add_argument("--max-users", type=int, default=None)
    ap.add_argument("--seeds", type=int, default=5, help="nombre de graines (cible `graines`)")
    ap.add_argument("--draws", type=int, default=5, help="tirages par prédiction (cible `temoins`)")
    ap.add_argument("--models", nargs="+", default=["chemins", "fastrp"], help="modèles (cible `temoins`)")
    args = ap.parse_args()

    ds = _common.load_dataset()
    if args.target == "importance":
        pipeline.path_importance_study(ds, n_jobs=args.jobs, max_users=args.max_users)
    elif args.target == "graines":
        res = pipeline.seed_study(ds, seeds=tuple(range(args.seeds)), n_jobs=args.jobs, max_users=args.max_users)
        print(res["coefficients"].round(3).to_string(index=False))
    elif args.target == "classement":
        pipeline.ranking_study(ds)
    elif args.target == "temoins":
        pipeline.bundle_control_study(ds, names=args.models, n_draws=args.draws, n_jobs=args.jobs, max_users=args.max_users)
    elif args.target == "bruit":
        from xaigraph import structure
        from xaigraph.config import RESULTS_DIR
        table = structure.noise_study(ds)
        (RESULTS_DIR / "structure").mkdir(parents=True, exist_ok=True)
        table.to_csv(RESULTS_DIR / "structure" / "bruit_purete.csv", index=False)
    else:
        res = pipeline.reach_study(ds, n_jobs=args.jobs, max_users=args.max_users)
        print(res["quality"][["variante", "auc_global", "hit@10"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
