"""Protocole expérimental : du Property Graph exporté au jeu d'évaluation.

Chaque utilisateur évalué est un `UserCase` : instant de prédiction t, cibles
positives (films aimés à partir de t) et négatives (films notés < seuil à partir de t).
La prédiction pour ce cas se fait sur l'instantané `graph.snapshot(t)`.

Les cibles d'un utilisateur d'apprentissage (resp. de validation) s'arrêtent à la coupe
train/valid (resp. valid/test) : ce qui est appris ou sélectionné ne dépend jamais d'une
relation de la période suivante.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .config import LIKE_THRESHOLD, MIN_HISTORY_LIKES
from .graph import (ACTED_IN, DIRECTED, GENRE, IN_GENRE, LIKES, MOVIE, PERSON, USER,
                    Snapshot, TemporalGraph)


@dataclass
class UserCase:
    user: int
    t: float
    split: str
    pos: np.ndarray      # films aimés dans la fenêtre des cibles [t, fin) (noeuds)
    neg: np.ndarray      # films notés sous le seuil dans cette fenêtre
    seen: np.ndarray     # films notés avant t (toutes notes) : jamais candidats
    rated: np.ndarray    # films notés avant la fin de la fenêtre : exclus des négatifs tirés


@dataclass
class Dataset:
    name: str
    graph: TemporalGraph
    cases: list[UserCase]
    meta: dict = field(default_factory=dict)

    def split(self, name: str) -> list[UserCase]:
        return [c for c in self.cases if c.split == name]


def build_dataset(tables: dict[str, pd.DataFrame], name: str = "movielens",
                  like_threshold: float = LIKE_THRESHOLD) -> Dataset:
    users = tables["users"].copy()
    users["_k"] = users["userId"].astype(int)
    users = users.sort_values("_k").reset_index(drop=True)
    movies = tables["movies"].copy()
    movies["_k"] = movies["movieId"].astype(int)
    movies = movies.sort_values("_k").reset_index(drop=True)
    genres = tables["genres"].sort_values("name").reset_index(drop=True)
    persons = tables["persons"].sort_values("tmdbId").reset_index(drop=True)

    n_u, n_m, n_g, n_p = len(users), len(movies), len(genres), len(persons)
    u_idx = dict(zip(users["userId"], range(n_u)))
    m_idx = dict(zip(movies["movieId"], range(n_u, n_u + n_m)))
    g_idx = dict(zip(genres["name"], range(n_u + n_m, n_u + n_m + n_g)))
    p_idx = dict(zip(persons["tmdbId"], range(n_u + n_m + n_g, n_u + n_m + n_g + n_p)))
    node_type = np.concatenate([np.full(n_u, USER), np.full(n_m, MOVIE),
                                np.full(n_g, GENRE), np.full(n_p, PERSON)]).astype(np.int8)
    node_name = ([f"User {x}" for x in users["userId"]] + list(movies["title"].fillna("?"))
                 + list(genres["name"]) + list(persons["name"].fillna("?")))

    avail = movies["availableFrom"].astype(float).fillna(np.inf).to_numpy()
    avail_of = lambda node: avail[node - n_u]

    rated = tables["rated"].copy()
    rated["u"] = rated["userId"].map(u_idx).astype(np.int64)
    rated["m"] = rated["movieId"].map(m_idx).astype(np.int64)
    likes = rated[rated["rating"] >= like_threshold]

    ig = tables["in_genre"]
    ig_m = ig["movieId"].map(m_idx).to_numpy(np.int64)
    ig_g = ig["genre"].map(g_idx).to_numpy(np.int64)

    # Une personne à la fois actrice et réalisatrice d'un film : une seule arête (DIRECTED).
    act = tables["acted_in"].assign(etype=ACTED_IN)
    drc = tables["directed"].assign(etype=DIRECTED)
    pm = (pd.concat([drc, act]).drop_duplicates(["tmdbId", "movieId"], keep="first"))
    pm_p = pm["tmdbId"].map(p_idx).to_numpy(np.int64)
    pm_m = pm["movieId"].map(m_idx).to_numpy(np.int64)

    src = np.concatenate([likes["u"].to_numpy(), ig_m, pm_p])
    dst = np.concatenate([likes["m"].to_numpy(), ig_g, pm_m])
    etype = np.concatenate([np.full(len(likes), LIKES), np.full(len(ig), IN_GENRE),
                            pm["etype"].to_numpy()])
    ts = np.concatenate([likes["ts"].to_numpy(float), avail_of(ig_m), avail_of(pm_m)])
    node_key = (list(users["userId"]) + list(movies["movieId"]) + list(genres["name"])
                + list(persons["tmdbId"]))
    graph = TemporalGraph(node_type, src, dst, etype, ts, node_name=node_name, node_key=node_key)

    proto = tables.get("protocol")
    meta = proto.iloc[0].to_dict() if proto is not None and len(proto) else {}
    # Fin de la fenêtre des cibles : coupe train/valid ou valid/test ; aucune pour la période de test.
    cuts = {"train": meta.get("cutTrain"), "valid": meta.get("cutValid")}

    cases = []
    for uid, grp in rated.groupby("u", sort=True):
        row = users.iloc[uid]
        t = float(row["tPred"])
        end = row["tLabel"] if "tLabel" in users.columns else cuts.get(str(row["split"]))
        end = np.inf if end is None or pd.isna(end) else float(end)
        window = grp[grp["ts"] < end]
        fut = window[window["ts"] >= t]
        cases.append(UserCase(
            user=int(uid), t=t, split=str(row["split"]),
            pos=fut.loc[fut["rating"] >= like_threshold, "m"].to_numpy(np.int64),
            neg=fut.loc[fut["rating"] < like_threshold, "m"].to_numpy(np.int64),
            seen=grp.loc[grp["ts"] < t, "m"].to_numpy(np.int64),
            rated=window["m"].to_numpy(np.int64)))
    return Dataset(name=name, graph=graph, cases=cases, meta=meta)


def like_degree(snap: Snapshot) -> np.ndarray:
    """Nombre de relations LIKES de chaque noeud dans l'instantané."""
    return snap.like_degree()


def candidates(snap: Snapshot, case: UserCase) -> np.ndarray:
    """Films recommandables à l'instant t : déjà aimés par quelqu'un, non vus par u."""
    g = snap.g
    warm = like_degree(snap)[g.movies] > 0
    cand = g.movies[warm]
    return np.setdiff1d(cand, case.seen, assume_unique=True)


def is_eligible(snap: Snapshot, case: UserCase, cand: np.ndarray,
                min_history: int = MIN_HISTORY_LIKES) -> bool:
    return snap.deg[case.user] >= min_history and np.intersect1d(case.pos, cand).size > 0


def sample_negatives(case: UserCase, cand: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    pool = np.setdiff1d(cand, case.rated, assume_unique=True)
    n = min(n, pool.size)
    return rng.choice(pool, size=n, replace=False) if n else pool[:0]
