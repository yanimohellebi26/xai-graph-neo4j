"""Étape 7 - Faire varier la structure du graphe et observer les explications.

    python scripts/04_structure.py synthetic [--light] [--seeds 3] [--jobs N]
    python scripts/04_structure.py movielens [--light] [--max-users N] [--jobs N]
"""
import argparse

import _common  # noqa: F401


def main() -> None:
    from xaigraph import pipeline

    ap = argparse.ArgumentParser()
    ap.add_argument("target", choices=["synthetic", "movielens"])
    ap.add_argument("--light", action="store_true", help="grille réduite")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--max-users", type=int, default=None)
    ap.add_argument("--jobs", type=int, default=None)
    args = ap.parse_args()

    if args.target == "synthetic":
        res = pipeline.structure_study_synthetic(args.light, tuple(range(args.seeds)), args.jobs)
    else:
        res = pipeline.structure_study_movielens(_common.load_dataset(), args.light, args.jobs,
                                                 args.max_users)
    cols = [c for c in ("family", "value", "seed", "predicteur", "utilisateurs", "auc_global", "hit@10")
            if c in res["quality"].columns]
    print(res["quality"][cols].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
