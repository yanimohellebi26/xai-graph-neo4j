"""Exécution parallèle par processus (les expériences sont indépendantes par instance)."""
from __future__ import annotations

import multiprocessing
import os
from concurrent.futures import ProcessPoolExecutor

_STATE: dict = {}


def default_jobs() -> int:
    env = os.environ.get("XAIGRAPH_JOBS")
    if env:
        return max(1, int(env))
    return max(1, min(8, (os.cpu_count() or 2) - 1))


def _init(state: dict) -> None:
    try:
        from threadpoolctl import threadpool_limits
        threadpool_limits(1)
    except Exception:
        pass
    _STATE.clear()
    _STATE.update(state)


def state() -> dict:
    """État partagé (jeu de données, prédicteurs) du processus courant."""
    return _STATE


def pmap(func, items, shared: dict | None = None, n_jobs: int | None = None, chunksize: int = 1):
    """Applique `func` à chaque élément ; `shared` est copié une fois par processus.

    Les processus sont créés par "spawn" sur tous les systèmes : même comportement sous
    Windows, Linux et dans un notebook (pas de fork d'un noyau Jupyter multi-fils)."""
    items = list(items)
    n_jobs = default_jobs() if n_jobs is None else n_jobs
    n_jobs = min(n_jobs, len(items))
    if n_jobs <= 1:
        _STATE.clear()
        _STATE.update(shared or {})
        return [func(x) for x in items]
    with ProcessPoolExecutor(max_workers=n_jobs, mp_context=multiprocessing.get_context("spawn"),
                             initializer=_init, initargs=(shared or {},)) as ex:
        return list(ex.map(func, items, chunksize=chunksize))
