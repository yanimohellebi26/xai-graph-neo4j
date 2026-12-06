"""Graphes de structure contrôlée (étape 7) : générateur synthétique et variantes de MovieLens.

Générateur : graphe biparti utilisateur-objet à communautés plantées (modèle à blocs
stochastique corrigé par les degrés), avec un noeud "attribut" par communauté.
Paramètres : taille, densité, force des communautés, hétérogénéité des degrés, bruit.
"""
from __future__ import annotations

import numpy as np

from .graph import GENRE, IN_GENRE, LIKES, MOVIE, USER, TemporalGraph
from .protocol import Dataset, UserCase

T_HISTORY, T_PRED, T_TARGET = 0.0, 0.5, 1.0


def make_synthetic(n_users: int = 400, n_items: int = 600, avg_deg: float = 20.0, n_comm: int = 8,
                   mixing: float = 0.2, pop_exponent: float = 0.8, noise: float = 0.0,
                   attr_fidelity: float = 0.8, test_frac: float = 0.2, seed: int = 0,
                   name: str | None = None) -> Dataset:
    """Graphe synthétique.

    mixing       : part des arêtes d'un utilisateur tirées hors de sa communauté
                   (0 = communautés parfaites, 1 = aucune structure communautaire) ;
    pop_exponent : exposant de la loi de popularité des objets (0 = degrés homogènes) ;
    noise        : arêtes aléatoires ajoutées à l'historique, en proportion des arêtes vraies.
    """
    rng = np.random.default_rng(seed)
    cu = rng.integers(0, n_comm, n_users)
    ci = rng.integers(0, n_comm, n_items)
    pop = (rng.permutation(n_items) + 1.0) ** (-pop_exponent)
    degs = np.clip(rng.poisson(avg_deg, n_users), 7, max(7, n_items // 2))
    item_node = n_users + np.arange(n_items)
    attr_node = n_users + n_items + np.arange(n_comm)

    src, dst, etype, ts, is_noise = [], [], [], [], []
    cases = []
    splits = rng.choice(["train", "valid", "test"], size=n_users, p=[0.6, 0.2, 0.2])
    for u in range(n_users):
        d = int(degs[u])
        own = np.flatnonzero(ci == cu[u])
        n_in = min(int(rng.binomial(d, 1.0 - mixing)), own.size)
        chosen = rng.choice(own, size=n_in, replace=False, p=pop[own] / pop[own].sum()) if n_in else own[:0]
        rest = np.setdiff1d(np.arange(n_items), chosen)
        extra = rng.choice(rest, size=d - n_in, replace=False, p=pop[rest] / pop[rest].sum())
        items = np.concatenate([chosen, extra])
        rng.shuffle(items)
        n_test = max(1, int(round(test_frac * d)))
        target, hist = items[:n_test], items[n_test:]
        n_noise = int(round(noise * hist.size))
        pool = np.setdiff1d(np.arange(n_items), items)
        spurious = rng.choice(pool, size=min(n_noise, pool.size), replace=False) if n_noise else pool[:0]
        for arr, t, flag in ((hist, T_HISTORY, False), (spurious, T_HISTORY, True), (target, T_TARGET, False)):
            src.extend([u] * arr.size)
            dst.extend(item_node[arr].tolist())
            etype.extend([LIKES] * arr.size)
            ts.extend([t] * arr.size)
            is_noise.extend([flag] * arr.size)
        seen = np.sort(item_node[np.concatenate([hist, spurious])])
        cases.append(UserCase(user=u, t=T_PRED, split=str(splits[u]), pos=np.sort(item_node[target]),
                              neg=np.zeros(0, np.int64), seen=seen,
                              rated=np.sort(item_node[np.concatenate([items, spurious])])))
    faithful = rng.random(n_items) < attr_fidelity
    attr = np.where(faithful, ci, rng.integers(0, n_comm, n_items))
    src.extend(item_node.tolist())
    dst.extend(attr_node[attr].tolist())
    etype.extend([IN_GENRE] * n_items)
    ts.extend([-1.0] * n_items)
    is_noise.extend([False] * n_items)

    node_type = np.concatenate([np.full(n_users, USER), np.full(n_items, MOVIE), np.full(n_comm, GENRE)])
    names = ([f"u{i}" for i in range(n_users)] + [f"i{i}" for i in range(n_items)]
             + [f"a{i}" for i in range(n_comm)])
    graph = TemporalGraph(node_type, src, dst, etype, ts, node_name=names)
    params = dict(n_users=n_users, n_items=n_items, avg_deg=avg_deg, n_comm=n_comm, mixing=mixing,
                  pop_exponent=pop_exponent, noise=noise, attr_fidelity=attr_fidelity, seed=seed)
    meta = {"params": params, "noise_edge": np.asarray(is_noise, dtype=bool),
            "community": np.concatenate([cu, ci, np.arange(n_comm)])}
    return Dataset(name=name or "synthetique", graph=graph, cases=cases, meta=meta)


def _rebuild(ds: Dataset, keep: np.ndarray, extra=None, name: str = "", cases=None) -> Dataset:
    g = ds.graph
    src, dst, etype, ts = g.src[keep], g.dst[keep], g.etype[keep], g.ts[keep]
    noise = np.zeros(src.size, dtype=bool)
    if extra is not None:
        src, dst = np.concatenate([src, extra[0]]), np.concatenate([dst, extra[1]])
        etype = np.concatenate([etype, np.full(extra[0].size, LIKES)])
        ts = np.concatenate([ts, extra[2]])
        noise = np.concatenate([noise, np.ones(extra[0].size, dtype=bool)])
    graph = TemporalGraph(g.node_type, src, dst, etype, ts, node_name=g.node_name, node_key=g.node_key)
    return Dataset(name=name, graph=graph, cases=cases or ds.cases, meta={**ds.meta, "noise_edge": noise})


def sparsify(ds: Dataset, keep_frac: float, seed: int = 0) -> Dataset:
    """Variante moins dense : ne conserve qu'une fraction des relations LIKES observées."""
    g = ds.graph
    rng = np.random.default_rng(seed)
    likes = np.flatnonzero(g.etype == LIKES)
    drop = rng.choice(likes, size=int(round((1.0 - keep_frac) * likes.size)), replace=False)
    keep = np.ones(g.m, dtype=bool)
    keep[drop] = False
    return _rebuild(ds, keep, name=f"{ds.name}-densite{int(round(keep_frac * 100))}")


def add_noise(ds: Dataset, frac: float, seed: int = 0) -> Dataset:
    """Variante bruitée : ajoute des relations LIKES aléatoires (même utilisateur, même date,
    film tiré au hasard parmi ceux disponibles), en proportion `frac` des relations existantes."""
    g = ds.graph
    rng = np.random.default_rng(seed)
    likes = np.flatnonzero(g.etype == LIKES)
    avail = np.full(g.n, np.inf)
    static = np.flatnonzero(g.etype != LIKES)
    for arr in (g.src[static], g.dst[static]):
        np.minimum.at(avail, arr, g.ts[static])
    # films déjà reliés à l'utilisateur, à n'importe quelle date : une arête par paire au plus
    full = g.snapshot()
    rated = {c.user: set(c.rated.tolist()) | set(full.neighbors(c.user).tolist()) for c in ds.cases}
    movies = g.movies
    order = np.argsort(avail[movies], kind="stable")
    sorted_avail = avail[movies][order]
    new_u, new_m, new_t = [], [], []
    for e in rng.choice(likes, size=int(round(frac * likes.size)), replace=True):
        u, t = int(g.src[e]), float(g.ts[e])
        n_avail = int(np.searchsorted(sorted_avail, t, side="left"))   # films disponibles avant t
        if n_avail == 0:
            continue
        for _ in range(20):
            m = int(movies[order[rng.integers(n_avail)]])
            if m not in rated.setdefault(u, set()):
                rated[u].add(m)
                new_u.append(u)
                new_m.append(m)
                new_t.append(t)
                break
    extra = (np.array(new_u, np.int32), np.array(new_m, np.int32), np.array(new_t, float))
    by_user: dict[int, list] = {}
    for u, m, t in zip(new_u, new_m, new_t):
        by_user.setdefault(u, []).append((m, t))
    cases = []
    for c in ds.cases:
        add = by_user.get(c.user, [])
        seen = np.union1d(c.seen, [m for m, t in add if t < c.t]).astype(np.int64)
        cases.append(UserCase(c.user, c.t, c.split, c.pos, c.neg, seen,
                              np.union1d(c.rated, [m for m, _ in add]).astype(np.int64)))
    return _rebuild(ds, np.ones(g.m, dtype=bool), extra,
                    name=f"{ds.name}-bruit{int(round(frac * 100))}", cases=cases)
