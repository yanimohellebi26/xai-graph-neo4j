"""Instance à expliquer et évaluation du modèle sur des graphes perturbés."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .graph import Snapshot
from .paths import PathSet, enumerate_paths
from .protocol import UserCase

TOP_N = 10   # une prédiction "positive" = le film figure dans les TOP_N recommandations


@dataclass
class Instance:
    """Une prédiction (u, m) produite par un prédicteur sur l'instantané G(t_u)."""
    case: UserCase
    m: int
    snap: Snapshot
    cand: np.ndarray
    paths: PathSet
    state: object = None
    logit: float = 0.0
    rank: float = 0.0
    is_hit: bool = False
    C: np.ndarray = field(default_factory=lambda: np.zeros(0, np.int64))
    cache: dict = field(default_factory=dict)

    @property
    def u(self) -> int:
        return self.case.user


class ModelView:
    """Interroge un prédicteur pour une instance fixée et compte les appels (coût)."""

    def __init__(self, pred, inst: Instance):
        self.pred, self.inst = pred, inst
        self.calls = 0
        self._cand_no_m = inst.cand[inst.cand != inst.m]
        self._nodes = np.append(self._cand_no_m, inst.m)

    def logit(self, snap: Snapshot) -> float:
        self.calls += 1
        return self.pred.logit_pair(snap, self.inst.u, self.inst.m)

    def logit_rank(self, snap: Snapshot) -> tuple[float, float]:
        """Logit de la paire et rang du film parmi les candidats sur un graphe perturbé.

        Les scores de tous les candidats sont recalculés sur ce graphe. Les ex aequo comptent
        pour moitié (rang moyen) : si tous les scores sont égaux, le film n'est pas considéré
        comme recommandé."""
        self.calls += 1
        z = self.pred.logits_perturbed(snap, self.inst.u, self.inst.m, self.inst.state, nodes=self._nodes)
        zm = float(z[self.inst.m])
        others = z[self._cand_no_m]
        tol = 1e-12 * max(1.0, abs(zm))
        greater = int((others > zm + tol).sum())
        ties = int((np.abs(others - zm) <= tol).sum())
        return zm, 1.0 + greater + 0.5 * ties


def make_instance(pred, case: UserCase, m: int, snap: Snapshot, cand: np.ndarray,
                  state=None, weighting: str = "rw", evaluate: bool = True) -> Instance:
    paths = enumerate_paths(snap, case.user, m, weighting)
    inst = Instance(case=case, m=int(m), snap=snap, cand=cand, paths=paths, state=state,
                    is_hit=bool(np.isin(m, case.pos)), C=paths.edges)
    if evaluate:
        inst.logit, inst.rank = ModelView(pred, inst).logit_rank(snap)
    return inst
