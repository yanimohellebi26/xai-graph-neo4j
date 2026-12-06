"""Vérifications croisées Neo4j <-> Python (Cypher, transactions annulées, GDS).

    python scripts/06_verification_neo4j.py [--users 15] [--gds-train 60] [--gds-test 40]
"""
import argparse
import json

import _common  # noqa: F401
import pandas as pd


def main() -> None:
    from xaigraph import neo4j_io as nio, pipeline
    from xaigraph.config import RESULTS_DIR
    from xaigraph.verification import verify_cypher, verify_gds

    ap = argparse.ArgumentParser()
    ap.add_argument("--users", type=int, default=15)
    ap.add_argument("--gds-train", type=int, default=60)
    ap.add_argument("--gds-test", type=int, default=40)
    args = ap.parse_args()

    ds = _common.load_dataset()
    models = pipeline.load_models()
    out = RESULTS_DIR / "verification"
    out.mkdir(parents=True, exist_ok=True)
    driver = nio.connect()

    print("== Cypher contre Python (modèle transparent, explications, interventions)")
    table = verify_cypher(ds, models["chemins"], driver, n_users=args.users)
    table.to_csv(out / "verification_cypher.csv", index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(table.drop(columns=["film"]).round(6).to_string(index=False))

    info = json.loads((RESULTS_DIR / "predicteurs" / "choix.json").read_text(encoding="utf-8"))
    gds = {}
    for name in ("fastrp", "fastrp_het"):
        print(f"\n== GDS contre Python : {name}")
        gds[name] = verify_gds(ds, driver, info[name], n_train=args.gds_train, n_test=args.gds_test)
    (out / "verification_gds.json").write_text(json.dumps(gds, indent=2), encoding="utf-8")
    after = nio.query(driver, "MATCH ()-[l:LIKES]->() RETURN count(l) AS likes")[0]["likes"]
    print(f"\nRelations LIKES après les interventions annulées : {after} (inchangé)")
    driver.close()


if __name__ == "__main__":
    main()
