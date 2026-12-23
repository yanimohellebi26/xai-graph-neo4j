"""L'explorateur de la page web : même score que Python, mesures de l'étude, rien de privé."""
import json
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "site" / "explorateur.json").read_text(encoding="utf-8"))


@pytest.mark.skipif(shutil.which("node") is None, reason="Node absent")
def test_browser_score_equals_python():
    run = subprocess.run(["node", str(ROOT / "tests" / "explorateur.mjs")], capture_output=True, text=True, check=True)
    out = json.loads(run.stdout)
    assert out["nombre"]["complet"] == 2 * len(DATA["cas"])
    assert out["nombre"]["enregistres"] > 400 and out["nombre"]["libres"] == 6 * len(DATA["cas"])
    for kind, gap in out["ecart"].items():
        assert gap < 1e-6, kind


def test_measures_are_those_of_the_study():
    runs = pd.read_parquet(ROOT / "results" / "movielens" / "explications_chemins_test.parquet")
    for case in DATA["cas"]:
        same = runs[((runs["logit"] - case["logit"]).abs() < 1e-9) & (runs["n_paths"] == len(case["a"]))]
        assert same.groupby(["user", "movie"]).ngroups == 1
        assert case["rang"] == same["rank"].iloc[0] and case["rang"] <= 3
        for name, by_k in case["mesures"].items():
            for k, values in by_k.items():
                row = same[(same["explainer"] == name) & (same["k"] == int(k))].iloc[0]
                assert values == row[["logit_minus", "rank_minus", "logit_only", "rank_only"]].tolist()


def test_nothing_private_is_published():
    """Ni note, ni date, ni identifiant des autres utilisateurs ; quatorze titres de films aimés au plus."""
    assert len({c["utilisateur"] for c in DATA["cas"]}) == len(DATA["cas"]) == 15
    for case in DATA["cas"]:
        assert set(case) == {"utilisateur", "film", "logit", "rang", "logit_sans", "n_eff", "deg_u", "aimes",
                             "liens", "a", "x", "t", "familles", "mesures"}
        assert all(name is None for _, kind, name in case["liens"] if kind == 0)
        assert sum(name is not None for _, name in case["aimes"]) <= 14
