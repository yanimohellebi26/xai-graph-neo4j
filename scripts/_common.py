"""Préambule commun des scripts : rend le paquet `xaigraph` importable et charge le jeu de données."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")


def load_dataset():
    """Recharge le Property Graph exporté (cache parquet) ; lancer 01_graphe.py au préalable."""
    from xaigraph.neo4j_io import load_tables
    from xaigraph.protocol import build_dataset
    return build_dataset(load_tables())
