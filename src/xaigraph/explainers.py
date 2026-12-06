"""Méthodes d'explication : sélection d'éléments du graphe expliquant une prédiction (u, m).

Chaque explication est un ensemble d'arêtes S (ce que l'on retire ou conserve pour
mesurer la fidélité) présenté sous forme d'unités lisibles : chemins, films voisins,
faisceaux de chemins autour d'un film, ou méta-chemins.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np

from .instance import TOP_N, Instance, ModelView
from .paths import degree_penalty

EMPTY = np.zeros(0, np.int64)


@dataclass
class Explanation:
    method: str
    unit_kind: str                       # 'chemin' | 'voisin' | 'faisceau' | 'meta-chemin'
    edges: np.ndarray                    # S : arêtes de l'explication
    units: list                          # identifiants des unités présentées
    path_idx: np.ndarray = field(default_factory=lambda: EMPTY)   # chemins couverts
    strict_edges: np.ndarray | None = None   # arêtes propres aux chemins cités (médianes)
    calls: int = 0
    seconds: float = 0.0
    extra: dict = field(default_factory=dict)


def _anchor_ranking(inst: Instance, weights: np.ndarray | None = None):
    """Films d'ancrage m1 classés par poids total des chemins qui les traversent."""
    p = inst.paths
    w = p.w if weights is None else weights
    anchors, inv = np.unique(p.m1, return_inverse=True)
    tot = np.bincount(inv, weights=w, minlength=anchors.size)
    order = np.lexsort((anchors, -tot))
    return anchors[order], tot[order]


def _anchor_edge(inst: Instance, anchor: int) -> int:
    p = inst.paths
    return int(p.e1[np.flatnonzero(p.m1 == anchor)[0]])


def _link_ranking(inst: Instance):
    """Intermédiaires x (voisins du film m) classés par poids total des chemins qui y passent."""
    p = inst.paths
    xs, inv = np.unique(p.x, return_inverse=True)
    tot = np.bincount(inv, weights=p.w, minlength=xs.size)
    order = np.lexsort((xs, -tot))
    return xs[order], tot[order]


def _link_edge(inst: Instance, x: int) -> int:
    p = inst.paths
    return int(p.e3[np.flatnonzero(p.x == x)[0]])


def _edge_pool(inst: Instance, per_side: int):
    """Arêtes candidates des explicateurs guidés par le modèle : les arêtes u - m1 des
    meilleurs films d'ancrage et les arêtes x - m des meilleurs intermédiaires."""
    anchors, _ = _anchor_ranking(inst)
    links, _ = _link_ranking(inst)
    units = [("voisin", int(a)) for a in anchors[:per_side]] + [("lien", int(x)) for x in links[:per_side]]
    edges = [_anchor_edge(inst, a) for a in anchors[:per_side]] + [_link_edge(inst, x) for x in links[:per_side]]
    return np.array(edges, dtype=np.int64), units


def _paths_through(inst: Instance, units: list) -> np.ndarray:
    p = inst.paths
    anchors = [a for kind, a in units if kind == "voisin"]
    links = [x for kind, x in units if kind == "lien"]
    return np.flatnonzero(np.isin(p.m1, anchors) | np.isin(p.x, links))


def _from_paths(method: str, inst: Instance, idx: np.ndarray) -> Explanation:
    p = inst.paths
    idx = np.asarray(idx, dtype=np.int64)
    units = [("chemin", int(a), int(b)) for a, b in zip(p.m1[idx], p.x[idx])]
    return Explanation(method, "chemin", p.edges_of(idx), units, idx, np.unique(p.e2[idx]))


# ---------------------------------------------------------------------------
# Explicateurs structurels (n'interrogent pas le modèle)
# ---------------------------------------------------------------------------
def explain_random_paths(inst: Instance, k: int, rng: np.random.Generator, **_) -> Explanation:
    """Référence : k chemins tirés au hasard parmi les chemins u - m1 - x - m."""
    n = len(inst.paths)
    idx = rng.choice(n, size=min(k, n), replace=False) if n else EMPTY
    return _from_paths("aleatoire", inst, idx)


def explain_top_paths(inst: Instance, k: int, weighting: str | None = None, **_) -> Explanation:
    """Top-k chemins par poids pénalisant les hubs (idée de PaGE-Link, sans apprentissage)."""
    p = inst.paths
    if weighting is None:
        order = p.order()
        name = "chemins_topk"
    else:
        pen = degree_penalty(inst.snap.deg, weighting)
        order = np.lexsort((p.x, p.m1, -1.0 / (pen[p.m1] * pen[p.x])))
        name = f"chemins_topk_{weighting}"
    return _from_paths(name, inst, order[:k])


def explain_neighbors(inst: Instance, k: int, **_) -> Explanation:
    """Voisins immédiats de u : les k films aimés par u les plus liés à m (arêtes u - m1 seules)."""
    anchors, _ = _anchor_ranking(inst)
    top = anchors[:k]
    edges = np.array([_anchor_edge(inst, a) for a in top], dtype=np.int64)
    idx = np.flatnonzero(np.isin(inst.paths.m1, top))
    return Explanation("voisins", "voisin", np.unique(edges), [("voisin", int(a)) for a in top], idx)


def explain_item_links(inst: Instance, k: int, **_) -> Explanation:
    """Voisins immédiats de m : les k voisins du film (co-amateurs, genre, personne) les plus
    liés à l'historique de u (arêtes x - m seules)."""
    links, _ = _link_ranking(inst)
    top = links[:k]
    edges = np.array([_link_edge(inst, x) for x in top], dtype=np.int64)
    idx = np.flatnonzero(np.isin(inst.paths.x, top))
    return Explanation("voisins_film", "voisin", np.unique(edges), [("lien", int(x)) for x in top], idx)


def explain_bundles(inst: Instance, k: int, **_) -> Explanation:
    """Faisceaux : les k films d'ancrage et tous les chemins qui les relient à m."""
    anchors, _ = _anchor_ranking(inst)
    top = anchors[:k]
    p = inst.paths
    idx = np.flatnonzero(np.isin(p.m1, top))
    return Explanation("faisceaux", "faisceau", p.edges_of(idx), [("faisceau", int(a)) for a in top],
                       idx, np.unique(p.e2[idx]) if idx.size else EMPTY)


def explain_meta(inst: Instance, k: int, **_) -> Explanation:
    """Résumé par méta-chemin : les k familles de chemins de plus grand poids total."""
    p = inst.paths
    types, inv = np.unique(p.meta, return_inverse=True)
    tot = np.bincount(inv, weights=p.w, minlength=types.size)
    top = types[np.lexsort((types, -tot))][:k]
    idx = np.flatnonzero(np.isin(p.meta, top))
    return Explanation("meta_chemins", "meta-chemin", p.edges_of(idx), [("meta", int(t)) for t in top],
                       idx, np.unique(p.e2[idx]) if idx.size else EMPTY)


# ---------------------------------------------------------------------------
# Explicateurs guidés par le modèle
# ---------------------------------------------------------------------------
def explain_exact(inst: Instance, k: int, mv: ModelView, **_) -> Explanation:
    """Modèle transparent seulement : top-k chemins par contribution exacte au logit."""
    contrib = mv.pred.path_contributions(inst.snap, inst.paths)
    order = np.lexsort((inst.paths.x, inst.paths.m1, -contrib))
    return _from_paths("exact", inst, order[:k])


def explain_occlusion(inst: Instance, k: int, mv: ModelView, per_side: int = 15, **_) -> Explanation:
    """Occlusion : retirer une à une les arêtes candidates (côté utilisateur et côté film)
    et garder les k dont le retrait fait le plus baisser le score."""
    key = ("occlusion", per_side)
    if key not in inst.cache:
        t0 = time.perf_counter()
        edges, units = _edge_pool(inst, per_side)
        logits = np.array([mv.logit(inst.snap.without([e])) for e in edges])
        inst.cache[key] = (edges, units, logits, time.perf_counter() - t0)
    edges, units, logits, seconds = inst.cache[key]
    order = np.lexsort((edges, logits))[:k]            # plus forte baisse du logit d'abord
    chosen = [units[i] for i in order]
    return Explanation("occlusion", "voisin", np.unique(edges[order]), chosen,
                       _paths_through(inst, chosen),
                       extra={"delta_logit": (inst.logit - logits[order]).tolist(),
                              "calls": int(edges.size), "seconds": seconds})


def explain_greedy_cf(inst: Instance, k: int, mv: ModelView, per_side: int = 15,
                      top_n: int = TOP_N, **_) -> Explanation:
    """Contrefactuel glouton : retirer l'arête candidate la plus influente, recommencer,
    jusqu'à ce que m sorte du top-N (ou que le budget k soit épuisé)."""
    edges, units = _edge_pool(inst, per_side)
    remaining = list(range(edges.size))
    snap, removed, chosen, flipped = inst.snap, [], [], False
    for _step in range(min(k, len(remaining))):
        logits = np.array([mv.logit(snap.without([edges[i]])) for i in remaining])
        j = int(np.lexsort((edges[remaining], logits))[0])
        i = remaining.pop(j)
        removed.append(int(edges[i]))
        chosen.append(units[i])
        snap = snap.without([removed[-1]])
        _, rank = mv.logit_rank(snap)
        if rank > top_n:
            flipped = True
            break
    return Explanation("contrefactuel", "voisin", np.array(removed, dtype=np.int64), chosen,
                       _paths_through(inst, chosen), extra={"flipped": flipped})


EXPLAINERS = {
    "aleatoire": (explain_random_paths, False),
    "chemins_topk": (explain_top_paths, False),
    "voisins": (explain_neighbors, False),
    "voisins_film": (explain_item_links, False),
    "faisceaux": (explain_bundles, False),
    "meta_chemins": (explain_meta, False),
    "exact": (explain_exact, True),
    "occlusion": (explain_occlusion, True),
    "contrefactuel": (explain_greedy_cf, True),
}


def run_explainer(name: str, inst: Instance, mv: ModelView, k: int,
                  rng: np.random.Generator, **kwargs) -> Explanation:
    """Exécute un explicateur en mesurant son coût (temps, appels au modèle)."""
    fn, _ = EXPLAINERS[name]
    calls0, t0 = mv.calls, time.perf_counter()
    expl = fn(inst, k, mv=mv, rng=rng, **kwargs)
    # un résultat mis en cache (occlusion) garde le coût de son premier calcul
    expl.seconds = expl.extra.get("seconds", time.perf_counter() - t0)
    expl.calls = expl.extra.get("calls", mv.calls - calls0)
    return expl
