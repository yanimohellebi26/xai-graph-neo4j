"""Exécute un notebook de bout en bout (test hors Colab) et affiche la fin de ses sorties.

    python tools/execute_notebook.py notebooks/XAI_Graph_Colab.ipynb sortie.ipynb
Prévu pour une machine Linux jetable (conteneur Docker) : le notebook installe Neo4j dans /content.
"""
from __future__ import annotations

import sys
import time

import nbformat
from nbclient import NotebookClient


def main() -> None:
    src, dst = sys.argv[1], sys.argv[2]
    nb = nbformat.read(src, as_version=4)
    client = NotebookClient(nb, timeout=6 * 3600, kernel_name="python3", allow_errors=False)
    t0 = time.time()
    try:
        client.execute()
        status = "OK"
    except Exception as exc:  # on enregistre quand même les sorties obtenues
        status = f"ECHEC : {type(exc).__name__}: {str(exc)[-3000:]}"
    nbformat.write(nb, dst)
    print(f"statut : {status} | {time.time() - t0:.0f} s")
    for cell in nb.cells[-3:]:
        for out in cell.get("outputs", []):
            text = out.get("text") or "".join(out.get("data", {}).get("text/plain", ""))
            if text:
                print(text[-2500:])
    sys.exit(0 if status == "OK" else 1)


if __name__ == "__main__":
    main()
