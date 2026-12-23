"""Exporte vers `site/explorateur.json` les prédictions de test que l'on manipule sur la page web.

    python scripts/09_explorateur.py [--n 15]

Le modèle transparent est une somme sur les chemins : la page peut donc refaire son calcul exact
après une intervention (retirer ou garder des arêtes), à condition de connaître les chemins, leurs
deux degrés et les coefficients. Les rangs, eux, demandent de noter tous les films candidats : ils
sont repris tels quels de `results/movielens/explications_chemins_test.parquet`.

Ce qui n'est pas exporté : les notes, les dates, l'identifiant des autres utilisateurs, et le titre
des films aimés qui n'apparaissent pas dans les listes de la page.

Le script écrit aussi `tests/donnees/explorateur_libres.json` : des interventions tirées au hasard et
évaluées par le modèle Python, que le calcul de la page doit retrouver (tests/test_explorateur.py).
"""
import argparse
import json
import re

import _common
import numpy as np
import pandas as pd

LISTED = 7                 # longueur des listes de la page : seuls les films aimés qu'elles citent sont nommés
MAX_PATHS, MAX_LIKES = 3400, 110
FORCED = ((10, 5070), (25, 2959))   # les deux exemples commentés dans le chapitre des résultats
KS = {"chemins_topk": (1, 2, 3, 5, 7, 10, 20), "faisceaux": (1, 2, 3, 5, 7), "meta_chemins": (1, 2, 3)}
MEASURES = ("logit_minus", "rank_minus", "logit_only", "rank_only")


def readable(title: str) -> str:
    """« Avengers, The (alias) » devient « The Avengers »."""
    title = re.sub(r"\s*\(.*\)\s*$", "", title)
    return re.sub(r"^(.*), (The|A|An|Le|La|Les|L')$", r"\2 \1", title)


def choose(inst: pd.DataFrame, n: int) -> pd.DataFrame:
    """n prédictions régulièrement espacées en log(N_eff), sans répéter ni utilisateur ni film."""
    ok = inst[(inst["n_paths"] <= MAX_PATHS) & (inst["deg_u"] <= MAX_LIKES)].reset_index(drop=True)
    x = np.log(ok["n_eff"].to_numpy())
    pairs = list(zip(ok["user"], ok["movie"]))
    taken = [pairs.index(p) for p in FORCED]
    targets = np.linspace(x.min(), x.max(), n).tolist()
    for i in taken:                          # chaque exemple imposé occupe la cible la plus proche
        targets.pop(int(np.argmin([abs(t - x[i]) for t in targets])))
    for t in targets:
        users, movies = set(ok["user"][taken]), set(ok["movie"][taken])
        free = [i for i in range(len(ok)) if ok["user"][i] not in users and ok["movie"][i] not in movies]
        taken.append(min(free, key=lambda i: (abs(x[i] - t), i)))
    return ok.iloc[taken].sort_values("n_eff")


def main() -> None:
    from xaigraph.config import ROOT
    from xaigraph.explainers import _anchor_ranking, explain_meta
    from xaigraph.instance import make_instance
    from xaigraph.paths import META_PATHS
    from xaigraph.predictors import PathPredictor
    from xaigraph.protocol import candidates

    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=15)
    args = ap.parse_args()

    res = ROOT / "results"
    inst_table = pd.read_csv(res / "movielens" / "instances_chemins_test.csv")
    runs = pd.read_parquet(res / "movielens" / "explications_chemins_test.parquet")
    coef = pd.read_csv(res / "predicteurs" / "modele_chemins.csv").set_index("meta_chemin").loc[list(META_PATHS)]
    pred = PathPredictor("rw")
    pred.beta, pred.scale = coef["beta"].to_numpy(), coef["echelle"].to_numpy()
    pred.bias = float(inst_table["part_biais"].iloc[0])

    ds = _common.load_dataset()
    g = ds.graph
    cases = {c.user: c for c in ds.cases}
    rng = np.random.default_rng(0)
    out, free = [], []
    for row in choose(inst_table, args.n).itertuples():
        case = cases[row.user]
        snap = g.snapshot(case.t)
        inst = make_instance(pred, case, int(row.movie), snap, candidates(snap, case), evaluate=False)
        p = inst.paths
        logit = pred.logit_pair(snap, inst.u, inst.m)
        assert abs(logit - row.logit) < 1e-9, "le graphe ou le modèle diffère de celui des résultats"

        anchors, _ = _anchor_ranking(inst)                    # du plus lié au moins lié
        links = np.unique(p.x)
        links = links[np.lexsort((links, g.node_type[links]))]
        a_of, x_of = {int(a): i for i, a in enumerate(anchors)}, {int(x): i for i, x in enumerate(links)}
        order = p.order()                                     # les chemins sont exportés du plus lourd au plus léger
        named = {*range(LISTED), *(a_of[int(a)] for a in p.m1[order[:LISTED]])}
        measures = {}
        for name, ks in KS.items():
            r = runs[(runs["user"] == row.user) & (runs["movie"] == row.movie) & (runs["explainer"] == name)]
            measures[name] = {str(k): [float(v) for v in r[r["k"] == k].iloc[0][list(MEASURES)]]
                              for k in ks if k == 1 or name != "meta_chemins" or k <= row.n_meta}
        out.append({
            "utilisateur": int(g.node_key[inst.u]), "film": readable(g.node_name[inst.m]),
            "logit": logit, "rang": float(row.rank), "logit_sans": float(row.logit_noC), "n_eff": float(row.n_eff),
            "deg_u": int(snap.deg[inst.u]),
            "aimes": [[int(snap.deg[a]), readable(g.node_name[a]) if i in named else None]
                      for i, a in enumerate(anchors)],
            # type : 0 utilisateur, 2 genre, 3 personne ; le nom d'un autre utilisateur n'est jamais publié
            "liens": [[int(snap.deg[x]), int(g.node_type[x]), g.node_name[x] if g.node_type[x] else None]
                      for x in links],
            "a": [a_of[int(p.m1[i])] for i in order], "x": [x_of[int(p.x[i])] for i in order],
            "t": "".join(str(int(p.meta[i])) for i in order),
            "familles": [int(t) for _, t in explain_meta(inst, len(META_PATHS)).units],
            "mesures": measures,
        })
        for mode in ("retirer", "garder"):
            for size in (1, 4, 40):
                pos = np.sort(rng.choice(len(p), size=min(size, len(p)), replace=False))
                edges = p.edges_of(order[pos])
                changed = snap.without(edges) if mode == "retirer" else snap.restricted(inst.C, edges)
                free.append({"cas": len(out) - 1, "mode": mode, "chemins": pos.tolist(),
                             "logit": pred.logit_pair(changed, inst.u, inst.m)})
        print(f"{row.n_eff:8.1f}  {len(p):5d} chemins  utilisateur {out[-1]['utilisateur']:4d}  {out[-1]['film']}")

    data = {"familles": list(META_PATHS), "coef": (pred.beta / pred.scale).tolist(), "biais": pred.bias, "cas": out}
    site, fixture = ROOT / "site" / "explorateur.json", ROOT / "tests" / "donnees" / "explorateur_libres.json"
    fixture.parent.mkdir(exist_ok=True)
    site.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    fixture.write_text(json.dumps(free, separators=(",", ":")), encoding="utf-8")
    print(f"{site.relative_to(ROOT)} : {site.stat().st_size / 1024:.0f} Ko, {len(free)} interventions de contrôle")


if __name__ == "__main__":
    main()
