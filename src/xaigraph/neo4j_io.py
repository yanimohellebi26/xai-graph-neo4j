"""Accès à Neo4j : exécution de scripts Cypher et export du Property Graph."""
from __future__ import annotations

import hashlib
import re
import time
from pathlib import Path
from typing import Any

import pandas as pd
from neo4j import GraphDatabase, Driver

from .config import CACHE_DIR, CYPHER_DIR, Neo4jSettings

_SPLIT = re.compile(r";[ \t]*(?:\r?\n|$)")
_NAMED = re.compile(r"^//\s*@name:\s*(\w+)\s*$")


def load_queries(name: str | Path) -> dict[str, str]:
    """Lit un fichier de requêtes nommées (blocs introduits par '// @name: nom')."""
    path = Path(name)
    if not path.is_absolute():
        path = CYPHER_DIR / path
    queries: dict[str, list[str]] = {}
    current = None
    for line in path.read_text(encoding="utf-8").splitlines():
        match = _NAMED.match(line.strip())
        if match:
            current = match.group(1)
            queries[current] = []
        elif current is not None:
            queries[current].append(line)
    return {k: "\n".join(v).strip().rstrip(";").strip() for k, v in queries.items()}


def connect(settings: Neo4jSettings | None = None) -> Driver:
    s = settings or Neo4jSettings.from_env()
    auth = (s.user, s.password) if s.password else None
    driver = GraphDatabase.driver(s.uri, auth=auth, notifications_min_severity="OFF")
    driver.verify_connectivity()
    return driver


def _database() -> str:
    return Neo4jSettings.from_env().database


def split_statements(text: str) -> list[str]:
    """Découpe un script Cypher en instructions (séparateur ';' en fin de ligne)."""
    statements = []
    for chunk in _SPLIT.split(text):
        lines = [ln for ln in chunk.splitlines() if ln.strip() and not ln.strip().startswith("//")]
        if lines:
            statements.append("\n".join(lines))
    return statements


def run_script(driver: Driver, name: str | Path, params: dict[str, Any] | None = None,
               verbose: bool = True) -> list[dict[str, Any]]:
    """Exécute un script du dossier cypher/ instruction par instruction (auto-commit)."""
    path = Path(name)
    if not path.is_absolute():
        path = CYPHER_DIR / path
    out = []
    with driver.session(database=_database()) as session:
        for i, stmt in enumerate(split_statements(path.read_text(encoding="utf-8")), 1):
            t0 = time.perf_counter()
            used = {k: v for k, v in (params or {}).items() if f"${k}" in stmt}
            summary = session.run(stmt, used).consume()
            c = summary.counters
            info = {
                "statement": i,
                "seconds": round(time.perf_counter() - t0, 3),
                "nodes_created": c.nodes_created,
                "rels_created": c.relationships_created,
                "rels_deleted": c.relationships_deleted,
                "props_set": c.properties_set,
                "constraints_added": c.constraints_added,
                "indexes_added": c.indexes_added,
            }
            out.append(info)
            if verbose:
                head = stmt.splitlines()[0][:70]
                changes = {k: v for k, v in info.items() if k not in ("statement", "seconds") and v}
                print(f"  [{path.name} #{i}] {info['seconds']:.2f}s {changes} :: {head}")
    return out


def query_df(driver: Driver, cypher: str, **params: Any) -> pd.DataFrame:
    return driver.execute_query(cypher, params, database_=_database(),
                                result_transformer_=lambda r: r.to_df())


def query(driver: Driver, cypher: str, **params: Any) -> list[dict[str, Any]]:
    records, _, _ = driver.execute_query(cypher, params, database_=_database())
    return [r.data() for r in records]


# --- Export du graphe vers des tables (une table par type de noeud / relation) ---
_EXPORT = {
    "users": """MATCH (u:User)
                RETURN u.userId AS userId, u.tPred AS tPred, u.tLabel AS tLabel, u.split AS split,
                       u.nRatings AS nRatings""",
    "movies": """MATCH (m:Movie)
                 RETURN m.movieId AS movieId, m.title AS title, m.year AS year,
                        m.availableFrom AS availableFrom, m.nRatings AS nRatings""",
    "genres": "MATCH (g:Genre) RETURN g.name AS name",
    "persons": "MATCH (p:Person) RETURN p.tmdbId AS tmdbId, p.name AS name",
    "rated": """MATCH (u:User)-[r:RATED]->(m:Movie)
                RETURN u.userId AS userId, m.movieId AS movieId, r.rating AS rating,
                       r.timestamp AS ts, r.phase AS phase""",
    "in_genre": "MATCH (m:Movie)-[:IN_GENRE]->(g:Genre) RETURN m.movieId AS movieId, g.name AS genre",
    "acted_in": "MATCH (p:Person)-[:ACTED_IN]->(m:Movie) RETURN DISTINCT p.tmdbId AS tmdbId, m.movieId AS movieId",
    "directed": "MATCH (p:Person)-[:DIRECTED]->(m:Movie) RETURN DISTINCT p.tmdbId AS tmdbId, m.movieId AS movieId",
    "protocol": """MATCH (p:Protocol {name:'default'})
                   RETURN p.likeThreshold AS likeThreshold, p.histFrac AS histFrac,
                          p.cutTrain AS cutTrain, p.cutValid AS cutValid""",
}


def export_tables(driver: Driver, cache: bool = True) -> dict[str, pd.DataFrame]:
    """Exporte le Property Graph vers des DataFrames (et un cache parquet)."""
    tables = {name: query_df(driver, cy) for name, cy in _EXPORT.items()}
    if cache:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        for name, df in tables.items():
            df.to_parquet(CACHE_DIR / f"{name}.parquet", index=False)
    return tables


def load_tables() -> dict[str, pd.DataFrame]:
    """Recharge l'export depuis le cache (sans Neo4j)."""
    tables = {}
    for name in _EXPORT:
        path = CACHE_DIR / f"{name}.parquet"
        if not path.exists():
            raise FileNotFoundError(f"cache absent : {path} (lancer l'export Neo4j d'abord)")
        tables[name] = pd.read_parquet(path)
    return tables


def fingerprint(tables: dict[str, pd.DataFrame]) -> str:
    """Empreinte des tables exportées, lignes prises dans l'ordre renvoyé par Neo4j.

    Les identifiants d'arêtes du graphe en mémoire suivent cet ordre, dont dépendent les mesures
    tirées au hasard (stabilité, fidélité robuste). Deux exports de même empreinte donnent donc
    exactement le même graphe, sur une autre machine comme après une nouvelle exécution."""
    digest = hashlib.sha256()
    for name in sorted(tables):
        digest.update(name.encode("utf-8"))
        digest.update(tables[name].to_csv(index=False, lineterminator="\n").encode("utf-8"))
    return digest.hexdigest()[:16]
