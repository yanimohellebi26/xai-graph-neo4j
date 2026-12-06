"""Enregistre le résumé chiffré d'une exécution du notebook sur Google Colab.

    python tools/extract_colab_summary.py notebooks/XAI_Graph_Colab_execute.ipynb [URL du notebook Colab]

Le notebook exécuté (téléchargé depuis Colab avec ses sorties) se termine par une cellule qui
affiche un résumé entre les marqueurs RESUME_JSON_DEBUT et RESUME_JSON_FIN. Ce script vérifie
qu'aucune cellule n'a échoué, extrait ce résumé et l'écrit dans results/colab/resume_colab.json,
d'où tools/make_report_tables.py tire le tableau de l'annexe.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]
START, END = "RESUME_JSON_DEBUT", "RESUME_JSON_FIN"


def extract(path: Path) -> dict:
    nb = nbformat.read(path, as_version=4)
    code = [c for c in nb.cells if c.cell_type == "code"]
    errors = [out.get("ename") for c in code for out in c.get("outputs", []) if out.get("output_type") == "error"]
    if errors:
        raise SystemExit(f"{len(errors)} cellule(s) en erreur dans {path.name} : {errors[:3]}")
    # La dernière cellule n'affiche NOTEBOOK_OK que si « Tout exécuter » est allé jusqu'au bout
    # (Colab s'arrête à la première erreur). Les compteurs d'exécution ne sont pas fiables : Colab
    # ne les enregistre pas quand le navigateur est déconnecté pendant l'exécution.
    text = "".join(out.get("text", "") for out in code[-1].get("outputs", []) if out.get("output_type") == "stream")
    if START not in text or END not in text or "NOTEBOOK_OK" not in text:
        raise SystemExit("résumé final absent : le notebook n'a pas été exécuté jusqu'au bout")
    summary = json.loads(text[text.index(START) + len(START):text.index(END)])
    summary["cellules_de_code"] = len(code)
    return summary


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    path = Path(sys.argv[1])
    summary = extract(path)
    header = {"source": f"Sortie RESUME_JSON de la dernière cellule de {path.as_posix()}, notebook exécuté sur "
                        "Google Colab (runtime CPU, option High-RAM) ; extraite par tools/extract_colab_summary.py."}
    if len(sys.argv) > 2:
        header["notebook"] = sys.argv[2]
    out = ROOT / "results" / "colab" / "resume_colab.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({**header, **summary}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{out} : profil {summary['profil']}, {summary['coeurs']} coeurs, {summary['minutes']} minutes, "
          f"{summary['cellules_de_code']} cellules de code sans erreur")


if __name__ == "__main__":
    main()
