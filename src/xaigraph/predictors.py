"""Prédicteurs de liens (u aimera-t-il m ?) évalués sur un instantané du graphe.

- PathPredictor   : transparent. logit = b + somme_t beta_t * S_t(u, m), où S_t est la
                    somme des poids des chemins de longueur 3 du méta-chemin t.
                    Additif sur les chemins : la contribution de chaque chemin est connue.
- FastRPPredictor : boîte noire. Plongements FastRP (projection aléatoire propagée)
                    puis régression logistique sur le produit de Hadamard, comme le
                    pipeline de prédiction de liens de Neo4j GDS.

Les deux lisent le graphe à l'inférence : retirer des arêtes change la prédiction.
"""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegression

from .graph import ACTED_IN, DIRECTED, IN_GENRE, LIKES, Snapshot
from .paths import META_PATHS, degree_penalty, enumerate_paths

N_META = len(META_PATHS)


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -50, 50)))


def fit_nonneg_logistic(X: np.ndarray, y: np.ndarray, l2: float = 1e-3):
    """Régression logistique à coefficients positifs (chaque chemin est un indice favorable)."""
    n, d = X.shape

    def loss(p):
        z = X @ p[:d] + p[d]
        ll = np.logaddexp(0.0, z) - y * z
        grad_z = (sigmoid(z) - y) / n
        g = np.concatenate([X.T @ grad_z + l2 * p[:d], [grad_z.sum()]])
        return ll.mean() + 0.5 * l2 * np.dot(p[:d], p[:d]), g

    res = minimize(loss, np.zeros(d + 1), jac=True, method="L-BFGS-B",
                   bounds=[(0.0, None)] * d + [(None, None)])
    return res.x[:d], float(res.x[d])


class PathPredictor:
    name = "chemins"
    transparent = True

    def __init__(self, weighting: str = "rw"):
        self.weighting = weighting
        self.beta = np.ones(N_META)
        self.bias = 0.0
        self.scale = np.ones(N_META)

    # -- caractéristiques : sommes de poids de chemins par méta-chemin ------
    def features_all(self, snap: Snapshot, u: int) -> np.ndarray:
        """S_t(u, .) pour tous les noeuds : tableau (n_noeuds, N_META)."""
        inv = 1.0 / degree_penalty(snap.deg, self.weighting)
        L, Gm = snap.typed(LIKES), snap.typed(IN_GENRE)
        Ac, Di = snap.typed(ACTED_IN), snap.typed(DIRECTED)
        v1 = np.zeros(snap.g.n)
        hist = snap.neighbors(u)
        v1[hist] = inv[hist]
        out = np.zeros((snap.g.n, N_META))
        v2 = (L @ v1) * inv
        v2[u] = 0.0
        out[:, 0] = L @ v2
        out[:, 1] = Gm @ ((Gm @ v1) * inv)
        a2, d2 = (Ac @ v1) * inv, (Di @ v1) * inv
        out[:, 2] = Ac @ a2
        out[:, 3] = Di @ d2
        out[:, 4] = Di @ a2 + Ac @ d2
        return out / max(snap.deg[u], 1.0)

    def features_pair(self, snap: Snapshot, u: int, m: int) -> np.ndarray:
        paths = enumerate_paths(snap, u, m, self.weighting)
        s = np.bincount(paths.meta, weights=paths.w, minlength=N_META)
        return s / max(snap.deg[u], 1.0)

    def path_contributions(self, snap: Snapshot, paths) -> np.ndarray:
        """Contribution exacte de chaque chemin au logit (vérité terrain du modèle)."""
        return self.beta[paths.meta] * paths.w / (self.scale[paths.meta] * max(snap.deg[paths.u], 1.0))

    def train_features(self, snap: Snapshot, u: int, items: np.ndarray) -> np.ndarray:
        return self.features_all(snap, u)[items]

    # -- apprentissage -------------------------------------------------------
    def fit(self, X: np.ndarray, y: np.ndarray) -> "PathPredictor":
        self.scale = np.maximum(X.std(axis=0), 1e-12)
        self.beta, self.bias = fit_nonneg_logistic(X / self.scale, y)
        return self

    def _logit(self, feats: np.ndarray) -> np.ndarray:
        return feats @ (self.beta / self.scale) + self.bias

    # -- interface commune ---------------------------------------------------
    def prepare(self, snap: Snapshot, u: int):
        return None

    def logits_all(self, snap: Snapshot, u: int, state=None) -> np.ndarray:
        return self._logit(self.features_all(snap, u))

    def logit_pair(self, snap: Snapshot, u: int, m: int) -> float:
        return float(self._logit(self.features_pair(snap, u, m)))

    def decompose(self, snap: Snapshot, u: int, m: int) -> dict:
        """Décomposition exacte du logit : biais + une part par méta-chemin."""
        parts = self.features_pair(snap, u, m) * self.beta / self.scale
        return {"part_biais": self.bias, **{f"part_{n}": float(v) for n, v in zip(META_PATHS, parts)}}

    def logits_perturbed(self, snap: Snapshot, u: int, m: int, state=None, nodes=None) -> np.ndarray:
        """Logits de tous les noeuds sur un instantané perturbé (exact)."""
        return self.logits_all(snap, u)


class FastRPPredictor:
    name = "fastrp"
    transparent = False

    def __init__(self, n_nodes: int, dim: int = 128, iter_weights=(1.0, 1.0, 1.0),
                 norm_strength: float = 0.0, C: float = 1.0, seed: int = 42, sparsity: int = 3,
                 type_weights=None, self_influence: float = 0.0, degree_feats: bool = False):
        self.n_nodes, self.sparsity = n_nodes, sparsity
        self.dim, self.iter_weights = dim, tuple(iter_weights)
        self.norm_strength, self.C, self.seed = norm_strength, C, seed
        # poids par type de relation (LIKES, IN_GENRE, ACTED_IN, DIRECTED) ; None = tous à 1
        self.type_weights = None if type_weights is None else tuple(float(w) for w in type_weights)
        self.self_influence = float(self_influence)
        # caractéristiques de degré ajoutées aux plongements : log(1 + nb de LIKES) de m et de u
        self.degree_feats = bool(degree_feats)
        self.R = self._random_matrix()
        self.coef = np.ones(dim)
        self.coef_deg = np.zeros(2)
        self.bias = 0.0

    def _random_matrix(self) -> np.ndarray:
        """Projection aléatoire très creuse (Achlioptas / Li et al.), fixée par la graine."""
        rng = np.random.default_rng(self.seed)
        s = self.sparsity
        signs = rng.choice([-1.0, 0.0, 1.0], size=(self.n_nodes, self.dim),
                           p=[0.5 / s, 1 - 1 / s, 0.5 / s])
        return signs * np.sqrt(s)

    def __getstate__(self):
        state = self.__dict__.copy()
        state.pop("R", None)      # recalculable à partir de la graine : sérialisation légère
        return state

    def __setstate__(self, state):
        self.__dict__.update(state)
        self.R = self._random_matrix()

    # -- plongements ----------------------------------------------------------
    def _adjacency(self, snap: Snapshot):
        """Adjacence pondérée par type de relation (sans les arêtes de poids nul) et degrés pondérés."""
        tw = self.type_weights
        if tw is None or all(w == 1.0 for w in tw):
            return snap.A, snap.deg
        cache = snap.__dict__.setdefault("_weighted", {})
        if tw not in cache:
            A = snap.A
            w = np.asarray(tw, dtype=np.float64)[snap.g.etype[snap._eids]]
            keep = w != 0.0
            kept = np.concatenate([[0], np.cumsum(keep)])
            # tableaux neufs : la structure creuse de l'instantané n'est jamais partagée ni modifiée
            W = sp.csr_matrix((w[keep], A.indices[keep], kept[A.indptr]), shape=A.shape)
            rows = np.repeat(np.arange(A.shape[0]), np.diff(W.indptr))
            cache[tw] = (W, np.bincount(rows, weights=W.data, minlength=A.shape[0]))
        return cache[tw]

    def _scaling(self, deg: np.ndarray):
        if self.norm_strength == 0.0:
            return None
        return np.where(deg > 1e-9, np.maximum(deg, 1e-9) ** self.norm_strength, 0.0)

    def _operators(self, snap: Snapshot):
        """Opérateurs de propagation d'un instantané : P = D^-1 A, et P0 = P diag(d^gamma) qui
        intègre la mise à l'échelle initiale (la première itération s'écrit alors P0 @ R)."""
        cache = snap.__dict__.setdefault("_fastrp_ops", {})
        key = (self.type_weights, self.norm_strength)
        if key not in cache:
            W, deg = self._adjacency(snap)
            invdeg = np.where(deg > 1e-9, 1.0 / np.maximum(deg, 1e-9), 0.0)
            rows = np.repeat(np.arange(W.shape[0]), np.diff(W.indptr))
            data = W.data * invdeg[rows]
            P = sp.csr_matrix((data, W.indices.copy(), W.indptr.copy()), shape=W.shape)
            s = self._scaling(deg)
            P0 = P if s is None else sp.csr_matrix((data * s[W.indices], W.indices.copy(), W.indptr.copy()),
                                                   shape=W.shape)
            cache[key] = (P, P0, s)
        return cache[key]

    @staticmethod
    def _unit(X: np.ndarray) -> np.ndarray:
        return X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)

    def embed_full(self, snap: Snapshot) -> np.ndarray:
        P, P0, s = self._operators(snap)
        out = np.zeros_like(self.R)
        if self.self_influence:
            out += self.self_influence * self._unit(self.R if s is None else self.R * s[:, None])
        X = None
        for k, wk in enumerate(self.iter_weights):
            X = P0 @ self.R if k == 0 else P @ X
            if wk:
                out += wk * self._unit(X)
        return out

    def scores(self, snap: Snapshot, u: int, nodes) -> np.ndarray:
        """Logits exacts des paires (u, n), n dans `nodes`, tous les plongements étant recalculés
        sur `snap`. La propagation porte sur tout le graphe ; seules les lignes utiles de la
        dernière itération et des normalisations sont formées."""
        nodes = np.asarray(nodes, dtype=np.int64)
        rows = np.concatenate([[int(u)], nodes])
        P, P0, s = self._operators(snap)
        terms = []                                  # (poids, vecteurs propagés des lignes utiles)
        if self.self_influence:
            terms.append((self.self_influence, self.R[rows] if s is None else self.R[rows] * s[rows][:, None]))
        X, last = None, len(self.iter_weights) - 1
        for k, wk in enumerate(self.iter_weights):
            op, source = (P0, self.R) if k == 0 else (P, X)
            if k == last:
                if wk:
                    terms.append((wk, op[rows] @ source))
            else:
                X = op @ source
                if wk:
                    terms.append((wk, X[rows]))
        norms = [np.maximum(np.sqrt(np.einsum("ij,ij->i", Xr, Xr)), 1e-12) for _, Xr in terms]
        eu = sum(wk * Xr[0] / nr[0] for (wk, Xr), nr in zip(terms, norms))
        w = self.coef * eu * self.dim
        z = np.full(nodes.shape[0], self.bias, dtype=np.float64)
        for (wk, Xr), nr in zip(terms, norms):
            z += wk * (Xr[1:] @ w) / nr[1:]
        if self.degree_feats:
            pop = np.log1p(snap.like_degree())
            z += self._degree_term(pop[nodes], pop[u])
        return z

    def embed_rows(self, snap: Snapshot, nodes) -> np.ndarray:
        """Plongements exacts de quelques noeuds sans recalculer tout le graphe."""
        nodes = np.asarray(nodes, dtype=np.int64)
        A, deg = self._adjacency(snap)
        s = self._scaling(deg)
        invdeg = np.where(deg > 1e-9, 1.0 / np.maximum(deg, 1e-9), 0.0)
        r = np.zeros((snap.g.n, nodes.shape[0]))
        r[nodes, np.arange(nodes.shape[0])] = 1.0
        out = np.zeros((nodes.shape[0], self.dim))
        if self.self_influence:
            X0 = self.R[nodes] if s is None else self.R[nodes] * s[nodes][:, None]
            out += self.self_influence * self._unit(X0)
        for wk in self.iter_weights:
            r = A @ (r * invdeg[:, None])
            if wk:
                X = (r.T if s is None else (r * s[:, None]).T) @ self.R
                out += wk * self._unit(X)
        return out

    def pair_features(self, eu: np.ndarray, em: np.ndarray) -> np.ndarray:
        return eu * em * self.dim

    def train_features(self, snap: Snapshot, u: int, items: np.ndarray) -> np.ndarray:
        E = self.embed_full(snap)
        X = self.pair_features(E[u], E[items])
        if self.degree_feats:
            pop = np.log1p(snap.like_degree())
            X = np.hstack([X, pop[items][:, None], np.full((len(items), 1), pop[u])])
        return X

    # -- apprentissage -------------------------------------------------------
    def fit(self, X: np.ndarray, y: np.ndarray) -> "FastRPPredictor":
        lr = LogisticRegression(C=self.C, max_iter=3000)
        lr.fit(X, y)
        w = lr.coef_.ravel()
        self.coef, self.bias = w[:self.dim], float(lr.intercept_[0])
        self.coef_deg = w[self.dim:] if self.degree_feats else np.zeros(2)
        return self

    # -- interface commune ---------------------------------------------------
    def prepare(self, snap: Snapshot, u: int):
        """État de référence d'un instantané : plongements (et popularités) de tous les noeuds."""
        pop = np.log1p(snap.like_degree()) if self.degree_feats else None
        return {"E": self.embed_full(snap), "pop": pop}

    def _degree_term(self, pop_m, pop_u: float):
        return self.coef_deg[0] * pop_m + self.coef_deg[1] * pop_u if self.degree_feats else 0.0

    def logits_all(self, snap: Snapshot, u: int, state=None) -> np.ndarray:
        state = state or self.prepare(snap, u)
        E = state["E"]
        z = E @ (self.coef * E[u] * self.dim) + self.bias
        if self.degree_feats:
            z = z + self._degree_term(state["pop"], state["pop"][u])
        return z

    def _pair(self, snap: Snapshot, u: int, m: int):
        e = self.embed_rows(snap, [u, m])
        deg = 0.0
        if self.degree_feats:
            deg = self._degree_term(np.log1p(snap.like_degree_of(m)), np.log1p(snap.like_degree_of(u)))
        return e, float(np.dot(self.coef, e[0] * e[1]) * self.dim + self.bias + deg)

    def logit_pair(self, snap: Snapshot, u: int, m: int) -> float:
        return self._pair(snap, u, m)[1]

    def decompose(self, snap: Snapshot, u: int, m: int) -> dict:
        """Décomposition exacte du logit : biais + plongements + popularité du film + activité de u.
        La lecture (régression logistique) est linéaire : ces parts s'additionnent exactement."""
        e = self.embed_rows(snap, [u, m])
        out = {"part_biais": self.bias,
               "part_plongements": float(np.dot(self.coef, e[0] * e[1]) * self.dim)}
        if self.degree_feats:
            out["part_popularite_film"] = float(self.coef_deg[0] * np.log1p(snap.like_degree_of(m)))
            out["part_activite_utilisateur"] = float(self.coef_deg[1] * np.log1p(snap.like_degree_of(u)))
        return out

    def logits_perturbed(self, snap: Snapshot, u: int, m: int, state=None, nodes=None) -> np.ndarray:
        """Logits sur un instantané perturbé, exacts : les plongements de tous les noeuds sont
        recalculés sur le graphe modifié (comme le ferait un nouvel appel à FastRP).

        `nodes` : noeuds dont le logit est demandé (les autres valent NaN) ; None = tous."""
        if nodes is None:
            return self.logits_all(snap, u)
        z = np.full(self.n_nodes, np.nan)
        z[nodes] = self.scores(snap, u, nodes)
        return z
