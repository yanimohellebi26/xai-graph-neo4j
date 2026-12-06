"""Chemins de longueur 3 entre un utilisateur u et un film m : u - m1 - x - m.

Dans un graphe biparti utilisateur-film, u et m n'ont aucun voisin commun : la
plus petite structure qui les relie est le chemin de longueur 3 (film aimé m1,
puis un intermédiaire x : co-amateur, genre, acteur ou réalisateur).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .graph import ACTED_IN, DIRECTED, IN_GENRE, LIKES, Snapshot

META_PATHS = ("CF", "GENRE", "ACTOR", "DIRECTOR", "PERSON_MIXED")
CF, MP_GENRE, MP_ACTOR, MP_DIRECTOR, MP_MIXED = range(5)
META_LABELS_FR = {
    CF: "des utilisateurs ayant aimé les mêmes films",
    MP_GENRE: "un genre en commun",
    MP_ACTOR: "un acteur en commun",
    MP_DIRECTOR: "un réalisateur en commun",
    MP_MIXED: "une personne en commun (acteur/réalisateur)",
}
WEIGHTINGS = ("rw", "aa", "l3", "count")


def degree_penalty(deg: np.ndarray, scheme: str) -> np.ndarray:
    """g(d) : pénalité de degré appliquée aux noeuds intermédiaires d'un chemin."""
    d = np.maximum(deg, 1.0)
    if scheme == "rw":        # marche aléatoire (resource allocation) : 1/d
        return d
    if scheme == "aa":        # Adamic-Adar : 1/log(d)
        return np.log(np.maximum(d, 2.0))
    if scheme == "l3":        # L3 (Kovács et al.) : 1/sqrt(d)
        return np.sqrt(d)
    if scheme == "count":     # simple comptage de chemins
        return np.ones_like(d)
    raise ValueError(scheme)


@dataclass
class PathSet:
    """Tous les chemins u - m1 - x - m d'un instantané."""
    u: int
    m: int
    m1: np.ndarray
    x: np.ndarray
    e1: np.ndarray       # arête (u, m1)
    e2: np.ndarray       # arête (m1, x)
    e3: np.ndarray       # arête (x, m)
    meta: np.ndarray     # code de méta-chemin
    w: np.ndarray        # poids structurel du chemin

    def __len__(self) -> int:
        return int(self.m1.shape[0])

    @property
    def edges(self) -> np.ndarray:
        """Espace de recherche C(u, m) : union des arêtes de tous les chemins."""
        return np.unique(np.concatenate([self.e1, self.e2, self.e3])) if len(self) else np.zeros(0, np.int64)

    def edges_of(self, idx) -> np.ndarray:
        idx = np.asarray(idx, dtype=np.int64)
        if idx.size == 0:
            return np.zeros(0, np.int64)
        return np.unique(np.concatenate([self.e1[idx], self.e2[idx], self.e3[idx]]))

    def n_eff(self) -> float:
        """Nombre effectif de chemins (inverse de l'indice de Herfindahl des poids)."""
        s = self.w.sum()
        return float(s * s / np.square(self.w).sum()) if len(self) and s > 0 else 0.0

    def order(self) -> np.ndarray:
        """Indices des chemins par poids décroissant (ordre déterministe)."""
        return np.lexsort((self.x, self.m1, -self.w))


def enumerate_paths(snap: Snapshot, u: int, m: int, weighting: str = "rw") -> PathSet:
    g = snap.g
    hist = snap.neighbors(u)
    nb = snap.neighbors(m)
    e_hist = snap.incident_edges(u)
    e_nb = snap.incident_edges(m)
    empty = np.zeros(0, np.int64)
    if hist.size == 0 or nb.size == 0:
        return PathSet(u, m, empty, empty, empty, empty, empty, empty, np.zeros(0))
    sub = snap.E[hist][:, nb].tocoo()
    i, j = sub.row, sub.col
    m1, x = hist[i].astype(np.int64), nb[j].astype(np.int64)
    ok = (m1 != m) & (x != u)
    i, j, m1, x = i[ok], j[ok], m1[ok], x[ok]
    e1 = e_hist[i].astype(np.int64)
    e2 = sub.data[ok].astype(np.int64) - 1
    e3 = e_nb[j].astype(np.int64)
    t2, t3 = g.etype[e2], g.etype[e3]
    meta = np.full(m1.shape[0], MP_MIXED, dtype=np.int8)
    meta[(t2 == LIKES) & (t3 == LIKES)] = CF
    meta[(t2 == IN_GENRE) & (t3 == IN_GENRE)] = MP_GENRE
    meta[(t2 == ACTED_IN) & (t3 == ACTED_IN)] = MP_ACTOR
    meta[(t2 == DIRECTED) & (t3 == DIRECTED)] = MP_DIRECTOR
    pen = degree_penalty(snap.deg, weighting)
    w = 1.0 / (pen[m1] * pen[x])
    return PathSet(u, m, m1, x, e1, e2, e3, meta, w)


def group_by_anchor(paths: PathSet) -> dict[int, np.ndarray]:
    """Regroupe les chemins par film d'ancrage m1 ("parce que vous avez aimé m1")."""
    out: dict[int, list[int]] = {}
    for k, a in enumerate(paths.m1.tolist()):
        out.setdefault(a, []).append(k)
    return {a: np.asarray(v, dtype=np.int64) for a, v in out.items()}


def group_by_meta(paths: PathSet) -> dict[int, np.ndarray]:
    """Regroupe les chemins par méta-chemin (CF, GENRE, ACTOR, ...)."""
    return {int(t): np.flatnonzero(paths.meta == t) for t in np.unique(paths.meta)}


def structure_stats(snap: Snapshot, paths: PathSet) -> dict:
    """Descripteurs structurels d'une instance (variables explicatives de l'étape 7)."""
    out = {
        "deg_u": float(snap.deg[paths.u]),
        "deg_m": float(snap.deg[paths.m]),
        "n_paths": len(paths),
        "n_eff": paths.n_eff(),
        "n_cand_edges": int(paths.edges.shape[0]),
        "n_anchors": int(np.unique(paths.m1).shape[0]) if len(paths) else 0,
        "n_meta": int(np.unique(paths.meta).shape[0]) if len(paths) else 0,
    }
    for t, name in enumerate(META_PATHS):
        out[f"n_{name}"] = int((paths.meta == t).sum())
    return out
