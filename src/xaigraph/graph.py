"""Graphe temporel typé, instantanés G(t) et perturbations (retrait d'arêtes).

Le graphe est non orienté et simple : une arête par paire de noeuds, typée et datée.
Un instantané G(t) ne contient que les arêtes de date < t : c'est exactement
l'information disponible au moment de la prédiction.
"""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp

NODE_TYPES = ("User", "Movie", "Genre", "Person")
USER, MOVIE, GENRE, PERSON = 0, 1, 2, 3
EDGE_TYPES = ("LIKES", "IN_GENRE", "ACTED_IN", "DIRECTED")
LIKES, IN_GENRE, ACTED_IN, DIRECTED = 0, 1, 2, 3


class TemporalGraph:
    def __init__(self, node_type, src, dst, etype, ts, node_name=None, node_key=None):
        self.node_type = np.asarray(node_type, dtype=np.int8)
        self.n = int(self.node_type.shape[0])
        self.src = np.asarray(src, dtype=np.int32)
        self.dst = np.asarray(dst, dtype=np.int32)
        self.etype = np.asarray(etype, dtype=np.int8)
        self.ts = np.asarray(ts, dtype=np.float64)
        self.m = int(self.src.shape[0])
        self.node_name = node_name if node_name is not None else [str(i) for i in range(self.n)]
        # identifiant du noeud dans Neo4j (userId, movieId, nom du genre, tmdbId)
        self.node_key = node_key if node_key is not None else list(self.node_name)
        pair = np.minimum(self.src, self.dst).astype(np.int64) * self.n + np.maximum(self.src, self.dst)
        if np.unique(pair).shape[0] != self.m:
            raise ValueError("arêtes parallèles : fusionner les relations multiples entre deux noeuds")
        if np.any(self.src == self.dst):
            raise ValueError("boucles interdites")
        # Entrées orientées (deux par arête), triées par ligne puis colonne.
        rows = np.concatenate([self.src, self.dst])
        cols = np.concatenate([self.dst, self.src])
        eids = np.concatenate([np.arange(self.m), np.arange(self.m)]).astype(np.int32)
        order = np.lexsort((cols, rows))
        self._row, self._col, self._eid = rows[order], cols[order], eids[order]
        self.users = np.flatnonzero(self.node_type == USER)
        self.movies = np.flatnonzero(self.node_type == MOVIE)

    def snapshot(self, t: float = np.inf) -> "Snapshot":
        return Snapshot(self, self.ts < t)

    def describe(self) -> dict:
        out = {"nodes": self.n, "edges": self.m}
        for i, name in enumerate(NODE_TYPES):
            out[name] = int((self.node_type == i).sum())
        for i, name in enumerate(EDGE_TYPES):
            out[name] = int((self.etype == i).sum())
        return out


class Snapshot:
    """Vue du graphe restreinte à un sous-ensemble d'arêtes (masque booléen `keep`)."""

    def __init__(self, graph: TemporalGraph, keep: np.ndarray):
        self.g = graph
        self.keep = keep
        mask = keep[graph._eid]
        cols = graph._col[mask]
        counts = np.bincount(graph._row[mask], minlength=graph.n)
        indptr = np.zeros(graph.n + 1, dtype=np.int64)
        np.cumsum(counts, out=indptr[1:])
        self.deg = counts.astype(np.float64)
        self._eids = graph._eid[mask]
        self.A = sp.csr_matrix((np.ones(cols.shape[0], dtype=np.float64), cols, indptr),
                               shape=(graph.n, graph.n))
        self._typed: dict[int, sp.csr_matrix] = {}
        self._E = None

    # -- voisinage -----------------------------------------------------------
    def neighbors(self, i: int) -> np.ndarray:
        return self.A.indices[self.A.indptr[i]:self.A.indptr[i + 1]]

    def incident_edges(self, i: int) -> np.ndarray:
        return self._eids[self.A.indptr[i]:self.A.indptr[i + 1]]

    @property
    def E(self) -> sp.csr_matrix:
        """Même structure que A, les valeurs sont (identifiant d'arête + 1)."""
        if self._E is None:
            self._E = sp.csr_matrix((self._eids.astype(np.int64) + 1, self.A.indices, self.A.indptr),
                                    shape=self.A.shape)
        return self._E

    def typed(self, etype: int) -> sp.csr_matrix:
        """Matrice d'adjacence restreinte à un type de relation.

        Même structure creuse que A (partagée, jamais modifiée) : les arêtes des autres
        types y figurent avec la valeur 0. Ne pas utiliser .nnz pour compter les arêtes."""
        if etype not in self._typed:
            sel = (self.g.etype[self._eids] == etype).astype(np.float64)
            self._typed[etype] = sp.csr_matrix((sel, self.A.indices, self.A.indptr), shape=self.A.shape)
        return self._typed[etype]

    @property
    def n_edges(self) -> int:
        return int(self.keep.sum())

    def like_degree(self) -> np.ndarray:
        """Nombre de relations LIKES de chaque noeud (popularité d'un film, activité d'un utilisateur)."""
        if "like_deg" not in self.__dict__:
            sel = self.g.etype[self._eids] == LIKES
            cs = np.concatenate([[0], np.cumsum(sel)])
            self.__dict__["like_deg"] = (cs[self.A.indptr[1:]] - cs[self.A.indptr[:-1]]).astype(np.float64)
        return self.__dict__["like_deg"]

    def like_degree_of(self, i: int) -> float:
        return float((self.g.etype[self.incident_edges(i)] == LIKES).sum())

    # -- perturbations -------------------------------------------------------
    def without(self, eids) -> "Snapshot":
        """G \\ S : retire les arêtes `eids`."""
        keep = self.keep.copy()
        keep[np.asarray(eids, dtype=np.int64)] = False
        return Snapshot(self.g, keep)

    def restricted(self, candidates, selected) -> "Snapshot":
        """(G \\ C) U S : parmi les arêtes candidates C, ne garde que S."""
        keep = self.keep.copy()
        keep[np.asarray(candidates, dtype=np.int64)] = False
        sel = np.asarray(selected, dtype=np.int64)
        keep[sel] = self.keep[sel]
        return Snapshot(self.g, keep)

    def dropout(self, frac: float, rng: np.random.Generator, protect=None) -> "Snapshot":
        """Retire au hasard une fraction `frac` des arêtes présentes (test de stabilité)."""
        present = np.flatnonzero(self.keep)
        if protect is not None:
            present = np.setdiff1d(present, np.asarray(protect, dtype=np.int64), assume_unique=False)
        k = int(round(frac * present.shape[0]))
        return self.without(rng.choice(present, size=k, replace=False)) if k else self
