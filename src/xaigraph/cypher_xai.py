"""Explications et interventions exécutées directement dans Neo4j (requêtes Cypher).

Le modèle transparent et ses explications sont calculables entièrement dans la base.
Une intervention ("et si ces relations n'existaient pas ?") est réalisée dans une
transaction que l'on annule : la base n'est jamais modifiée.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd
from neo4j import Driver

from .config import Neo4jSettings
from .explainers import run_explainer
from .graph import ACTED_IN, DIRECTED, IN_GENRE, LIKES, USER, TemporalGraph
from .instance import ModelView
from .neo4j_io import load_queries
from .paths import META_PATHS


class CypherExplainer:
    def __init__(self, driver: Driver, path_model=None):
        self.driver = driver
        self.database = Neo4jSettings.from_env().database
        self.q = {**load_queries("04_prediction_transparente.cypher"),
                  **load_queries("05_explications.cypher")}
        if path_model is not None:
            self.coef = {n: float(b) for n, b in zip(META_PATHS, path_model.beta / path_model.scale)}
            self.bias = float(path_model.bias)
        else:
            self.coef = {n: 1.0 for n in META_PATHS}
            self.bias = 0.0

    def _df(self, name: str, **params) -> pd.DataFrame:
        return self.driver.execute_query(self.q[name], params, database_=self.database,
                                         result_transformer_=lambda r: r.to_df())

    # -- prédiction ----------------------------------------------------------
    def recommend(self, user_id: str, t: float, top_n: int = 10) -> pd.DataFrame:
        return self._df("recommandations", userId=user_id, t=int(t), coef=self.coef,
                        bias=self.bias, topN=top_n)

    def _score(self, runner, user_id: str, movie_id: str, t: float) -> float:
        rec = runner.run(self.q["score_paire"], userId=user_id, movieId=movie_id, t=int(t),
                         coef=self.coef, bias=self.bias).single()
        return self.bias if rec is None else float(rec["logit"])

    def score(self, user_id: str, movie_id: str, t: float) -> float:
        with self.driver.session(database=self.database) as session:
            return self._score(session, user_id, movie_id, t)

    # -- explications --------------------------------------------------------
    def top_paths(self, user_id: str, movie_id: str, t: float, k: int = 3) -> pd.DataFrame:
        return self._df("chemins_topk", userId=user_id, movieId=movie_id, t=int(t), k=k)

    def neighbors(self, user_id: str, movie_id: str, t: float, k: int = 3) -> pd.DataFrame:
        return self._df("voisins", userId=user_id, movieId=movie_id, t=int(t), k=k)

    def meta_summary(self, user_id: str, movie_id: str, t: float) -> pd.DataFrame:
        return self._df("resume_meta_chemins", userId=user_id, movieId=movie_id, t=int(t))

    def redundancy(self, user_id: str, movie_id: str, t: float) -> dict:
        df = self._df("redondance", userId=user_id, movieId=movie_id, t=int(t))
        return df.iloc[0].to_dict()

    # -- intervention par transaction annulée ---------------------------------
    def _remove(self, tx, removal: dict) -> None:
        for key, name in (("likes", "retirer_likes"), ("genres", "retirer_genres"),
                          ("persons", "retirer_personnes")):
            if removal.get(key):
                tx.run(self.q[name], pairs=removal[key]).consume()

    def score_without(self, user_id: str, movie_id: str, t: float, removal: dict) -> tuple[float, float]:
        """Retourne (logit sur G, logit sur G privé des relations données).

        `removal` = {"likes": [...], "genres": [...], "persons": [...]} (voir `removal_params`).
        Les suppressions sont faites dans une transaction explicitement annulée."""
        with self.driver.session(database=self.database) as session:
            tx = session.begin_transaction()
            try:
                before = self._score(tx, user_id, movie_id, t)
                self._remove(tx, removal)
                after = self._score(tx, user_id, movie_id, t)
            finally:
                tx.rollback()
        return before, after

    def recommended_without(self, user_id: str, movie_id: str, t: float, removal: dict,
                            top_n: int = 10) -> bool:
        """Le film figure-t-il encore dans les `top_n` recommandations une fois les relations
        données retirées ? (transaction annulée)

        Le film expliqué reste candidat même s'il perd toutes ses relations LIKES : son score est
        comparé à celui des autres films recommandés sur le graphe modifié."""
        with self.driver.session(database=self.database) as session:
            tx = session.begin_transaction()
            try:
                self._remove(tx, removal)
                logit = self._score(tx, user_id, movie_id, t)
                rows = tx.run(self.q["recommandations"], userId=user_id, t=int(t), coef=self.coef,
                              bias=self.bias, topN=top_n + 1)
                better = sum(1 for r in rows if r["movieId"] != movie_id and r["logit"] > logit)
            finally:
                tx.rollback()
        return logit > self.bias and better < top_n

    # -- règle de construction (étape 8) --------------------------------------
    def sentences(self, level: str, user_id: str, movie_id: str, t: float, k: int) -> list[str]:
        """Phrases d'explication pour l'unité choisie. Leur contenu (films, intermédiaires, nombres
        de chemins) vient des requêtes Cypher ; pour les chemins et les faisceaux, la phrase est mise
        en forme ici, pour les méta-chemins elle est écrite par la requête elle-même."""
        if level == "chemins_topk":
            link = {"CF": "comme l'utilisateur {x}, qui a aussi aimé ce film", "GENRE": "du même genre ({x})",
                    "ACTOR": "où joue {x}, comme dans ce film", "DIRECTOR": "du même réalisateur ({x})",
                    "PERSON_MIXED": "lié à ce film par {x}"}
            rows = self.top_paths(user_id, movie_id, t, k).to_dict("records")
            return [f"vous avez aimé « {r['filmAime']} », " + link[r["meta"]].format(x=r["x"]) for r in rows]
        if level == "faisceaux":
            rows = self.neighbors(user_id, movie_id, t, k).to_dict("records")
            return [f"vous avez aimé « {r['filmAime']} », que {r['chemins']} chemins relient à ce film" for r in rows]
        return self.meta_summary(user_id, movie_id, t)["phrase"].tolist()[:k]

    def adaptive_explanation(self, graph: TemporalGraph, pred, inst, n_eff_min: float,
                             budget: int = 7, top_n: int = 10) -> dict:
        """Règle hybride pour une prédiction du modèle transparent, vérifiée dans Neo4j.

        Les explications candidates sont construites ici, à partir du graphe exporté, et l'échelle
        est parcourue ici. Neo4j fournit N_eff (requête `redondance`), évalue le modèle et vérifie
        chaque candidate par deux transactions annulées (le film sort-il du top N sans elle ? y
        reste-t-il avec elle seule ?), puis fournit le contenu des phrases. Au-delà de
        `n_eff_min`, les chemins isolés ne sont pas essayés. Si aucune candidate ne réussit, la
        règle se replie sur le résumé par méta-chemins le plus complet de l'échelle."""
        user_id, movie_id, t = graph.node_key[inst.u], graph.node_key[inst.m], inst.case.t
        t0 = time.perf_counter()
        red = self.redundancy(user_id, movie_id, t)
        out = {"userId": user_id, "movieId": movie_id, "film": graph.node_name[inst.m],
               "chemins": int(red["chemins"]), "n_eff": float(red["nEff"]), "tests": 0, "reussite": False}
        mv, rng = ModelView(pred, inst), np.random.default_rng(0)
        level, k, expl = None, 0, None
        for level, ks in LADDER:
            if level == "chemins_topk" and out["n_eff"] >= n_eff_min:
                continue
            for k in ks:
                expl = run_explainer(level, inst, mv, k, rng)
                if len(expl.units) > budget:
                    continue
                out["tests"] += 1
                if self.recommended_without(user_id, movie_id, t, removal_params(graph, expl.edges), top_n):
                    continue            # pas nécessaire : le film reste recommandé sans elle
                rest = np.setdiff1d(inst.C, expl.edges)
                if self.recommended_without(user_id, movie_id, t, removal_params(graph, rest), top_n):
                    out["reussite"] = True
                    break
            if out["reussite"]:
                break
        # en cas d'échec, (level, k, expl) désignent le dernier barreau : le résumé le plus complet
        out.update(niveau=level, k=k, unites=len(expl.units), aretes=int(expl.edges.size),
                   phrases=self.sentences(level, user_id, movie_id, t, k),
                   secondes=time.perf_counter() - t0)
        return out


LADDER = (("chemins_topk", (1, 2, 3, 5, 7)), ("faisceaux", (1, 2, 3, 5, 7)), ("meta_chemins", (1, 2, 3)))


def removal_params(graph: TemporalGraph, edge_ids) -> dict:
    """Traduit des identifiants d'arêtes Python en paramètres des requêtes de suppression."""
    out = {"likes": [], "genres": [], "persons": []}
    key = graph.node_key
    for e in edge_ids:
        a, b, et = int(graph.src[e]), int(graph.dst[e]), int(graph.etype[e])
        if et == LIKES:
            u, m = (a, b) if graph.node_type[a] == USER else (b, a)
            out["likes"].append({"userId": key[u], "movieId": key[m]})
        elif et == IN_GENRE:
            out["genres"].append({"movieId": key[a], "genre": key[b]})
        elif et in (ACTED_IN, DIRECTED):
            out["persons"].append({"tmdbId": key[a], "movieId": key[b]})
    return out
