"""Étape 6 - Expliquer les prédictions et mesurer les explications sur MovieLens.

    python scripts/03_explications.py [--split test] [--models chemins fastrp fastrp_het]
                                      [--max-users N] [--jobs N] [--light]
"""
import argparse

import _common  # noqa: F401


def main() -> None:
    from xaigraph import experiments, pipeline

    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    ap.add_argument("--models", nargs="+", default=["chemins", "fastrp", "fastrp_het"])
    ap.add_argument("--max-users", type=int, default=None)
    ap.add_argument("--jobs", type=int, default=None)
    ap.add_argument("--light", action="store_true", help="moins d'explicateurs et de valeurs de k")
    args = ap.parse_args()

    ds = _common.load_dataset()
    cfg = experiments.default_config()
    if args.light:
        cfg = experiments.default_config(explainers=experiments.LIGHT_EXPLAINERS, robust_samples=0)
    pipeline.explanation_study(ds, split=args.split, names=args.models, cfg=cfg,
                               n_jobs=args.jobs, max_users=args.max_users)


if __name__ == "__main__":
    main()
