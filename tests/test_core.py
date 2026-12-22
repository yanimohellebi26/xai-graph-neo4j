"""Tests du coeur : instantanés, chemins, prédicteurs, explicateurs, métriques.

Chaque calcul vectorisé est comparé à une référence naïve sur un petit graphe aléatoire.
"""
import itertools
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from xaigraph.explainers import run_explainer  # noqa: E402
from xaigraph.graph import (ACTED_IN, DIRECTED, GENRE, IN_GENRE, LIKES, MOVIE, PERSON, USER,  # noqa: E402
                            TemporalGraph)
from xaigraph.instance import ModelView, make_instance  # noqa: E402
from xaigraph.metrics import characterization, evaluate_explanation, jaccard  # noqa: E402
from xaigraph.paths import enumerate_paths  # noqa: E402
from xaigraph.predictors import FastRPPredictor, PathPredictor  # noqa: E402
from xaigraph.protocol import UserCase  # noqa: E402

N_U, N_M, N_G, N_P = 12, 18, 3, 6


def random_graph(seed: int = 0) -> TemporalGraph:
    rng = np.random.default_rng(seed)
    node_type = np.array([USER] * N_U + [MOVIE] * N_M + [GENRE] * N_G + [PERSON] * N_P)
    users = np.arange(N_U)
    movies = N_U + np.arange(N_M)
    genres = N_U + N_M + np.arange(N_G)
    persons = N_U + N_M + N_G + np.arange(N_P)
    edges = {}
    for u in users:
        for m in rng.choice(movies, size=6, replace=False):
            edges[(int(u), int(m))] = (LIKES, float(rng.integers(1, 100)))
    for m in movies:
        for g in rng.choice(genres, size=2, replace=False):
            edges[(int(m), int(g))] = (IN_GENRE, 0.0)
        for p in rng.choice(persons, size=2, replace=False):
            edges[(int(p), int(m))] = (int(rng.choice([ACTED_IN, DIRECTED])), 0.0)
    keys = list(edges)
    return TemporalGraph(node_type, [a for a, _ in keys], [b for _, b in keys],
                         [edges[k][0] for k in keys], [edges[k][1] for k in keys])


def dense(g: TemporalGraph, keep: np.ndarray) -> np.ndarray:
    A = np.zeros((g.n, g.n))
    for e in np.flatnonzero(keep):
        A[g.src[e], g.dst[e]] = A[g.dst[e], g.src[e]] = 1.0
    return A


@pytest.fixture(scope="module")
def g():
    return random_graph()


def pick_pair(snap):
    """Un utilisateur et un film non aimé reliés par au moins un chemin."""
    g = snap.g
    for u in g.users:
        for m in g.movies:
            if m not in snap.neighbors(u) and len(enumerate_paths(snap, int(u), int(m))) > 5:
                return int(u), int(m)
    raise AssertionError("aucune paire utilisable")


def test_snapshot_matches_dense_and_time_filter(g):
    for t in (30.0, 60.0, np.inf):
        snap = g.snapshot(t)
        assert np.array_equal(snap.keep, g.ts < t)
        assert np.array_equal(snap.A.toarray(), dense(g, g.ts < t))
        assert np.array_equal(snap.deg, dense(g, g.ts < t).sum(1))


def test_typed_matrices_partition_adjacency_without_corrupting_it(g):
    snap = g.snapshot()
    before = snap.A.toarray().copy()
    total = sum(snap.typed(t).toarray() for t in (LIKES, IN_GENRE, ACTED_IN, DIRECTED))
    assert np.array_equal(total, before)
    assert np.array_equal(snap.A.toarray(), before)


def test_without_and_restricted(g):
    snap = g.snapshot()
    drop = np.array([0, 5, 9])
    assert np.array_equal(snap.without(drop).A.toarray(), dense(g, ~np.isin(np.arange(g.m), drop)))
    cand, sel = np.arange(20), np.array([3, 4])
    keep = np.ones(g.m, bool)
    keep[cand] = False
    keep[sel] = True
    assert np.array_equal(snap.restricted(cand, sel).A.toarray(), dense(g, keep))
    assert snap.n_edges == g.m          # l'instantané d'origine n'est pas modifié


def test_paths_match_bruteforce(g):
    snap = g.snapshot()
    A = snap.A.toarray()
    u, m = pick_pair(snap)
    paths = enumerate_paths(snap, u, m, "rw")
    ref = {(a, x) for a, x in itertools.product(range(g.n), repeat=2)
           if A[u, a] and A[a, x] and A[x, m] and a != m and x != u}
    assert set(zip(paths.m1.tolist(), paths.x.tolist())) == ref
    for k in range(len(paths)):
        for e, (a, b) in ((paths.e1[k], (u, paths.m1[k])), (paths.e2[k], (paths.m1[k], paths.x[k])),
                          (paths.e3[k], (paths.x[k], m))):
            assert {g.src[e], g.dst[e]} == {a, b}
        assert paths.w[k] == pytest.approx(1.0 / (snap.deg[paths.m1[k]] * snap.deg[paths.x[k]]))


@pytest.mark.parametrize("weighting", ["rw", "aa", "l3", "count"])
def test_path_features_all_equals_pair(g, weighting):
    snap = g.snapshot()
    pred = PathPredictor(weighting)
    for u in g.users[:4]:
        F = pred.features_all(snap, int(u))
        for m in g.movies:
            if m not in snap.neighbors(u):
                assert np.allclose(F[m], pred.features_pair(snap, int(u), int(m)), atol=1e-12)


def test_path_model_is_additive_over_paths(g):
    snap = g.snapshot()
    u, m = pick_pair(snap)
    pred = PathPredictor("rw")
    pred.beta, pred.bias, pred.scale = np.array([0.7, 0.1, 0.3, 0.5, 0.2]), -1.3, np.array([2.0, 1.0, 3.0, 1.5, 0.5])
    paths = enumerate_paths(snap, u, m, "rw")
    assert pred.logit_pair(snap, u, m) == pytest.approx(pred.bias + pred.path_contributions(snap, paths).sum())
    assert pred.logit_pair(snap.without(paths.edges), u, m) == pytest.approx(pred.bias)
    assert pred.logits_all(snap, u)[m] == pytest.approx(pred.logit_pair(snap, u, m))


@pytest.mark.parametrize("kw", [{}, {"norm_strength": -0.5}, {"self_influence": 1.0},
                                {"type_weights": (1.0, 0.0, 0.0, 0.0)}, {"degree_feats": True},
                                {"type_weights": (1.0, 0.25, 0.5, 0.5), "iter_weights": (0.0, 1.0, 1.0, 1.0)}])
def test_fastrp_rows_equal_full_on_perturbed_graph(g, kw):
    pred = FastRPPredictor(g.n, dim=16, **kw)
    pred.coef_deg = np.array([0.3, -0.2])
    snap = g.snapshot().without([1, 2, 3, 40])
    nodes = [0, 3, N_U + 2, N_U + 7]
    assert np.allclose(pred.embed_full(snap)[nodes], pred.embed_rows(snap, nodes), atol=1e-12)
    u, m = 0, N_U + 2
    assert pred.logits_all(snap, u)[m] == pytest.approx(pred.logit_pair(snap, u, m))
    state = pred.prepare(g.snapshot(), u)
    assert pred.logits_perturbed(snap, u, m, state)[m] == pytest.approx(pred.logit_pair(snap, u, m))
    assert np.array_equal(snap.like_degree(), (snap.typed(LIKES).toarray() > 0).sum(1))


@pytest.mark.parametrize("kw", [{}, {"norm_strength": 0.5, "iter_weights": (0.0, 1.0, 1.0), "degree_feats": True,
                                     "type_weights": (1.0, 0.0, 0.0, 0.0)},
                                {"self_influence": 1.0, "iter_weights": (1.0,)},
                                {"type_weights": (1.0, 0.25, 0.5, 0.5), "iter_weights": (0.0, 1.0, 1.0, 1.0)}])
def test_fastrp_perturbed_scores_recompute_every_embedding(g, kw):
    """Sur un graphe modifié, le score de chaque candidat est celui d'un recalcul complet des
    plongements (et non celui obtenu avec les plongements d'origine des autres films)."""
    pred = FastRPPredictor(g.n, dim=16, **kw)
    pred.coef, pred.coef_deg, pred.bias = np.linspace(-1.0, 1.0, 16), np.array([0.3, -0.2]), 0.1
    base = g.snapshot()
    u, m = pick_pair(base)
    snap = base.without(enumerate_paths(base, u, m).edges[::2])
    exact = pred.logits_all(snap, u)                       # état recalculé sur le graphe modifié
    z = pred.logits_perturbed(snap, u, m, pred.prepare(base, u), nodes=g.movies)
    assert np.allclose(z[g.movies], exact[g.movies], atol=1e-10)
    assert z[m] == pytest.approx(pred.logit_pair(snap, u, m))
    assert np.isnan(z[g.users]).all()
    stale = pred.prepare(base, u)["E"] @ (pred.coef * pred.embed_rows(snap, [u])[0] * pred.dim)
    assert not np.allclose(stale[g.movies] + pred.bias, exact[g.movies], atol=1e-6)   # l'ancienne approximation différait


def test_fastrp_survives_pickling(g):
    import pickle
    pred = FastRPPredictor(g.n, dim=16, type_weights=(1.0, 0.5, 0.5, 0.5))
    clone = pickle.loads(pickle.dumps(pred))
    assert np.array_equal(pred.R, clone.R)
    assert len(pickle.dumps(pred)) < pred.R.nbytes


def test_explainers_structure(g):
    snap = g.snapshot()
    u, m = pick_pair(snap)
    pred = PathPredictor("rw")
    case = UserCase(u, np.inf, "test", np.array([m]), np.array([], int), snap.neighbors(u), snap.neighbors(u))
    cand = np.setdiff1d(g.movies, snap.neighbors(u))
    inst = make_instance(pred, case, m, snap, cand)
    mv = ModelView(pred, inst)
    rng = np.random.default_rng(0)
    p = inst.paths

    top = run_explainer("chemins_topk", inst, mv, 3, rng)
    assert len(top.units) == 3 and np.allclose(np.sort(p.w[top.path_idx])[::-1], np.sort(p.w)[::-1][:3])
    assert set(top.edges) <= set(inst.C) and set(top.strict_edges) == set(p.e2[top.path_idx])

    nb = run_explainer("voisins", inst, mv, 2, rng)
    assert len(nb.edges) == 2 and all(u in (g.src[e], g.dst[e]) for e in nb.edges)
    links = run_explainer("voisins_film", inst, mv, 2, rng)
    assert len(links.edges) == 2 and all(m in (g.src[e], g.dst[e]) for e in links.edges)

    bundle = run_explainer("faisceaux", inst, mv, 2, rng)
    anchors = {a for _, a in bundle.units}
    assert set(bundle.path_idx) == set(np.flatnonzero(np.isin(p.m1, list(anchors))))

    meta = run_explainer("meta_chemins", inst, mv, len(np.unique(p.meta)), rng)
    assert set(meta.edges) == set(inst.C)

    exact = run_explainer("exact", inst, mv, 4, rng)
    contrib = pred.path_contributions(snap, p)
    assert contrib[exact.path_idx].min() >= np.sort(contrib)[::-1][3] - 1e-15

    pool = min(15, len(np.unique(p.m1))) + min(15, len(np.unique(p.x)))
    occ = run_explainer("occlusion", inst, mv, 2, rng)
    assert occ.calls == pool and len(occ.edges) == 2
    best = max(inst.logit - pred.logit_pair(snap.without([e]), u, m) for e in inst.C
               if u in (g.src[e], g.dst[e]) or m in (g.src[e], g.dst[e]))
    assert occ.extra["delta_logit"][0] == pytest.approx(best)
    again = run_explainer("occlusion", inst, mv, 1, rng)       # résultat en cache, même coût déclaré
    assert again.calls == pool and set(again.edges) <= set(occ.edges)
    cf = run_explainer("contrefactuel", inst, mv, 3, rng)
    assert 1 <= len(cf.edges) <= 3 and cf.calls > 0


def test_bundle_controls_have_the_same_size_as_the_chosen_bundles(g):
    """Témoins des faisceaux : mêmes nombres d'arêtes (chemins au hasard) ou de faisceaux (ancres au hasard)."""
    from xaigraph.controls import random_bundles, random_paths_with_edges
    from xaigraph.explainers import explain_bundles

    snap = g.snapshot()
    pred = PathPredictor("rw")
    checked = 0
    for u in g.users:
        for m in np.setdiff1d(g.movies, snap.neighbors(u))[:4]:
            case = UserCase(int(u), np.inf, "test", np.array([m]), np.array([], int), snap.neighbors(u), snap.neighbors(u))
            inst = make_instance(pred, case, int(m), snap, np.setdiff1d(g.movies, snap.neighbors(u)))
            p = inst.paths
            for k in (1, 3):
                rng = np.random.default_rng([int(u), int(m), k])
                chosen = explain_bundles(inst, k)
                paths = random_paths_with_edges(inst, chosen.edges.size, rng)
                assert paths.edges.size == chosen.edges.size                      # même taille, exactement
                assert set(paths.edges) == set(p.edges_of(paths.path_idx)) <= set(inst.C)
                assert set(paths.strict_edges) == set(p.e2[paths.path_idx])
                bundles = random_bundles(inst, k, rng)
                anchors = {a for _, a in bundles.units}
                assert len(anchors) == len(chosen.units)
                assert set(bundles.path_idx) == set(np.flatnonzero(np.isin(p.m1, list(anchors))))
                checked += 1
    assert checked > 50


def test_control_summary_is_paired_and_bounded():
    import pandas as pd
    from xaigraph.controls import CHOSEN, RANDOM_BUNDLES, RANDOM_PATHS, summarize_controls

    base = {"model": "chemins", "k": 3, "logit": 2.0, "logit_noC": 0.0, "n_edges": 9, "n_edges_strict": 3,
            "logit_only": 1.0, "rank_only": 5, "logit_strict": 1.8, "rank_strict": 2}
    rows = [{**base, "user": u, "movie": 1, "explainer": e, "tirage": d, "logit_minus": lm, "rank_minus": r}
            for u in range(8) for e, d, lm, r in ((CHOSEN, 0, 0.0, 30), (RANDOM_BUNDLES, 0, 1.0, 30),
                                                  (RANDOM_BUNDLES, 1, 1.0, 3), (RANDOM_PATHS, 0, 0.0, 30))]
    s = summarize_controls(pd.DataFrame(rows), n_boot=50).set_index("explainer")
    assert s.loc[RANDOM_BUNDLES, "flip_plus"] == 0.5 and s.loc[RANDOM_BUNDLES, "ecart_flip_plus"] == 0.5
    assert s.loc[RANDOM_BUNDLES, "ecart_nec_share"] == pytest.approx(0.5) and s.loc[RANDOM_PATHS, "ecart_nec_share"] == 0
    assert s.loc[CHOSEN, "nec_share_bas"] <= s.loc[CHOSEN, "nec_share"] <= s.loc[CHOSEN, "nec_share_haut"]
    assert (s["aretes_egales"] == 1).all()


def test_rank_counts_ties_as_half(g):
    snap = g.snapshot()
    u, m = pick_pair(snap)
    pred = PathPredictor("rw")
    case = UserCase(u, np.inf, "test", np.array([m]), np.array([], int), snap.neighbors(u), snap.neighbors(u))
    cand = np.setdiff1d(g.movies, snap.neighbors(u))
    inst = make_instance(pred, case, m, snap, cand)
    isolated = snap.without(snap.incident_edges(u))            # u n'a plus d'arête : tous les scores sont égaux
    _, rank = ModelView(pred, inst).logit_rank(isolated)
    assert rank == pytest.approx(1 + 0.5 * (cand.size - 1))


def test_fidelity_extremes_for_transparent_model(g):
    """Retirer tout C annule l'effet des chemins ; garder tout C reproduit la prédiction."""
    snap = g.snapshot()
    u, m = pick_pair(snap)
    pred = PathPredictor("rw")
    pred.bias = -2.0
    case = UserCase(u, np.inf, "test", np.array([m]), np.array([], int), snap.neighbors(u), snap.neighbors(u))
    inst = make_instance(pred, case, m, snap, np.setdiff1d(g.movies, snap.neighbors(u)))
    mv = ModelView(pred, inst)
    full = run_explainer("meta_chemins", inst, mv, 10, np.random.default_rng(0))
    res = evaluate_explanation(inst, mv, full)
    assert res["logit_minus"] == pytest.approx(pred.bias)
    assert res["logit_only"] == pytest.approx(inst.logit)
    one = run_explainer("chemins_topk", inst, mv, 1, np.random.default_rng(0))
    kept = enumerate_paths(inst.snap.restricted(inst.C, one.edges), u, m)
    assert len(kept) == 1 and (kept.m1[0], kept.x[0]) == (inst.paths.m1[one.path_idx[0]], inst.paths.x[one.path_idx[0]])
    strict = enumerate_paths(inst.snap.without(one.strict_edges), u, m)
    assert len(strict) == len(inst.paths) - 1


def test_logit_decomposition_is_exact(g):
    snap = g.snapshot()
    u, m = pick_pair(snap)
    path = PathPredictor("rw")
    path.beta, path.bias = np.array([0.7, 0.1, 0.3, 0.5, 0.2]), -1.3
    assert sum(path.decompose(snap, u, m).values()) == pytest.approx(path.logit_pair(snap, u, m))
    frp = FastRPPredictor(g.n, dim=16, degree_feats=True)
    frp.coef_deg, frp.bias = np.array([0.4, -0.1]), 0.25
    assert sum(frp.decompose(snap, u, m).values()) == pytest.approx(frp.logit_pair(snap, u, m))


def test_synthetic_generator_and_variants():
    from xaigraph.evaluation import eligible_cases
    from xaigraph.synthetic import add_noise, make_synthetic, sparsify

    ds = make_synthetic(n_users=60, n_items=90, avg_deg=12, n_comm=3, noise=0.25, seed=1)
    g = ds.graph
    likes = g.etype == LIKES
    assert ds.meta["noise_edge"].sum() > 0 and not ds.meta["noise_edge"][~likes].any()
    snap = g.snapshot(0.5)
    for case in ds.cases:
        assert not set(case.pos) & set(snap.neighbors(case.user))        # cibles absentes de l'instantané
        assert set(snap.neighbors(case.user)) == set(case.seen)
    assert sum(1 for _ in eligible_cases(ds, "test")) > 0

    sparse = sparsify(ds, 0.5, seed=0)
    assert int((sparse.graph.etype == LIKES).sum()) == int(round(0.5 * likes.sum()))
    assert int((sparse.graph.etype != LIKES).sum()) == int((~likes).sum())

    noisy = add_noise(ds, 0.5, seed=0)
    added = noisy.graph.m - g.m
    assert 0 < added <= int(round(0.5 * likes.sum())) and noisy.meta["noise_edge"].sum() == added
    for old, new in zip(ds.cases, noisy.cases):
        assert set(old.seen) <= set(new.seen) and np.array_equal(old.pos, new.pos)
        assert not set(new.pos) & set(noisy.graph.snapshot(0.5).neighbors(new.user))


def test_label_window_stops_at_split_boundary():
    """Les cibles d'un utilisateur d'apprentissage / de validation s'arrêtent à la coupe de sa période."""
    import pandas as pd
    from xaigraph.protocol import build_dataset

    users = pd.DataFrame({"userId": ["1", "2", "3"], "tPred": [10.0, 30.0, 50.0], "tLabel": [20.0, 40.0, np.nan],
                          "split": ["train", "valid", "test"]})
    movies = pd.DataFrame({"movieId": [str(i) for i in range(1, 7)], "title": list("abcdef"),
                           "availableFrom": [1.0] * 6})
    rated = pd.DataFrame({"userId": ["1"] * 4 + ["2"] * 4 + ["3"] * 3,
                          "movieId": ["1", "2", "3", "4", "1", "2", "3", "5", "1", "2", "6"],
                          "rating": [5, 5, 2, 5, 5, 4, 5, 1, 5, 5, 5],
                          "ts": [5, 12, 15, 25, 20, 35, 45, 60, 40, 55, 99]})
    tables = {"users": users, "movies": movies, "genres": pd.DataFrame({"name": ["g"]}),
              "persons": pd.DataFrame({"tmdbId": ["p"], "name": ["P"]}), "rated": rated,
              "in_genre": pd.DataFrame({"movieId": ["1"], "genre": ["g"]}),
              "acted_in": pd.DataFrame({"tmdbId": ["p"], "movieId": ["1"]}),
              "directed": pd.DataFrame({"tmdbId": ["p"], "movieId": ["2"]}),
              "protocol": pd.DataFrame({"likeThreshold": [4.0], "histFrac": [0.8], "cutTrain": [20.0],
                                        "cutValid": [40.0]})}
    ds = build_dataset(tables)
    node = {str(i): 2 + i for i in range(1, 7)}            # utilisateurs 0..2, films 3..8
    train, valid, test = ds.cases
    assert train.pos.tolist() == [node["2"]] and train.neg.tolist() == [node["3"]]      # le film 4 (date 25) est hors fenêtre
    assert sorted(train.rated.tolist()) == [node["1"], node["2"], node["3"]]
    assert valid.pos.tolist() == [node["2"]] and valid.neg.size == 0                    # dates 45 et 60 hors fenêtre
    assert sorted(test.pos.tolist()) == [node["2"], node["6"]]                          # pas de borne en test
    # la relation écartée reste dans le graphe : visible dans les instantanés postérieurs seulement
    assert node["4"] in ds.graph.snapshot(30.0).neighbors(0) and node["4"] not in ds.graph.snapshot(20.0).neighbors(0)
    # même résultat quand l'export ne contient pas tLabel (repli sur les coupes du protocole)
    ds2 = build_dataset({**tables, "users": users.drop(columns="tLabel")})
    assert [c.pos.tolist() for c in ds2.cases] == [c.pos.tolist() for c in ds.cases]


def test_adaptive_rules_on_handmade_table():
    import warnings

    import pandas as pd
    from xaigraph import adaptive as ad

    def row(inst, explainer, k, nec, suf, cov, units=None, edges=10):
        return {"dataset": "d", "model": "chemins", "user": inst, "movie": 0, "n_eff": 5.0, "n_paths": 9,
                "explainer": explainer, "k": k, "nec_share": nec, "suf_share": suf, "weight_coverage": cov,
                "n_units": k if units is None else units, "n_edges": edges}

    rows = [
        # A : réussite dès 3 chemins
        row(0, "chemins_topk", 1, 0.2, 0.9, 0.3), row(0, "chemins_topk", 3, 0.6, 0.9, 0.7),
        row(0, "faisceaux", 1, 0.9, 0.9, 0.9), row(0, "meta_chemins", 1, 1.0, 1.0, 1.0),
        # B : les chemins échouent, 3 faisceaux réussissent
        row(1, "chemins_topk", 1, 0.1, 0.9, 0.1), row(1, "chemins_topk", 3, 0.2, 0.9, 0.2),
        row(1, "faisceaux", 1, 0.4, 0.9, 0.4), row(1, "faisceaux", 3, 0.7, 0.8, 0.6),
        row(1, "meta_chemins", 1, 1.0, 1.0, 1.0), row(1, "voisins", 3, 0.3, 0.0, 0.5),
        # C : rien ne réussit (suffisance insuffisante) -> repli sur le méta-chemin le plus complet
        row(2, "chemins_topk", 1, 0.9, 0.1, 0.9), row(2, "faisceaux", 1, 0.9, 0.2, 0.95),
        row(2, "meta_chemins", 1, 0.9, 0.3, 0.6), row(2, "meta_chemins", 2, 1.0, 0.4, 1.0, units=2),
    ]
    applied = ad.apply_rules(pd.DataFrame(rows), tau=0.5, budget=7, tau_c=0.5)
    get = lambda inst, rule: applied[(applied.user == inst) & (applied.rule == rule)].iloc[0]

    a = get(0, ad.RULE_MODEL)
    assert (a.level, a.n_units, a.success, a.calls) == ("chemins", 3, 1.0, 1 + 2 * 2)
    b = get(1, ad.RULE_MODEL)
    assert (b.level, b.n_units, b.success, b.calls) == ("faisceaux", 3, 1.0, 1 + 2 * 4)
    c = get(2, ad.RULE_MODEL)
    assert (c.level, c.n_units, c.success, c.calls) == ("méta-chemins", 2, 0.0, 1 + 2 * 4)

    assert get(0, ad.RULE_STRUCT).level == "chemins" and get(0, ad.RULE_STRUCT).n_units == 3
    assert get(1, ad.RULE_STRUCT).level == "faisceaux" and get(1, ad.RULE_STRUCT).success == 1.0
    assert get(2, ad.RULE_STRUCT).level == "chemins" and get(2, ad.RULE_STRUCT).success == 0.0
    assert get(0, ad.RULE_ORACLE).n_units == 1 and get(0, ad.RULE_ORACLE).level == "faisceaux"
    assert get(1, "fixe : 3 voisins").nec_share == 0.3 and np.isnan(get(0, "fixe : 3 voisins").nec_share)
    assert get(0, "fixe : 3 chemins").success == 1.0 and get(1, "fixe : 3 chemins").success == 0.0

    summary = ad.summarize_rules(applied)
    model_rule = summary[summary.rule == ad.RULE_MODEL].iloc[0]
    assert model_rule.reussite == pytest.approx(2 / 3)
    assert ad.calibrate_tau_c(pd.DataFrame(rows), tau=0.5, budget=7, grid=(0.5, 0.99))["chemins"] == 0.5

    # regroupement par tranche catégorielle : une modalité absente ne crée pas de ligne vide,
    # quelle que soit la version de pandas (le défaut de `observed` a changé entre pandas 2 et 3)
    binned = applied.assign(tranche=pd.Categorical(["a"] * len(applied), categories=["a", "vide"]))
    with warnings.catch_warnings():
        warnings.simplefilter("error", FutureWarning)
        by_bin = ad.summarize_rules(binned, by=("model", "tranche"))
    assert by_bin["tranche"].tolist() == ["a"] and by_bin["instances"].sum() == len(applied)

    # critère décisionnel : seuls comptent la bascule (retrait) et le maintien (conservation seule)
    decision = pd.DataFrame(rows).assign(flip_plus=0.0, kept_only=1.0)
    decision.loc[(decision.user == 0) & (decision.explainer == "faisceaux"), "flip_plus"] = 1.0
    decision.loc[(decision.user == 1) & (decision.explainer == "meta_chemins"), "flip_plus"] = 1.0
    applied = ad.apply_rules(decision, budget=7, tau_c=0.5, criterion="decision")
    get = lambda inst, rule: applied[(applied.user == inst) & (applied.rule == rule)].iloc[0]
    assert (get(0, ad.RULE_MODEL).level, get(0, ad.RULE_MODEL).success) == ("faisceaux", 1.0)
    assert (get(1, ad.RULE_MODEL).level, get(1, ad.RULE_MODEL).success) == ("méta-chemins", 1.0)
    assert get(2, ad.RULE_MODEL).success == 0.0 and get(0, "fixe : 3 chemins").success == 0.0

    # règle hybride : au-delà du seuil de redondance, les chemins isolés ne sont pas testés
    applied = ad.apply_rules(pd.DataFrame(rows), tau=0.5, budget=7, tau_c=0.5, n_eff_min=3.0)
    h = applied[(applied.user == 0) & (applied.rule == ad.RULE_HYBRID)].iloc[0]
    assert (h.level, h.n_units, h.success, h.calls) == ("faisceaux", 1, 1.0, 1 + 2 * 1)
    applied = ad.apply_rules(pd.DataFrame(rows), tau=0.5, budget=7, tau_c=0.5, n_eff_min=10.0)
    h = applied[(applied.user == 0) & (applied.rule == ad.RULE_HYBRID)].iloc[0]
    assert (h.level, h.n_units, h.calls) == ("chemins", 3, 1 + 2 * 2)
    assert ad.calibrate_n_eff_min(pd.DataFrame(rows), tau=0.5, grid=(3, 10))["chemins"] == 10.0


def test_paired_gaps_compare_the_same_users():
    import pandas as pd
    from xaigraph.evaluation import paired_gaps

    users = np.arange(20)
    ref = pd.DataFrame({"predicteur": "popularite", "user": users, "auc": 0.5, "hit@10": 0.0, "ndcg@10": 0.0, "mrr": users / 100})
    other = ref.assign(predicteur="m", mrr=ref["mrr"] + 0.1).sample(frac=1, random_state=0)     # ordre différent
    gaps = paired_gaps(pd.concat([ref, other]), n_boot=100).set_index(["predicteur", "mesure"])
    r = gaps.loc[("m", "mrr")]
    assert r["ecart"] == pytest.approx(0.1) and r["ecart_bas"] == pytest.approx(0.1) == r["ecart_haut"]
    assert (r["gagnants"], r["perdants"]) == (20, 0) and np.isnan(gaps.loc[("popularite", "mrr"), "ecart"])


def test_metric_helpers():
    assert jaccard([1, 2, 3], [2, 3, 4]) == pytest.approx(0.5)
    assert jaccard([], []) == 1.0
    assert characterization(1.0, 0.0) == pytest.approx(1.0)
    assert characterization(0.5, 0.5) == pytest.approx(0.5)
    assert characterization(0.0, 0.0) == 0.0
    assert characterization(0.8, 0.1) == pytest.approx(1 / (0.5 / 0.8 + 0.5 / 0.9))


def test_shares_are_undefined_when_removing_all_paths_does_not_lower_the_score():
    import pandas as pd

    from xaigraph.metrics import add_derived

    df = pd.DataFrame({"logit": [2.0, 2.0], "logit_noC": [0.0, 3.0],      # effet total des chemins : +2, puis -1
                       "logit_minus": [1.0, 3.2], "logit_only": [1.5, 2.5], "logit_strict": [1.5, 2.5],
                       "rank_minus": [12, 3], "rank_only": [4, 2], "rank_strict": [5, 2]})
    out = add_derived(df)
    assert out.loc[0, "nec_share"] == pytest.approx(0.5) and out.loc[0, "suf_share"] == pytest.approx(0.75)
    assert np.isnan(out.loc[1, "nec_share"]) and np.isnan(out.loc[1, "suf_share"])
    assert np.isnan(out.loc[1, "nec_share_strict"])
    # le critère décisionnel, lui, reste défini
    assert (out.loc[1, "flip_plus"], out.loc[1, "kept_only"]) == (0.0, 1.0)
