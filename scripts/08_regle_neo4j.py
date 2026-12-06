"""Étape 8 - La règle de construction vérifiée dans Neo4j (modèle transparent).

    python scripts/08_regle_neo4j.py [--users 20]

Pour la première recommandation de quelques utilisateurs de test, choisis pour couvrir toute la
gamme de redondance : N_eff par requête Cypher, choix du niveau d'agrégation, vérification de
chaque explication candidate par transactions annulées (Neo4j évalue le modèle sur le graphe
modifié), contenu des phrases fourni par les requêtes. Les candidates sont construites en Python
à partir du graphe exporté. Le résultat est comparé à la même règle vérifiée en mémoire.
"""
import argparse
import json

import _common  # noqa: F401


def main() -> None:
    from xaigraph import neo4j_io as nio, pipeline
    from xaigraph.config import RESULTS_DIR
    from xaigraph.verification import verify_rule

    ap = argparse.ArgumentParser()
    ap.add_argument("--users", type=int, default=20)
    args = ap.parse_args()

    ds = _common.load_dataset()
    model = pipeline.load_models()["chemins"]
    summary = json.loads((RESULTS_DIR / "resume.json").read_text(encoding="utf-8"))
    n_eff_min = float(summary["regles_movielens"]["decision"]["seuils_redondance"]["chemins"])

    driver = nio.connect()
    table = verify_rule(ds, model, driver, n_eff_min, n_users=args.users)
    likes = nio.query(driver, "MATCH ()-[l:LIKES]->() RETURN count(l) AS likes")[0]["likes"]
    driver.close()

    out = RESULTS_DIR / "verification"
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / "regle_neo4j.csv", index=False)
    print(f"\nSeuil de redondance : {n_eff_min:g} | réussite : {table['reussite'].mean():.0%} | "
          f"identique à la règle en mémoire : {table['identique_en_memoire'].mean():.0%} | "
          f"relations LIKES après les transactions annulées : {likes}")


if __name__ == "__main__":
    main()
