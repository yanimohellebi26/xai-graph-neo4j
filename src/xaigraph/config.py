"""Configuration : chemins du projet, connexion Neo4j, constantes du protocole."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _find_root() -> Path:
    env = os.environ.get("XAIGRAPH_ROOT")
    if env:
        return Path(env).resolve()
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "cypher").is_dir():
            return parent
    return here.parents[2]


ROOT = _find_root()
CYPHER_DIR = ROOT / "cypher"
DATA_DIR = ROOT / "data"
CACHE_DIR = DATA_DIR / "cache"
RESULTS_DIR = Path(os.environ.get("XAIGRAPH_RESULTS", ROOT / "results"))


def load_env(path: Path | None = None) -> None:
    """Charge un fichier .env (clé=valeur) sans écraser l'environnement existant."""
    path = path or ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


@dataclass(frozen=True)
class Neo4jSettings:
    uri: str
    user: str
    password: str
    database: str

    @classmethod
    def from_env(cls) -> "Neo4jSettings":
        load_env()
        return cls(
            uri=os.environ.get("NEO4J_URI", "bolt://127.0.0.1:7687"),
            user=os.environ.get("NEO4J_USER", "neo4j"),
            password=os.environ.get("NEO4J_PASSWORD", ""),
            database=os.environ.get("NEO4J_DATABASE", "neo4j"),
        )


# --- Protocole expérimental (mêmes valeurs que les paramètres Cypher) ---------
LIKE_THRESHOLD = 4.0   # "u aime m"  <=>  note >= 4
HIST_FRAC = 0.8        # part des notes d'un utilisateur connue à l'instant de prédiction
Q_TRAIN = 0.6          # quantile de tPred séparant train / valid
Q_VALID = 0.8          # quantile de tPred séparant valid / test
MIN_HISTORY_LIKES = 5  # un utilisateur évalué doit avoir au moins 5 films aimés connus

PROTOCOL_PARAMS = {
    "likeThreshold": LIKE_THRESHOLD,
    "histFrac": HIST_FRAC,
    "qTrain": Q_TRAIN,
    "qValid": Q_VALID,
}
