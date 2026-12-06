"""Étape 3 - Construire et mesurer les prédicteurs (transparent et boîte noire).

    python scripts/02_predicteurs.py [--quick] [--jobs N]
"""
import argparse

import _common  # noqa: F401  (configure sys.path)
import pandas as pd


def main() -> None:
    from xaigraph import pipeline

    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="grille réduite (test rapide)")
    ap.add_argument("--reuse", action="store_true", help="réutiliser la grille déjà calculée")
    ap.add_argument("--jobs", type=int, default=None)
    args = ap.parse_args()

    ds = _common.load_dataset()
    res = pipeline.predictor_study(ds, grid=pipeline.quick_grid() if args.quick else None,
                                   n_jobs=args.jobs, reuse_selection=args.reuse)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print("\n== Sélection FastRP (validation), 10 meilleures configurations ==")
    print(res["selection"].head(10).round(4).to_string(index=False))
    print("\n== Qualité des prédicteurs ==")
    print(res["quality"].round(4).to_string(index=False))
    print("\n== Modèle transparent ==")
    print(pipeline.training.describe_path_model(res["models"]["chemins"]).to_string(index=False))
    print("\n", res["info"])


if __name__ == "__main__":
    main()
