"""Génère les notebooks Colab à partir des sources du projet.

    python tools/build_notebook.py probe    -> notebooks/00_test_infrastructure_colab.ipynb
    python tools/build_notebook.py main     -> notebooks/XAI_Graph_Colab.ipynb

Les notebooks sont autonomes : le code du paquet `xaigraph`, les scripts Cypher et les
tests sont écrits dans l'environnement Colab par des cellules %%writefile.
"""
from __future__ import annotations

import sys
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks"
WORKDIR = "/content/xai_graph"


def md(text: str):
    return new_markdown_cell(text.strip("\n"))


def code(text: str):
    return new_code_cell(text.strip("\n"))


def writefile(rel: str, target: str | None = None):
    """Cellule qui recrée un fichier du projet dans l'environnement d'exécution."""
    content = (ROOT / rel).read_text(encoding="utf-8")
    return new_code_cell(f"%%writefile {target or WORKDIR + '/' + rel}\n{content}")


def save(cells, name: str, gpu: bool = False) -> Path:
    for i, cell in enumerate(cells):          # identifiants stables : deux constructions donnent le même fichier
        cell["id"] = f"cellule-{i:03d}"
    nb = new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.metadata["colab"] = {"provenance": [], "toc_visible": True}
    if gpu:
        nb.metadata["accelerator"] = "GPU"
    OUT.mkdir(exist_ok=True)
    path = OUT / name
    nbformat.write(nb, path)
    return path


def build_probe() -> Path:
    cells = [
        md("""
# Test d'infrastructure : Neo4j 5.26 + Graph Data Science dans Google Colab

Ce notebook vérifie que l'environnement Colab peut héberger le Property Graph du projet :
installation de Java, de Neo4j Community et du plugin GDS, chargement du jeu
« Recommendations », puis requêtes Cypher et GDS de contrôle.
"""),
        code("""
import os, platform, subprocess, sys
print("python", sys.version.split()[0], "|", platform.platform())
print("cpus", os.cpu_count())
print(subprocess.run("free -g | head -2; nvidia-smi -L 2>/dev/null || echo 'pas de GPU'; java -version 2>&1 | head -1",
                     shell=True, capture_output=True, text=True).stdout)
"""),
        code("!mkdir -p /content/probe"),
        writefile("src/xaigraph/colab.py", "/content/probe/xaigraph_colab.py"),
        code("""
import sys
sys.path.insert(0, "/content/probe")
import xaigraph_colab as colab
info = colab.install()
info
"""),
        code("""
!pip -q install neo4j
from neo4j import GraphDatabase
driver = GraphDatabase.driver(info["uri"], auth=None)
def q(cypher, **params):
    records, _, _ = driver.execute_query(cypher, params, database_="neo4j")
    return [r.data() for r in records]
print(q("CALL dbms.components() YIELD name, versions, edition RETURN name, versions, edition"))
print("GDS", q("RETURN gds.version() AS v"))
print(q("MATCH (n) RETURN count(n) AS noeuds"), q("MATCH ()-[r]->() RETURN count(r) AS relations"))
print(q("MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS n ORDER BY n DESC"))
"""),
        code("""
# Contrôle GDS : projection d'un instantané (relations antérieures à une date) et FastRP.
t = 1342748396
print(q('''
MATCH (u:User)-[r:RATED]->(m:Movie) WHERE r.rating >= 4 AND r.timestamp < $t
WITH gds.graph.project('probe', u, m, {}, {undirectedRelationshipTypes: ['*']}) AS g
RETURN g.graphName AS graphe, g.nodeCount AS noeuds, g.relationshipCount AS relations''', t=t))
print(q('''
CALL gds.fastRP.stream('probe', {embeddingDimension: 16, iterationWeights: [0.0, 1.0, 1.0], randomSeed: 42})
YIELD nodeId, embedding RETURN count(*) AS plongements, size(collect(embedding)[0]) AS dimension'''))
print(q("CALL gds.graph.drop('probe') YIELD graphName RETURN graphName"))
driver.close()
print("PROBE_OK")
"""),
    ]
    return save(cells, "00_test_infrastructure_colab.ipynb")


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else "probe"
    if target == "probe":
        print(build_probe())
    elif target == "main":
        from build_main_notebook import build_main
        print(build_main())
    else:
        raise SystemExit(f"cible inconnue : {target}")


if __name__ == "__main__":
    main()
