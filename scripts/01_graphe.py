"""Étapes 1-2 - Construire le Property Graph dans Neo4j et l'exporter.

    python scripts/01_graphe.py                  # schéma, protocole temporel, statistiques, export
    python scripts/01_graphe.py --stats-only     # statistiques et contrôles seulement
Prérequis : Neo4j démarré avec le jeu "Recommendations" (voir docker-compose.yml ou xaigraph.colab).
"""
import argparse

import _common  # noqa: F401
import pandas as pd


def main() -> None:
    from xaigraph import neo4j_io as nio
    from xaigraph.config import PROTOCOL_PARAMS, RESULTS_DIR
    from xaigraph.protocol import build_dataset

    ap = argparse.ArgumentParser()
    ap.add_argument("--stats-only", action="store_true")
    args = ap.parse_args()

    driver = nio.connect()
    if not args.stats_only:
        print("== Schéma (contraintes, index)")
        nio.run_script(driver, "01_schema.cypher")
        print("== Protocole temporel")
        nio.run_script(driver, "02_protocole_temporel.cypher", PROTOCOL_PARAMS)

    out = RESULTS_DIR / "graphe"
    out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)
    for name, cypher in nio.load_queries("03_statistiques.cypher").items():
        params = {"likeThreshold": PROTOCOL_PARAMS["likeThreshold"]} if "$likeThreshold" in cypher else {}
        df = nio.query_df(driver, cypher, **params)
        df.to_csv(out / f"{name}.csv", index=False)
        print(f"\n-- {name}\n{df.to_string(index=False)}")

    if args.stats_only:
        driver.close()
        return
    tables = nio.export_tables(driver)
    driver.close()
    # Empreinte de l'export : permet de vérifier qu'une autre exécution part du même graphe.
    empreinte = nio.fingerprint(tables)
    pd.DataFrame([{"empreinte": empreinte, **{name: len(df) for name, df in tables.items()}}]).to_csv(
        out / "empreinte_export.csv", index=False)
    ds = build_dataset(tables)
    print("\n== Graphe exporté :", ds.graph.describe())
    print("== Empreinte des tables exportées :", empreinte)
    print("== Utilisateurs par période :", {s: len(ds.split(s)) for s in ("train", "valid", "test")})


if __name__ == "__main__":
    main()
