"""Génère les tableaux LaTeX, les nombres cités dans le texte et les figures du rapport.

    python tools/make_report_tables.py

Tout ce qui est chiffré dans le rapport vient d'ici : rapport/tables/nombres.tex définit une
commande par nombre cité (\\NecTopTroisTransparent, ...), et chaque tableau est un fichier
rapport/tables/<nom>.tex. Les sources sont les fichiers de results/ (voir scripts/07_analyse.py).
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
RES, REPORT = ROOT / "results", ROOT / "rapport"
TAB, FIG = REPORT / "tables", REPORT / "figures"

MODELS = {"chemins": "Transparent", "fastrp": "Fastrp", "fastrp_het": "FastrpHet"}
MODEL_TITLES = {"chemins": "Transparent (chemins)", "fastrp": "Boîte noire FastRP",
                "fastrp_het": "Boîte noire FastRP hétérogène"}
K_NAMES = {1: "Un", 2: "Deux", 3: "Trois", 5: "Cinq", 7: "Sept", 10: "Dix", 20: "Vingt"}
EXPL = {"aleatoire": "Alea", "chemins_topk": "Top", "chemins_topk_aa": "TopAa", "exact": "Exact",
        "voisins": "Voisins", "voisins_film": "VoisinsFilm", "faisceaux": "Faisceaux",
        "meta_chemins": "Meta", "occlusion": "Occlusion"}
MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
          "octobre", "novembre", "décembre"]

MACROS: dict[str, str] = {}


# ---------------------------------------------------------------------------
# Mise en forme
# ---------------------------------------------------------------------------
def num(x, d: int = 2) -> str:
    """Nombre au format français, utilisable en mode texte comme en mode mathématique."""
    if x is None or not np.isfinite(float(x)):
        return "--"
    s = f"{abs(float(x)):.{d}f}"
    whole, _, frac = s.partition(".")
    whole = re.sub(r"(?<=\d)(?=(\d{3})+$)", r"\\,", whole)
    negative = float(x) < 0 and float(s) != 0
    return (r"\ensuremath{-}" if negative else "") + whole + ("{,}" + frac if frac else "")


def pct(x, d: int = 0) -> str:
    return "--" if x is None or not np.isfinite(float(x)) else num(100 * float(x), d) + r"~\%"


def integer(x) -> str:
    return num(round(float(x)), 0)


def date_fr(iso: str) -> str:
    y, m, d = iso.split("-")
    return f"{d}/{m}/{y}"


def month_fr(iso: str) -> str:
    y, m, _ = iso.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def M(name: str, value: str) -> None:
    assert re.fullmatch(r"[A-Za-z]+", name), f"nom de commande invalide : {name}"
    assert name not in MACROS, f"commande définie deux fois : {name}"
    MACROS[name] = value


def write(name: str, lines: list[str]) -> None:
    TAB.mkdir(parents=True, exist_ok=True)
    (TAB / f"{name}.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def table(name: str, colspec: str, header: list[str], rows: list, caption: str, label: str,
          size: str = r"\small", tabcolsep: str | None = None) -> None:
    """Écrit un tableau booktabs, réduit à la largeur du texte s'il la dépasse.
    `rows` contient des listes de cellules ou des lignes brutes (str)."""
    lines = [r"\begin{table}[H]", rf"\centering{size}"]
    if tabcolsep:
        lines.append(rf"\setlength{{\tabcolsep}}{{{tabcolsep}}}")
    lines += [r"\resizebox{\ifdim\width>\linewidth\linewidth\else\width\fi}{!}{%",
              rf"\begin{{tabular}}{{{colspec}}}", r"\toprule", *header, r"\midrule"]
    for row in rows:
        lines.append(row if isinstance(row, str) else " & ".join(row) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}}", rf"\caption{{{caption}}}", rf"\label{{{label}}}", r"\end{table}"]
    write(name, lines)


def read(rel: str) -> pd.DataFrame:
    return pd.read_csv(RES / rel)


# ---------------------------------------------------------------------------
# Étapes 1-2 : données et protocole
# ---------------------------------------------------------------------------
def part_graph() -> None:
    nodes = read("graphe/volumes_noeuds.csv").set_index("type")["n"]
    rels = read("graphe/volumes_relations.csv").set_index("type")["n"]
    notes = read("graphe/notes.csv").iloc[0]
    act = read("graphe/duree_activite.csv").iloc[0]
    naive = read("graphe/split_global_naif.csv").iloc[0]
    proto = read("graphe/protocole.csv").set_index("split")
    n_nodes = int(nodes[["User", "Movie", "Genre", "Person"]].sum())
    n_rels = int(rels[["RATED", "ACTED_IN", "IN_GENRE", "DIRECTED"]].sum())

    M("NbUtilisateurs", integer(nodes["User"]))
    M("NbFilms", integer(nodes["Movie"]))
    M("NbNotes", integer(rels["RATED"]))
    M("NbLikes", integer(rels["LIKES"]))
    M("NbUtilisateursUnJour", integer(act["actifsMoinsDunJour"]))
    M("DureeMedianeMinutes", integer(act["medianeJours"] * 24 * 60))
    M("NbActifsApresCoupe", integer(naive["actifsApresLaCoupe"]))
    M("NbTestablesNaif", integer(naive["testables"]))
    M("NbUtilisateursTest", integer(proto.loc["test", "evaluables"]))
    M("NbUtilisateursValid", integer(proto.loc["valid", "evaluables"]))
    M("NbUtilisateursTrain", integer(proto.loc["train", "evaluables"]))
    for name in ("controle_fuite_historique", "controle_fuite_cibles", "controle_fuite_etiquettes", "controle_likes"):
        assert int(read(f"graphe/{name}.csv").to_numpy().sum()) == 0, f"invariant violé : {name}"
    # Cibles retenues et notes écartées (postérieures à la coupe de la période de l'utilisateur).
    window = read("graphe/cibles_par_periode.csv").set_index("split")
    assert int(window.loc["test", "ecartees"]) == 0, "aucune note ne doit être écartée en test"
    for split, short in (("train", "Train"), ("valid", "Valid")):
        w = window.loc[split]
        M(f"NbCiblesAimees{short}", integer(w["ciblesAimees"]))
        M(f"NbCiblesEcartees{short}", integer(w["ecarteesAimees"]))
        M(f"PartCiblesEcartees{short}", pct(w["ecarteesAimees"] / (w["ciblesAimees"] + w["ecarteesAimees"]), 1))
        M(f"NbUtilisateursEcartes{short}", integer(w["utilisateursConcernes"]))
    M("NbCiblesAimeesTest", integer(window.loc["test", "ciblesAimees"]))
    # Empreinte des tables exportées sur lesquelles portent toutes les expériences.
    fp = local_fingerprint()
    M("EmpreinteExport", rf"\texttt{{{fp}}}")
    fp_file = RES / "graphe" / "empreinte_export.csv"
    claim(fp_file.exists() and pd.read_csv(fp_file, dtype=str)["empreinte"].iloc[0] == fp,
          "l'empreinte du cache (data/cache) n'est pas celle enregistrée par scripts/01_graphe.py")

    tt = lambda s: rf"\texttt{{{s}}}"
    rows = [
        ["Entités (nœuds)", tt(":User"), integer(nodes["User"])],
        ["", tt(":Movie"), integer(nodes["Movie"])],
        ["", tt(":Genre"), integer(nodes["Genre"])],
        ["", rf"{tt(':Person')} ({tt(':Actor')} {integer(nodes['Person:Actor'])}, "
             rf"{tt(':Director')} {integer(nodes['Person:Director'])})", integer(nodes["Person"])],
        r"\midrule",
        ["Relations", tt(r"(:User)-[:RATED \{rating, timestamp\}]->(:Movie)"), integer(rels["RATED"])],
        ["", tt(r"(:Person)-[:ACTED\_IN \{role\}]->(:Movie)"), integer(rels["ACTED_IN"])],
        ["", tt(r"(:Movie)-[:IN\_GENRE]->(:Genre)"), integer(rels["IN_GENRE"])],
        ["", tt(r"(:Person)-[:DIRECTED \{role\}]->(:Movie)"), integer(rels["DIRECTED"])],
        r"\midrule",
        ["Relation dérivée", tt(r"(:User)-[:LIKES \{ts\}]->(:Movie)") + r" \ (note $\geq 4$)", integer(rels["LIKES"])],
    ]
    table("volumes", "llr", [r" & Type & Nombre \\"], rows,
          f"Contenu du Property Graph : {integer(n_nodes)} nœuds et {integer(n_rels)} relations d'origine. "
          f"Les notes s'étendent de {month_fr(notes['premiere'])} à {month_fr(notes['derniere'])}.", "tab:volumes")

    names = {"train": "Apprentissage", "valid": "Validation", "test": "Test"}
    rows = [[names[s], integer(r["utilisateurs"]), integer(r["evaluables"]), date_fr(r["premierTPred"]),
             date_fr(r["dernierTPred"])] for s, r in proto.loc[["train", "valid", "test"]].iterrows()]
    table("split", "lrrrr",
          [r"Période & Utilisateurs & Évaluables & $t_u$ du plus ancien & $t_u$ du plus récent \\"], rows,
          r"Répartition chronologique des utilisateurs. Un utilisateur est \emph{évaluable} s'il a au moins cinq "
          r"films aimés avant $t_u$ et, dans sa fenêtre d'observation, au moins une cible aimée parmi les films "
          r"déjà aimés par quelqu'un à cet instant (requête \texttt{protocole}).", "tab:split")


# ---------------------------------------------------------------------------
# Étape 3 : prédicteurs
# ---------------------------------------------------------------------------
FASTRP_NAME = "fastrp (LIKES seules) + rég. logistique"
FASTRP_HET_NAME = "fastrp hétérogène + rég. logistique"
PREDICTOR_LABELS = {
    "aleatoire": "Aléatoire",
    "popularite": "Popularité (nombre de \\texttt{LIKES} reçus)",
    "chemins CF sans apprentissage (count)": r"Chemins \textsc{cf}, comptage",
    "chemins CF sans apprentissage (aa)": r"Chemins \textsc{cf}, Adamic-Adar ($1/\log d$)",
    "chemins CF sans apprentissage (l3)": r"Chemins \textsc{cf}, racine ($1/\sqrt{d}$)",
    "chemins CF sans apprentissage (rw)": r"Chemins \textsc{cf}, marche aléatoire ($1/d$)",
    "chemins appris (aa)": "Cinq méta-chemins appris, Adamic-Adar",
    "chemins appris (l3)": "Cinq méta-chemins appris, racine",
    "chemins appris (rw)": r"\textbf{Transparent} (cinq méta-chemins appris, $1/d$)",
    FASTRP_NAME: r"\textbf{Boîte noire FastRP} (\texttt{LIKES} seules)",
    FASTRP_HET_NAME: r"\textbf{Boîte noire FastRP hétérogène}",
}
PREDICTOR_KEYS = {"chemins appris (rw)": "Transparent", "popularite": "Popularite",
                  FASTRP_NAME: "Fastrp", FASTRP_HET_NAME: "FastrpHet"}
WARNINGS: list[str] = []


def claim(condition, message: str) -> None:
    """Affirmation qualitative du texte qui dépend des résultats : signalée si elle ne tient plus."""
    if not bool(condition):
        WARNINGS.append(message)


def local_fingerprint() -> str:
    """Empreinte des tables exportées de Neo4j (cache) utilisées par les expériences locales."""
    from xaigraph.neo4j_io import fingerprint, load_tables

    return fingerprint(load_tables())


def _weights(values) -> str:
    return "(" + ", ".join(f"{w:g}".replace(".", "{,}") for w in values) + ")"


def part_predictors() -> None:
    q = read("predicteurs/qualite.csv")
    test = q[q["split"] == "test"].set_index("predicteur")
    valid = q[q["split"] == "valid"].set_index("predicteur")
    cols = ["auc_global", "ap_global", "hit@10", "ndcg@10", "mrr", "auc_aime_vs_non_aime"]
    rows = []
    for key, label in PREDICTOR_LABELS.items():
        if key in test.index:
            if key in ("chemins CF sans apprentissage (count)", "chemins appris (aa)", FASTRP_NAME):
                rows.append(r"\addlinespace")
            rows.append([label] + [num(test.loc[key, c], 3) for c in cols])
    table("predicteurs", "lrrrrrr",
          [r"Prédicteur & AUC & AP & Hit@10 & NDCG@10 & MRR & AUC aimé / non aimé \\"], rows,
          f"Qualité des prédicteurs sur les {MACROS['NbUtilisateursTest']} utilisateurs de test. AUC et AP : "
          r"cibles aimées contre 100 films non notés tirés au hasard par utilisateur. Hit@10, NDCG@10, MRR : "
          r"classement de tous les films candidats. Dernière colonne : AUC des cibles aimées contre les cibles "
          r"notées moins de 4.", "tab:predicteurs")
    for key, short in PREDICTOR_KEYS.items():
        M(f"AucTest{short}", num(test.loc[key, "auc_global"], 3))
        M(f"HitDixTest{short}", pct(test.loc[key, "hit@10"]))
        M(f"AucValid{short}", num(valid.loc[key, "auc_global"], 3))
    M("AucAimeNonAimeMax", num(test["auc_aime_vs_non_aime"].max(), 2))
    for wgt, short in (("count", "Comptage"), ("aa", "Aa"), ("l3", "Racine"), ("rw", "Marche")):
        r = test.loc[f"chemins CF sans apprentissage ({wgt})"]
        M(f"AucSansApprentissage{short}", num(r["auc_global"], 3))

    # Tête de classement : écart à la popularité, apparié par utilisateur.
    gaps = read("tables/predicteurs_intervalles.csv").set_index(["predicteur", "mesure"])
    metrics = (("hit@10", "Hit"), ("ndcg@10", "Ndcg"), ("mrr", "Mrr"), ("auc", "AucMoyenne"))
    rows = [[PREDICTOR_LABELS["popularite"]] + [c for m, _ in metrics[:3] for c in (num(test.loc["popularite", m], 3), "--")]]
    for name, key in (("chemins", "chemins appris (rw)"), ("fastrp", FASTRP_NAME), ("fastrp_het", FASTRP_HET_NAME)):
        cells = [PREDICTOR_LABELS[key]]
        for metric, short in metrics:
            r = gaps.loc[(name, metric)]
            text = f"{num(r['ecart'], 3)} [{num(r['ecart_bas'], 3)} ; {num(r['ecart_haut'], 3)}]"
            M(f"Ecart{short}{MODELS[name]}", text)
            if short != "AucMoyenne":
                cells += [num(test.loc[key, metric], 3), text]
        rows.append(cells)
        M(f"NdcgDixTest{MODELS[name]}", num(test.loc[key, "ndcg@10"], 3))
        M(f"MrrTest{MODELS[name]}", num(test.loc[key, "mrr"], 3))
        claim(gaps.loc[(name, "auc"), "ecart_bas"] > 0, f"l'AUC par utilisateur ne dépasse plus la popularité ({name}) : section 4")
    M("NdcgDixTestPopularite", num(test.loc["popularite", "ndcg@10"], 3))
    M("MrrTestPopularite", num(test.loc["popularite", "mrr"], 3))
    table("tete_classement", "lrcrcrc",
          [r" & \multicolumn{2}{c}{Hit@10} & \multicolumn{2}{c}{NDCG@10} & \multicolumn{2}{c}{MRR} \\",
           r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}",
           r"Prédicteur & valeur & écart & valeur & écart & valeur & écart \\"], rows,
          r"Tête de classement : écart à la popularité, apparié par utilisateur de test, avec son intervalle de "
          r"confiance à 95~\% (5\,000 rééchantillonnages des utilisateurs).", "tab:tete", size=r"\footnotesize",
          tabcolsep="4pt")
    claim(all(gaps.loc[("chemins", m), "ecart_bas"] <= 0 for m, _ in metrics[:3]),
          "tête de classement : le modèle transparent dépasse désormais la popularité (section 4, README, page)")
    claim(gaps.loc[("fastrp", "mrr"), "ecart_bas"] > 0 and gaps.loc[("fastrp", "ndcg@10"), "ecart_bas"] > 0
          and gaps.loc[("fastrp", "hit@10"), "ecart_bas"] <= 0,
          "tête de classement : les écarts de FastRP à la popularité ne sont plus ceux décrits (section 4, README, page)")

    # Configurations retenues : le texte les cite à partir de ces nombres.
    choice = json.loads((RES / "predicteurs" / "choix.json").read_text(encoding="utf-8"))
    for key, short in (("fastrp", "Fastrp"), ("fastrp_het", "FastrpHet")):
        hp = choice[key]
        M(f"ChoixIter{short}", _weights(hp["iter_weights"]))
        M(f"ChoixGamma{short}", num(hp["norm_strength"], 1))
        M(f"ChoixDim{short}", integer(hp["dim"]))
    M("ChoixPoidsContenu", num(choice["fastrp_het"]["type_weights"][1], 2))
    if tuple(choice["fastrp"]["iter_weights"]) != (0.0, 1.0, 1.0):
        WARNINGS.append("les poids d'itération retenus ne sont plus (0, 1, 1) : revoir le paragraphe sur la "
                        "portée (section 7) et le tableau `portee`")
    if choice["ponderation_chemins"] != "rw":
        WARNINGS.append("la pondération retenue pour le modèle transparent n'est plus `rw` : revoir la section 4")
    best_valid = valid.loc[[FASTRP_NAME, FASTRP_HET_NAME], "auc_global"]
    M("MeilleureBoiteNoireValid", "la première" if best_valid.iloc[0] >= best_valid.iloc[1] else "la seconde")

    grid = read("predicteurs/selection_fastrp.csv")
    M("NbConfigsGrille", integer(grid["config"].nunique()))
    best = grid.sort_values("auc_global", ascending=False).drop_duplicates("config")
    chosen = {json.dumps({k: v for k, v in choice[key].items() if k != "C"}): label
              for key, label in (("fastrp", "FastRP"), ("fastrp_het", "FastRP hétérogène"))}
    rows = []
    for _, r in best.iterrows():
        cfg = json.loads(r["config"])
        tw = cfg.get("type_weights")
        relations = ("toutes, poids 1" if tw is None else r"\texttt{LIKES} seules" if not any(tw[1:])
                     else f"contenu pondéré à {num(tw[1], 2)}")
        rows.append([_weights(cfg["iter_weights"]), num(cfg["norm_strength"], 1),
                     relations, "oui" if cfg.get("degree_feats") else "non", num(r["C"], 2),
                     num(r["auc_global"], 4), num(r["ap_global"], 3), num(r["hit@10"], 3),
                     chosen.get(json.dumps(cfg), "")])
    if set(chosen.values()) - {row[-1] for row in rows}:
        WARNINGS.append("une configuration retenue n'a pas été retrouvée dans la grille (tableau `grille`)")
    table("grille", "llllrrrrl",
          [r"Poids d'itération & $\gamma$ & Relations & Degrés & $C$ & AUC & AP & Hit@10 & Retenue \\"], rows,
          r"Grille de sélection de la boîte noire, évaluée sur les utilisateurs de validation (meilleure "
          r"régularisation $C$ de chaque configuration, dimension 128). La dernière colonne indique les deux "
          r"configurations conservées : la meilleure parmi celles qui ne lisent que les relations "
          r"\texttt{LIKES}, et la meilleure parmi celles qui lisent aussi les relations de contenu.", "tab:grille",
          size=r"\footnotesize")

    coef = read("predicteurs/modele_chemins.csv").set_index("meta_chemin")
    for key, short in (("CF", "Cf"), ("GENRE", "Genre"), ("ACTOR", "Acteur"), ("DIRECTOR", "Realisateur"),
                       ("PERSON_MIXED", "Mixte")):
        M(f"Beta{short}", num(coef.loc[key, "beta"], 3))


# ---------------------------------------------------------------------------
# Étape 6 : expérience MovieLens
# ---------------------------------------------------------------------------
MAIN_ROWS = [("aleatoire", 3, "Chemins aléatoires (3)"), ("chemins_topk", 3, "Top-3 chemins"),
             ("exact", 3, "Chemins exacts (3)"), ("voisins", 3, "Voisins de l'utilisateur (3)"),
             ("voisins_film", 3, "Voisins du film (3)"), ("faisceaux", 3, "Faisceaux (3)"),
             ("meta_chemins", 1, "Méta-chemin (1)"), ("occlusion", 3, "Occlusion (3)"),
             ("contrefactuel", 10, r"Contrefactuel glouton ($\leq 10$)")]
MAIN_HEADER = [r"Stratégie & Unités & Arêtes & Néc. & Néc. stricte & Suf. & Bascule & Maintien & Stab. & Appels & ms \\"]


def _main_block(s: pd.DataFrame, model: str) -> list:
    rows = [rf"\multicolumn{{11}}{{l}}{{\emph{{{MODEL_TITLES[model]}}}}} \\"]
    for explainer, k, label in MAIN_ROWS:
        r = s[(s["model"] == model) & (s["explainer"] == explainer) & (s["k"] == k)]
        if r.empty:
            continue
        r = r.iloc[0]
        ms = r["cost_ms"]
        rows.append([label, num(r["n_units"], 1), integer(r["n_edges"]), num(r["nec_share"]),
                     num(r["nec_share_strict"]), num(r["suf_share"]), pct(r["flip_plus"]), pct(r["kept_only"]),
                     num(r["stab_units_5"]), integer(r["cost_calls"]), num(ms, 1 if ms < 10 else 0)])
    return rows


MAIN_CAPTION = (r"Néc. et Suf. : moyennes des parts de l'effet des chemins (équation~\ref{eq:parts}, parts "
                r"bornées à $[-1 ; 2]$) ; Néc. stricte : on ne "
                r"retire que les arêtes médianes $m_1 - x$, propres aux chemins cités ; Bascule : le film sort "
                r"du top 10 quand on retire l'explication ; Maintien : il y reste avec l'explication seule ; "
                r"Stab. : indice de Jaccard des unités après retrait de 5~\% des arêtes ; Appels et ms : coût "
                r"de calcul de l'explication (hors énumération des chemins).")


def part_movielens() -> None:
    from xaigraph import analysis

    s = read("tables/movielens_synthese.csv")
    inst = read("tables/movielens_instances.csv").set_index("model")
    n_inst = int(inst["instances"].iloc[0])
    M("NbInstances", integer(n_inst))

    for model, short in MODELS.items():
        i = inst.loc[model]
        M(f"CheminsMed{short}", integer(i["chemins_mediane"]))
        M(f"NeffMed{short}", integer(i["n_eff_mediane"]))
        M(f"NeffDecile{short}", integer(i["n_eff_p10"]))
        M(f"AretesCandMed{short}", integer(i["aretes_candidates_mediane"]))
        M(f"FilmsAncresMed{short}", integer(i["films_ancres_mediane"]))
        M(f"ProbaMed{short}", num(i["proba_mediane"], 2))
        M(f"ProbaSansCheminsMed{short}", num(i["proba_sans_chemins_mediane"], 2))
        M(f"SortieTopDix{short}", pct(i["sort_du_top10_sans_chemins"], 1))
        M(f"VraiesPositives{short}", pct(i["vraies_positives"]))
        for (explainer, k), r in s[s["model"] == model].set_index(["explainer", "k"]).iterrows():
            if explainer not in EXPL or k not in K_NAMES:
                continue
            tag = f"{EXPL[explainer]}{K_NAMES[k]}{short}"
            M(f"Nec{tag}", num(r["nec_share"]))
            M(f"Suf{tag}", num(r["suf_share"]))
            M(f"NecStricte{tag}", num(r["nec_share_strict"]))
            M(f"Bascule{tag}", pct(r["flip_plus"]))
            M(f"Maintien{tag}", pct(r["kept_only"]))
            M(f"Aretes{tag}", integer(r["n_edges"]))
            M(f"Couverture{tag}", pct(r["weight_coverage"], 1))
            if np.isfinite(r["stab_units_1"]):
                M(f"StabUn{tag}", num(r["stab_units_1"]))
                M(f"StabCinq{tag}", num(r["stab_units_5"]))
        cf = s[(s["model"] == model) & (s["explainer"] == "contrefactuel")].iloc[0]
        M(f"CfBascule{short}", pct(cf["cf_flipped"], 1))
        M(f"CfTaille{short}", num(cf["n_edges"], 1))
        M(f"CfAppels{short}", integer(cf["cost_calls"]))
        M(f"CfSecondes{short}", num(cf["cost_ms"] / 1000, 1))
        occ = s[(s["model"] == model) & (s["explainer"] == "occlusion") & (s["k"] == 3)].iloc[0]
        M(f"OcclusionAppels{short}", integer(occ["cost_calls"]))
        M(f"OcclusionSecondes{short}", num(occ["cost_ms"] / 1000, 1))

    # Affirmations qualitatives de la section 7, vérifiées à chaque régénération.
    sx = s.set_index(["model", "explainer", "k"])
    for model in ("chemins", "fastrp"):
        claim(sx.loc[(model, "voisins", 3), "kept_only"] == 0,
              f"des voisins maintiennent parfois la décision ({model}) : revoir le constat 3 de la section 7")
        claim(sx.loc[(model, "voisins", 3), "nec_share"] > sx.loc[(model, "chemins_topk", 3), "nec_share"],
              f"trois voisins ne sont plus plus nécessaires que trois chemins ({model}) : constat 3, section 7")
    claim(sx.loc[("chemins", "faisceaux", 1), "nec_share"] > sx.loc[("chemins", "chemins_topk", 20), "nec_share"],
          "transparent : un faisceau n'est plus plus nécessaire que vingt chemins (section 7, fidélité et taille)")
    claim(sx.loc[("fastrp", "faisceaux", 1), "nec_share"] <= sx.loc[("fastrp", "chemins_topk", 20), "nec_share"]
          < sx.loc[("fastrp", "faisceaux", 2), "nec_share"],
          "boîte noire : ce ne sont plus deux faisceaux qui dépassent vingt chemins (section 7, fidélité et taille)")
    claim(abs(sx.loc[("chemins", "exact", 3), "nec_share"] - sx.loc[("chemins", "chemins_topk", 3), "nec_share"]) < 0.03,
          "transparent : les chemins exacts s'écartent des trois meilleurs chemins (constat 1, section 7)")

    n_cf = int(s[(s["model"] == "chemins") & (s["explainer"] == "contrefactuel")]["n"].iloc[0])
    table("movielens", "lrrrrrrrrrr", MAIN_HEADER,
          _main_block(s, "chemins") + [r"\midrule"] + _main_block(s, "fastrp"),
          f"Explications de {integer(n_inst)} recommandations par modèle (MovieLens, utilisateurs de test) ; le "
          f"contrefactuel glouton n'est calculé que pour la première recommandation de chaque utilisateur "
          f"({integer(n_cf)} prédictions). "
          + MAIN_CAPTION, "tab:movielens", size=r"\footnotesize", tabcolsep="4pt")
    table("movielens_het", "lrrrrrrrrrr", MAIN_HEADER, _main_block(s, "fastrp_het"),
          "Mêmes mesures que le tableau~\\ref{tab:movielens} pour la boîte noire hétérogène.",
          "tab:movielens-het", size=r"\footnotesize", tabcolsep="4pt")

    lines = [("Prédictions expliquées", "instances", integer), ("dont vraies positives", "vraies_positives", pct),
             ("Chemins entre $u$ et $m$ : médiane", "chemins_mediane", integer),
             (r"\quad 9\textsuperscript{e} décile", "chemins_p90", integer),
             (r"$\Neff$ : médiane", "n_eff_mediane", integer),
             (r"\quad 1\textsuperscript{er} décile", "n_eff_p10", integer),
             (r"Arêtes de $\C(u,m)$ : médiane", "aretes_candidates_mediane", integer),
             ("Films d'ancrage $m_1$ : médiane", "films_ancres_mediane", integer),
             ("Probabilité prédite : médiane", "proba_mediane", num),
             (r"Probabilité sans les chemins, sur $\G \setminus \C$ : médiane", "proba_sans_chemins_mediane", num),
             ("Sortie du top 10 sans les chemins", "sort_du_top10_sans_chemins", lambda v: pct(v, 1))]
    rows = [[label] + [fmt(inst.loc[m, col]) for m in MODELS] for label, col, fmt in lines]
    table("instances", "lrrr", [" & Transparent & FastRP & FastRP hétérogène \\\\"], rows,
          "Portrait des prédictions expliquées : les trois premières recommandations de chaque utilisateur de test.",
          "tab:instances")

    rb = read("tables/movielens_fidelite_robuste.csv")
    names = {"aleatoire": "Chemins aléatoires (3)", "chemins_topk": "Top-3 chemins",
             "voisins": "Voisins de l'utilisateur (3)", "voisins_film": "Voisins du film (3)",
             "faisceaux": "Faisceaux (3)", "meta_chemins": "Méta-chemin (1)"}
    rows = []
    for model in ("chemins", "fastrp"):
        if rows:
            rows.append(r"\midrule")
        rows.append(rf"\multicolumn{{7}}{{l}}{{\emph{{{MODEL_TITLES[model]}}}}} \\")
        for explainer, label in names.items():
            r = rb[(rb["model"] == model) & (rb["explainer"] == explainer)].iloc[0]
            rows.append([label] + [num(r[c], 3) for c in ("fid_plus", "rfid_plus_50", "rfid_plus_10", "fid_minus",
                                                        "rfid_minus_50", "rfid_minus_90")])
            if explainer in ("aleatoire", "chemins_topk", "faisceaux"):
                tag = f"{EXPL[explainer]}{MODELS[model]}"
                M(f"FidPlus{tag}", num(r["fid_plus"], 3))
                M(f"RfidPlus{tag}", num(r["rfid_plus_10"], 3))
                M(f"FidMoins{tag}", num(r["fid_minus"], 2))
                M(f"RfidMoinsMoitie{tag}", num(r["rfid_minus_50"], 2))
                M(f"RfidMoins{tag}", num(r["rfid_minus_90"], 3))
    n_robust = int(rb["n"].max())
    M("NbInstancesRobuste", integer(n_robust))
    rt = rb.set_index(["model", "explainer"])
    gap = lambda col, model: rt.loc[(model, "aleatoire"), col] - rt.loc[(model, "chemins_topk"), col]
    claim(gap("fid_minus", "chemins") > 0.3 and abs(gap("rfid_minus_90", "chemins")) < 0.2 * gap("fid_minus", "chemins"),
          "fidélité robuste : l'avantage des meilleurs chemins en suffisance ne se réduit plus fortement "
          "(section 7 et introduction)")
    claim(rt.loc[("chemins", "chemins_topk"), "rfid_plus_10"] > rt.loc[("chemins", "aleatoire"), "rfid_plus_10"],
          "fidélité robuste : les meilleurs chemins ne dépassent plus le hasard en nécessité robuste (section 7)")
    claim(abs(gap("fid_minus", "fastrp")) < 0.02 and abs(gap("rfid_minus_90", "fastrp")) < 0.005,
          "boîte noire : top-k et hasard ne sont plus indiscernables en fidélité (section 7)")
    table("robuste", "lrrrrrr",
          [r" & \multicolumn{3}{c}{$\fidp$ (retrait)} & \multicolumn{3}{c}{$\fidm$ (conservation)} \\",
           r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}",
           r"Stratégie & $\alpha_1 = 1$ & $\alpha_1 = 0{,}5$ & $\alpha_1 = 0{,}1$ & $\alpha_2 = 0$ & $\alpha_2 = 0{,}5$ & $\alpha_2 = 0{,}9$ \\"],
          rows, r"Fidélité classique ($\alpha_1 = 1$, $\alpha_2 = 0$) et fidélité robuste, en probabilité. Toutes "
                f"les colonnes portent sur les mêmes {integer(n_robust)} prédictions par modèle : la première "
                r"recommandation de chaque utilisateur de test (20 tirages par mesure robuste). Un $\fidp$ élevé "
                r"et un $\fidm$ faible sont souhaitables.", "tab:robuste")

    # Sensibilité des parts à leur bornage (annexe) : moyenne bornée, moyenne brute, médiane.
    sens = read("tables/movielens_parts_brutes.csv").set_index(["model", "explainer", "mesure"])
    rows = []
    for model in ("chemins", "fastrp"):
        if rows:
            rows.append(r"\midrule")
        rows.append(rf"\multicolumn{{11}}{{l}}{{\emph{{{MODEL_TITLES[model]}}}}} \\")
        for explainer, label in (("aleatoire", "Chemins aléatoires (3)"), ("chemins_topk", "Top-3 chemins"),
                                 ("voisins", "Voisins de l'utilisateur (3)"), ("faisceaux", "Faisceaux (3)"),
                                 ("meta_chemins", "Méta-chemin (1)")):
            cells = [label]
            for measure, short in (("necessite", "Nec"), ("suffisance", "Suf")):
                r = sens.loc[(model, explainer, measure)]
                cells += [num(r["moyenne_bornee"]), num(r["moyenne_brute"]), num(r["mediane"]),
                          f"{num(r['q25'])} -- {num(r['q75'])}", pct(r["part_bornee"], 1)]
                tag = f"{short}{EXPL[explainer]}{MODELS[model]}"
                M(f"Brute{tag}", num(r["moyenne_brute"]))
                M(f"Mediane{tag}", num(r["mediane"]))
                M(f"PartBornee{tag}", pct(r["part_bornee"], 1 if r["part_bornee"] < 0.1 else 0))
                M(f"Max{tag}", num(r["maximum"], 1))
            rows.append(cells)
    table("parts_brutes", "l rrrcr rrrcr",
          [r" & \multicolumn{5}{c}{Nécessité} & \multicolumn{5}{c}{Suffisance} \\",
           r"\cmidrule(lr){2-6}\cmidrule(lr){7-11}",
           r"Stratégie & bornée & brute & médiane & quartiles & hors bornes & bornée & brute & médiane & quartiles & hors bornes \\"],
          rows, r"Sensibilité des parts d'effet à leur bornage. « Bornée » : moyenne des parts ramenées dans "
                r"$[-1 ; 2]$, celle des autres tableaux ; « brute » : moyenne sans bornage ; « hors bornes » : "
                r"proportion des prédictions dont la part sort de l'intervalle.", "tab:parts-brutes",
          size=r"\footnotesize", tabcolsep="4pt")

    ci = read("tables/movielens_intervalles_confiance.csv")
    rows = []
    for explainer, k, label in MAIN_ROWS[:-1]:
        cells = [label]
        for model in ("chemins", "fastrp"):
            for metric in ("nec_share", "suf_share"):
                r = ci[(ci["model"] == model) & (ci["explainer"] == explainer) & (ci["k"] == k) & (ci["metrique"] == metric)]
                cells.append("--" if r.empty else f"{num(r.iloc[0]['valeur'])} [{num(r.iloc[0]['ic_bas'])} ; {num(r.iloc[0]['ic_haut'])}]")
        rows.append(cells)
    table("intervalles", "lcccc",
          [r" & \multicolumn{2}{c}{Transparent} & \multicolumn{2}{c}{Boîte noire FastRP} \\",
           r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}", r"Stratégie & Nécessité & Suffisance & Nécessité & Suffisance \\"],
          rows, r"Moyennes et intervalles de confiance à 95~\% (rééchantillonnage des utilisateurs, 500 tirages).",
          "tab:intervalles", size=r"\footnotesize")
    for model, short in (("chemins", "Transparent"), ("fastrp", "Fastrp")):
        for explainer in ("aleatoire", "chemins_topk"):
            r = ci[(ci["model"] == model) & (ci["explainer"] == explainer) & (ci["k"] == 3) & (ci["metrique"] == "nec_share")].iloc[0]
            M(f"IcNec{EXPL[explainer]}Trois{short}", f"[{num(r['ic_bas'])} ; {num(r['ic_haut'])}]")
    cn = ci[(ci["k"] == 3) & (ci["metrique"] == "nec_share")].set_index(["model", "explainer"])
    claim(cn.loc[("fastrp", "chemins_topk"), "ic_bas"] <= cn.loc[("fastrp", "aleatoire"), "ic_haut"]
          and cn.loc[("fastrp", "aleatoire"), "ic_bas"] <= cn.loc[("fastrp", "chemins_topk"), "ic_haut"],
          "boîte noire : les intervalles de confiance du top-3 et du hasard ne se recouvrent plus : revoir le "
          "constat 2 de la section 7, le résumé, l'introduction et la discussion")

    rows_all, _ = analysis.load_explanations()
    M("NbExplicationsTest", integer(len(rows_all)))
    # Le méta-chemin de plus grand poids est-il le méta-chemin collaboratif ? Lui seul ne contient
    # que des relations LIKES (un seul type de relation dans l'explication).
    meta1 = rows_all[(rows_all["explainer"] == "meta_chemins") & (rows_all["k"] == 1)]
    for model, short in MODELS.items():
        g = meta1[meta1["model"] == model]
        M(f"PartMetaPrincipalCf{short}", pct((g["n_rel_types"] == 1).mean()))
    # Les deux critères de réussite (parts, décision) ne s'impliquent pas l'un l'autre.
    for model, short in (("chemins", "Transparent"), ("fastrp", "Fastrp")):
        g = rows_all[rows_all["model"] == model]
        b = g[(g["explainer"] == "faisceaux") & (g["k"] == 3)]
        flipped = b[b["flip_plus"] == 1]
        M(f"PartBasculesSousMoitieFaisceaux{short}", pct((flipped["nec_share"] < 0.5).mean()))
        M(f"MedianeNecBasculesFaisceaux{short}", num(flipped["nec_share"].median()))
        M(f"PartNecSansBasculeFaisceaux{short}", pct(((b["nec_share"] >= 0.5) & (b["flip_plus"] == 0)).mean(), 1))
        p = g[(g["explainer"] == "chemins_topk") & (g["k"] == 3)]
        M(f"PartSufMoitieTop{short}", pct((p["suf_share"] >= 0.5).mean()))
        M(f"PartSufSansMaintienTop{short}", pct(((p["suf_share"] >= 0.5) & (p["kept_only"] == 0)).mean()))
        M(f"PartNecMoitieTop{short}", pct((p["nec_share"] >= 0.5).mean()))
    top = rows_all[(rows_all["explainer"] == "chemins_topk") & (rows_all["k"] == 3)].copy()
    bins = pd.cut(top["n_eff"], [0, 30, 100, 300, 1000, np.inf], right=False,
                  labels=["TresFaible", "Faible", "Moyen", "Fort", "TresFort"])
    for (model, b), g in top.groupby(["model", bins], observed=True):
        M(f"NecTopNeff{b}{MODELS[model]}", num(g["nec_share"].mean()))
        M(f"SufTopNeff{b}{MODELS[model]}", num(g["suf_share"].mean()))
        M(f"NbInstNeff{b}{MODELS[model]}", integer(len(g)))
    summary = json.loads((RES / "resume.json").read_text(encoding="utf-8"))
    for model, v in summary["movielens"]["correlation_neff_necessite"].items():
        M(f"CorrNeffNec{MODELS[model]}", num(v, 2))


# ---------------------------------------------------------------------------
# Témoins des faisceaux, bascule stricte, films expliqués
# ---------------------------------------------------------------------------
CONTROL_ROWS = [("faisceaux", "Choisis", "choisis"), ("faisceaux_alea", "FaisceauxAlea", "au hasard"),
                ("chemins_alea_aretes", "CheminsAlea", "chemins au hasard, même nombre d'arêtes")]
CONTROL_COLS = [("nec_share", "Nec", num), ("flip_plus", "Bascule", pct), ("kept_only", "Maintien", pct),
                ("reussite", "Reussite", pct), ("flip_strict", "BasculeStricte", lambda v: pct(v, 1))]


def part_controls() -> None:
    from xaigraph import analysis

    t = read("tables/temoins_faisceaux.csv").set_index(["model", "k", "explainer"])
    rows = []
    for model in ("chemins", "fastrp"):
        if rows:
            rows.append(r"\midrule")
        rows.append(rf"\multicolumn{{7}}{{l}}{{\emph{{{MODEL_TITLES[model]}}}}} \\")
        for k in (1, 3):
            for name, tag, label in CONTROL_ROWS:
                r = t.loc[(model, k, name)]
                unit = "" if name == "chemins_alea_aretes" else f"{k} faisceau{'x' if k > 1 else ''} "
                if name == "faisceaux" and k == 1:
                    label = "choisi"
                cells = [(unit + label)[0].upper() + (unit + label)[1:], integer(r["n_edges"])]
                M(f"TemoinAretes{tag}{K_NAMES[k]}{MODELS[model]}", integer(r["n_edges"]))
                for col, short, fmt in CONTROL_COLS:
                    bare = lambda v: fmt(v).replace(r"~\%", "")
                    cells.append(f"{fmt(r[col])} [{bare(r[col + '_bas'])} ; {bare(r[col + '_haut'])}]")
                    M(f"Temoin{short}{tag}{K_NAMES[k]}{MODELS[model]}", fmt(r[col]))
                    if name != "faisceaux":
                        g = [r[f"ecart_{col}{end}"] for end in ("", "_bas", "_haut")]
                        M(f"TemoinEcart{short}{tag}{K_NAMES[k]}{MODELS[model]}",
                          f"{num(g[0], 2)} [{num(g[1], 2)} ; {num(g[2], 2)}]")
                rows.append(cells)
            if k == 1:
                rows.append(r"\addlinespace")
    table("temoins", "lrccccc",
          [r"Explication & Arêtes & Nécessité & Bascule & Maintien & Bascule et maintien & Bascule stricte \\"], rows,
          f"Les faisceaux contre le hasard, sur les {MACROS['NbInstances']} prédictions de test de chaque modèle : faisceaux "
          r"tirés au hasard, puis chemins tirés au hasard jusqu'à compter exactement autant d'arêtes que les faisceaux "
          r"choisis (cinq tirages par prédiction). Entre crochets : intervalle de confiance à 95~\%, par rééchantillonnage "
          r"des utilisateurs. Bascule stricte : on ne retire que les arêtes médianes, propres aux chemins cités.",
          "tab:temoins", size=r"\scriptsize", tabcolsep="3.5pt")
    claim((t["aretes_egales"].xs("chemins_alea_aretes", level="explainer") == 1).all(),
          "témoins : un tirage de chemins n'a pas le même nombre d'arêtes que les faisceaux (section 7)")
    three = lambda m, name: t.loc[(m, 3, name)]
    claim(three("fastrp", "chemins_alea_aretes")["ecart_nec_share_haut"] < 0,
          "témoins : pour la boîte noire, les chemins au hasard ne sont plus plus nécessaires que les faisceaux")
    claim(three("chemins", "chemins_alea_aretes")["ecart_nec_share_bas"] <= 0 <= three("chemins", "chemins_alea_aretes")["ecart_nec_share_haut"],
          "témoins : la nécessité des faisceaux diffère désormais de celle du hasard (transparent)")
    claim(three("fastrp", "chemins_alea_aretes")["ecart_flip_strict_bas"] <= 0 <= three("fastrp", "chemins_alea_aretes")["ecart_flip_strict_haut"],
          "témoins : la bascule stricte des faisceaux diffère désormais de celle du hasard (boîte noire)")
    for m in ("chemins", "fastrp"):
        for name in ("faisceaux_alea", "chemins_alea_aretes"):
            claim(three(m, name)["ecart_reussite_bas"] > 0.25 and three(m, name)["ecart_flip_plus_bas"] > 0,
                  f"témoins : les faisceaux ne dépassent plus nettement {name} ({m}) : section 7, README, page")

    strict = read("tables/regles_movielens_decision_stricte.csv").set_index(["model", "rule"])
    for m, short in MODELS.items():
        for rule, tag in (("adaptative (hybride)", "AdaptHybride"), ("fixe : 1 méta-chemins", "UnMeta"), ("oracle", "Oracle")):
            r = strict.loc[(m, rule)]
            M(f"RegleStricteReussite{tag}{short}", pct(r["reussite"], 1))
            M(f"RegleStricteAretes{tag}{short}", integer(r["aretes"]))
        M(f"RegleStrictePartMetaAdaptHybride{short}", pct(strict.loc[(m, "adaptative (hybride)"), "part_méta-chemins"]))

    summary = json.loads((RES / "resume.json").read_text(encoding="utf-8"))
    for m, v in summary["films_expliques"].items():
        M(f"NbFilmsExpliques{MODELS[m]}", integer(v["films"]))
        M(f"PartCinqFilms{MODELS[m]}", pct(v["part_cinq_premiers"]))

    # Dernier échelon de l'échelle : s'il réussit toujours, la réussite de la règle est acquise d'avance.
    rows_all, _ = analysis.load_explanations()
    two = rows_all[(rows_all["explainer"] == "meta_chemins") & (rows_all["k"] == 2) & (rows_all["model"] == "chemins")]
    ok = (two["flip_plus"] == 1) & (two["kept_only"] == 1)
    M("ReussiteDeuxMetaTransparent", pct(ok.mean()))
    claim(ok.all(), "deux méta-chemins ne réussissent plus toujours (transparent) : section 9, « attendu par construction »")


# ---------------------------------------------------------------------------
# Étape 7 : structure du graphe
# ---------------------------------------------------------------------------
FAMILIES = {"densite": ("Densite", "Densité : degré moyen des utilisateurs"),
            "communautes": ("Communautes", "Mélange : part d'arêtes tirées sans égard à la communauté"),
            "bruit": ("Bruit", "Bruit : arêtes aléatoires ajoutées, par arête vraie"),
            "hubs": ("Hubs", "Hétérogénéité des degrés : exposant de popularité"),
            "taille": ("Taille", "Taille : nombre d'utilisateurs, à degré moyen constant")}
VARIANTS = [("densite", 1.0, "Base", "MovieLens (référence)"),
            ("densite", 0.75, "DensiteTroisQuarts", r"75~\% des \texttt{LIKES} conservés"),
            ("densite", 0.5, "DensiteMoitie", r"50~\% des \texttt{LIKES} conservés"),
            ("densite", 0.25, "DensiteQuart", r"25~\% des \texttt{LIKES} conservés"),
            ("bruit", 0.25, "BruitQuart", r"+25~\% de \texttt{LIKES} aléatoires"),
            ("bruit", 0.5, "BruitMoitie", r"+50~\% de \texttt{LIKES} aléatoires"),
            ("bruit", 1.0, "BruitEgal", r"+100~\% de \texttt{LIKES} aléatoires")]


def part_structure() -> None:
    from xaigraph import structure as S

    summary = json.loads((RES / "resume.json").read_text(encoding="utf-8"))
    st = summary["structure_synthetique"]
    M("NbGraphesSynth", integer(st["graphes"]))
    M("NbConfigsSynth", integer(st["configurations"]))
    M("NbInstancesSynth", integer(st["instances"]))
    for model, fit in st["loi_puissance_necessite"].items():
        M(f"LoiExposant{MODELS[model]}", num(fit["b"], 2))
        M(f"LoiRdeux{MODELS[model]}", num(fit["r2"], 2))
    for model, fit in st["loi_puissance_necessite_densite"].items():
        M(f"LoiExposantDensite{MODELS[model]}", num(fit["b"], 2))
        M(f"LoiRdeuxDensite{MODELS[model]}", num(fit["r2"], 2))

    t = read("tables/structure_synthetique.csv").set_index(["family", "value", "model", "explainer"])
    red = read("tables/structure_synthetique_redondance.csv").set_index(["family", "value", "model"])
    neff = red["n_eff"]
    auc = read("tables/structure_synthetique_auc.csv").set_index(["family", "value"])

    # Prédictions dont l'effet total des chemins n'est pas positif : parts d'effet non définies.
    non_positive = lambda df: df[(df["explained"] == 1) & ((df["logit"] - df["logit_noC"]) <= 1e-9)]
    si = S.distinct(pd.read_parquet(RES / "structure" / "synth_instances.parquet"))
    mi = pd.read_parquet(RES / "structure" / "ml_instances.parquet")
    M("NbInstancesSynthFastrp", integer(((si["model"] == "fastrp") & (si["explained"] == 1)).sum()))
    M("NbEffetNonPositifSynth", integer(len(non_positive(si))))
    M("NbEffetNonPositifVariantes", integer(len(non_positive(mi))))
    main = [pd.read_csv(RES / "movielens" / f"instances_{m}_{split}.csv") for m in MODELS for split in ("test", "valid")]
    main += [pd.read_csv(RES / sub / "instances.csv") for sub in ("portee", "graines")]
    claim(all(len(non_positive(df)) == 0 for df in main),
          "MovieLens : des prédictions ont un effet total des chemins négatif ou nul : revoir la section 6")
    claim(all((non_positive(df)["model"] == "fastrp").all() for df in (si, mi)),
          "des prédictions du modèle transparent ont un effet total des chemins négatif ou nul : section 6")
    claim(set(non_positive(mi)["value"]) <= {0.25} and set(non_positive(mi)["family"]) <= {"densite"},
          "MovieLens modifié : l'effet total négatif n'est plus limité à la variante à 25 % (section 6)")

    # Configurations distinctes (la configuration de base figure dans chaque famille).
    seen, pairs = set(), []
    for family, (param, values) in S.FAMILIES.items():
        for v in values:
            params = {**S.BASE, param: v}
            if param == "n_users":
                params["n_items"] = int(1.5 * v)
            if S.config_id(params) not in seen and (family, v) in auc.index:
                seen.add(S.config_id(params))
                pairs.append((family, v))
    assert len(pairs) == st["configurations"], "configurations synthétiques : décompte incohérent"
    for model, ms in (("chemins", "Transparent"), ("fastrp", "Fastrp")):
        above = sum(t.loc[(f, v, model, "aleatoire"), "nec_share"] >= t.loc[(f, v, model, "chemins_topk"), "nec_share"]
                    for f, v in pairs)
        M(f"SynthNbAleaSup{ms}", integer(above))
    rows = []
    for family, (short, title) in FAMILIES.items():
        values = sorted({v for f, v in auc.index if f == family})
        if rows:
            rows.append(r"\addlinespace")
        rows.append(rf"\multicolumn{{14}}{{l}}{{\emph{{{title}}}}} \\")
        for v in values:
            cells = [f"{v:g}".replace(".", "{,}"), integer(neff[family, v, "chemins"])]
            cells += [num(auc.loc[(family, v), c], 2) for c in ("chemins", "fastrp", "popularite")]
            for model in ("chemins", "fastrp"):
                cells += [num(t.loc[(family, v, model, "aleatoire"), "nec_share"]),
                          num(t.loc[(family, v, model, "chemins_topk"), "nec_share"]),
                          num(t.loc[(family, v, model, "chemins_topk"), "suf_share"]),
                          num(t.loc[(family, v, model, "faisceaux"), "nec_share"])]
            cells.append(num(t.loc[(family, v, "fastrp", "faisceaux"), "suf_share"]))
            rows.append(cells)
        for pos, v in (("Min", values[0]), ("Max", values[-1])):
            for model, ms in (("chemins", "Transparent"), ("fastrp", "Fastrp")):
                M(f"SynthNeff{short}{pos}{ms}", integer(neff[family, v, model]))
                M(f"SynthDegFilm{short}{pos}{ms}", integer(red.loc[(family, v, model), "deg_m"]))
                M(f"SynthAuc{short}{pos}{ms}", num(auc.loc[(family, v), model], 2))
                for explainer in ("aleatoire", "chemins_topk", "faisceaux", "meta_chemins", "voisins"):
                    r = t.loc[(family, v, model, explainer)]
                    M(f"SynthNec{EXPL[explainer]}{short}{pos}{ms}", num(r["nec_share"]))
                    M(f"SynthSuf{EXPL[explainer]}{short}{pos}{ms}", num(r["suf_share"]))
            M(f"SynthAuc{short}{pos}Popularite", num(auc.loc[(family, v), "popularite"], 2))
    table("synthetique", "lr rrr rrrr rrrrr",
          [r" & & \multicolumn{3}{c}{AUC} & \multicolumn{4}{c}{Transparent} & \multicolumn{5}{c}{Boîte noire FastRP} \\",
           r"\cmidrule(lr){3-5}\cmidrule(lr){6-9}\cmidrule(lr){10-14}",
           r"Valeur & $\Neff$ & T & B & Pop. & Néc. aléa. & Néc. top-3 & Suf. top-3 & Néc. faisc. "
           r"& Néc. aléa. & Néc. top-3 & Suf. top-3 & Néc. faisc. & Suf. faisc. \\"],
          rows, f"Graphes synthétiques ({MACROS['NbGraphesSynth']} graphes : {MACROS['NbConfigsSynth']} "
                r"configurations, trois graines chacune ; la configuration de base est répétée dans chaque "
                r"famille) : redondance médiane, qualité des prédicteurs (T : transparent, B : boîte noire, Pop. : "
                r"popularité) et parts de l'effet pour trois chemins aléatoires, les trois meilleurs chemins et "
                r"trois faisceaux.", "tab:synthetique", size=r"\scriptsize", tabcolsep="3.5pt")

    # Affirmations de la section 8 sur les graphes synthétiques, vérifiées à chaque régénération.
    ends = {fam: (min(v for f, v in auc.index if f == fam), max(v for f, v in auc.index if f == fam)) for fam in FAMILIES}
    val = lambda fam, pos, model, explainer, col: t.loc[(fam, ends[fam][pos], model, explainer), col]
    auc_at = lambda fam, pos, col: auc.loc[(fam, ends[fam][pos]), col]
    for model in ("chemins", "fastrp"):
        claim(val("densite", 0, model, "chemins_topk", "nec_share") > 3 * val("densite", 1, model, "chemins_topk", "nec_share"),
              f"densité : la nécessité de trois chemins ne s'effondre plus ({model}) : section 8")
        claim(auc_at("densite", 1, model) > auc_at("densite", 0, model),
              f"densité : l'AUC n'augmente plus avec la densité ({model}) : sections 8 et 10")
        claim(val("taille", 0, model, "faisceaux", "nec_share") - val("taille", 1, model, "faisceaux", "nec_share") > 0.15,
              f"taille : la nécessité des faisceaux ne baisse plus ({model}) : section 8")
        claim(abs(auc_at("communautes", 1, model) - auc_at("communautes", 1, "popularite")) < 0.03,
              f"sans communautés, l'AUC n'est plus au niveau de la popularité ({model}) : section 8")
    claim(abs(val("densite", 0, "chemins", "faisceaux", "nec_share") - val("densite", 1, "chemins", "faisceaux", "nec_share")) < 0.15
          and val("densite", 0, "fastrp", "faisceaux", "nec_share") - val("densite", 1, "fastrp", "faisceaux", "nec_share") > 0.2,
          "densité : les faisceaux ne se comportent plus comme décrit (résistent / chutent) : section 8")
    claim(abs(val("communautes", 1, "fastrp", "chemins_topk", "suf_share")) < 0.1
          and val("communautes", 1, "fastrp", "faisceaux", "suf_share") < val("communautes", 0, "fastrp", "faisceaux", "suf_share") - 0.2,
          "sans communautés : la suffisance pour la boîte noire ne varie plus comme décrit : section 8")
    claim(val("communautes", 0, "chemins", "faisceaux", "nec_share") - val("communautes", 1, "chemins", "faisceaux", "nec_share") > 0.2
          and red.loc[("communautes", ends["communautes"][1], "chemins"), "deg_m"]
          > 2 * red.loc[("communautes", ends["communautes"][0], "chemins"), "deg_m"],
          "sans communautés : faisceaux ou popularité des films recommandés (modèle transparent) : section 8")
    claim(val("bruit", 0, "chemins", "chemins_topk", "suf_share") - val("bruit", 1, "chemins", "chemins_topk", "suf_share") > 0.15
          and auc_at("bruit", 1, "fastrp") < auc_at("bruit", 0, "fastrp") - 0.03
          and neff["bruit", ends["bruit"][1], "chemins"] > neff["bruit", ends["bruit"][0], "chemins"],
          "bruit synthétique : suffisance, AUC ou redondance ne varient plus comme décrit : section 8")
    claim(val("hubs", 1, "chemins", "chemins_topk", "suf_share") - val("hubs", 0, "chemins", "chemins_topk", "suf_share") > 0.2
          and val("hubs", 0, "chemins", "aleatoire", "nec_share") > 2 * val("hubs", 1, "chemins", "aleatoire", "nec_share"),
          "degrés hétérogènes : suffisance ou nécessité ne varient plus comme décrit : section 8")
    anchors = [red.loc[("taille", v, "chemins"), "n_anchors"] for f, v in auc.index if f == "taille"]
    claim(max(anchors) - min(anchors) <= 1.5 and red.loc[("taille", ends["taille"][1], "chemins"), "deg_m"]
          > 2 * red.loc[("taille", ends["taille"][0], "chemins"), "deg_m"],
          "taille : films d'ancrage ou popularité du film recommandé ne varient plus comme décrit : section 8")

    ml = read("tables/structure_movielens.csv").set_index(["family", "value", "model", "explainer"])
    q = read("tables/structure_movielens_qualite.csv").set_index(["family", "value", "predicteur"])
    rows = []
    for family, value, short, label in VARIANTS:
        if short == "BruitQuart":
            rows.append(r"\addlinespace")
        cells = [label, integer(q.loc[(family, value, "chemins"), "edges"]),
                 integer(ml.loc[(family, value, "chemins", "chemins_topk"), "n_eff_graph"]),
                 num(q.loc[(family, value, "chemins"), "auc_global"], 3),
                 num(q.loc[(family, value, "fastrp"), "auc_global"], 3)]
        for model, ms in (("chemins", "Transparent"), ("fastrp", "Fastrp")):
            cells += [num(ml.loc[(family, value, model, e), c]) for e, c in
                      (("aleatoire", "nec_share"), ("chemins_topk", "nec_share"), ("chemins_topk", "suf_share"),
                       ("faisceaux", "nec_share"))]
            M(f"MlAuc{short}{ms}", num(q.loc[(family, value, model), "auc_global"], 3))
            M(f"MlNeff{short}{ms}", integer(ml.loc[(family, value, model, "chemins_topk"), "n_eff_graph"]))
            for explainer in ("aleatoire", "chemins_topk", "faisceaux", "meta_chemins"):
                r = ml.loc[(family, value, model, explainer)]
                M(f"MlNec{EXPL[explainer]}{short}{ms}", num(r["nec_share"]))
                M(f"MlSuf{EXPL[explainer]}{short}{ms}", num(r["suf_share"]))
        rows.append(cells)
    table("variantes", "lrr rr rrrr rrrr",
          [r" & & & \multicolumn{2}{c}{AUC} & \multicolumn{4}{c}{Transparent} & \multicolumn{4}{c}{Boîte noire FastRP} \\",
           r"\cmidrule(lr){4-5}\cmidrule(lr){6-9}\cmidrule(lr){10-13}",
           r"Variante & \texttt{LIKES} & $\Neff$ & T & B & Néc. aléa. & Néc. top-3 & Suf. top-3 & Néc. faisc. "
           r"& Néc. aléa. & Néc. top-3 & Suf. top-3 & Néc. faisc. \\"],
          rows, r"MovieLens modifié : sous-échantillonnage ou ajout aléatoire de relations \texttt{LIKES}, modèles "
                r"réentraînés sur chaque variante (deux premières recommandations de chaque utilisateur de test). "
                r"$\Neff$ : médiane pour le modèle transparent.", "tab:variantes", size=r"\scriptsize", tabcolsep="3.5pt")
    # Affirmations de la section 8 sur MovieLens modifié.
    top = lambda family, value, model: ml.loc[(family, value, model, "chemins_topk")]
    for model in ("chemins", "fastrp"):
        base = q.loc[("densite", 1.0, model), "auc_global"]
        claim(q.loc[("densite", 0.25, model), "auc_global"] < base and q.loc[("bruit", 1.0, model), "auc_global"] < base,
              f"MovieLens modifié : l'AUC ne baisse plus quand on retire des relations ou qu'on en ajoute "
              f"d'aléatoires ({model}) : section 8")
        claim(top("densite", 0.25, model)["nec_share"] > top("densite", 1.0, model)["nec_share"] + 0.1,
              f"MovieLens moins dense : la nécessité de trois chemins n'augmente plus ({model}) : section 8")
    claim(top("bruit", 1.0, "chemins")["nec_share"] > top("densite", 1.0, "chemins")["nec_share"] + 0.1
          and top("bruit", 1.0, "chemins")["n_eff_graph"] < 0.5 * top("densite", 1.0, "chemins")["n_eff_graph"],
          "MovieLens bruité : nécessité ou redondance du modèle transparent ne varient plus comme décrit : section 8")

    # MovieLens modifié, modèle transparent : redondance des films recommandés et origine de leur score.
    mi = pd.read_parquet(RES / "structure" / "ml_instances.parquet")
    mi = mi[mi["model"] == "chemins"]
    path_parts = ["part_CF", "part_GENRE", "part_ACTOR", "part_DIRECTOR", "part_PERSON_MIXED"]
    for family, value, short, _ in VARIANTS:
        g = mi[(mi["family"] == family) & (mi["value"] == value)]
        tot = g[path_parts].mean()
        M(f"MlPartContenu{short}Transparent", pct(1 - tot["part_CF"] / tot.sum()))
        M(f"MlPartPeuRedondant{short}Transparent", pct((g["n_eff"] < 30).mean()))
        M(f"MlDegFilm{short}Transparent", integer(g["deg_m"].median()))

    p = read("tables/bruit_purete.csv").set_index(["bruit", "explainer"])
    order = ["aleatoire", "chemins_topk", "voisins", "voisins_film", "faisceaux"]
    rows = []
    for level, short in ((0.25, "Quart"), (0.5, "Moitie"), (1.0, "Egal")):
        base = p.loc[(level, "aleatoire"), "taux_de_base"]
        M(f"PureteBase{short}", pct(base, 1))
        rows.append([rf"+{int(level * 100)}~\%", pct(base, 1)] + [pct(p.loc[(level, e), "cite_du_bruit"]) for e in order]
                    + [pct(p.loc[(level, e), "part_aretes_bruit"], 1) for e in order])
        for e in order:
            M(f"PureteCite{EXPL[e]}{short}", pct(p.loc[(level, e), "cite_du_bruit"]))
            M(f"PuretePart{EXPL[e]}{short}", pct(p.loc[(level, e), "part_aretes_bruit"], 1))
    table("bruit", "lr rrrrr rrrrr",
          [r" & & \multicolumn{5}{c}{Explications citant au moins une arête de bruit} & \multicolumn{5}{c}{Part d'arêtes de bruit dans l'explication} \\",
           r"\cmidrule(lr){3-7}\cmidrule(lr){8-12}",
           r"Bruit & Base & Aléa. & Top-3 & Voisins $u$ & Voisins $m$ & Faisc. & Aléa. & Top-3 & Voisins $u$ & Voisins $m$ & Faisc. \\"],
          rows, r"Les explications reposent-elles sur les relations aléatoires ajoutées à MovieLens ? Modèle "
                r"transparent réentraîné, explications de taille 3. Base : part d'arêtes de bruit dans l'espace "
                r"de recherche $\C(u,m)$.", "tab:bruit", size=r"\footnotesize", tabcolsep="4pt")


# ---------------------------------------------------------------------------
# Étape 8 : règles
# ---------------------------------------------------------------------------
RULES = [("fixe : 3 chemins", "TroisChemins", "Fixe : 3 chemins"), ("fixe : 7 chemins", "SeptChemins", "Fixe : 7 chemins"),
         ("fixe : 3 voisins", "TroisVoisins", "Fixe : 3 voisins"), ("fixe : 3 faisceaux", "TroisFaisceaux", "Fixe : 3 faisceaux"),
         ("fixe : 1 méta-chemins", "UnMeta", "Fixe : 1 méta-chemin"),
         ("adaptative (structure)", "AdaptStructure", "Adaptative, guidée par la structure"),
         ("adaptative (hybride)", "AdaptHybride", "Adaptative hybride"),
         ("adaptative (modèle)", "AdaptModele", "Adaptative, guidée par le modèle"),
         ("oracle", "Oracle", "Oracle (plus petit nombre d'unités)")]
CRITERIA = [("tau50", "Parts", "tau_0.5"), ("tau80", "PartsHaut", "tau_0.8"), ("decision", "Decision", "decision")]


def _rule_macros(t: pd.DataFrame, prefix: str, crit: str, models: dict) -> None:
    for (model, rule), r in t.set_index(["model", "rule"]).iterrows():
        short = next((s for name, s, _ in RULES if name == rule), None)
        if short is None or model not in models:
            continue
        tag = f"{short}{crit}{models[model]}"
        M(f"{prefix}Reussite{tag}", pct(r["reussite"], 1))
        M(f"{prefix}Unites{tag}", num(r["unites"], 1))
        M(f"{prefix}Aretes{tag}", integer(r["aretes"]))
        M(f"{prefix}Appels{tag}", integer(r["appels"]))
        for level, name in (("part_chemins", "PartChemins"), ("part_faisceaux", "PartFaisceaux"),
                            ("part_méta-chemins", "PartMeta")):
            M(f"{prefix}{name}{tag}", pct(r.get(level, 0.0)))


def part_rules() -> None:
    summary = json.loads((RES / "resume.json").read_text(encoding="utf-8"))
    # Rapports cités dans le texte, et affirmations qualitatives qui dépendent des résultats.
    d = read("tables/regles_movielens_decision.csv").set_index(["model", "rule"])
    for rule, tag in (("adaptative (modèle)", ""), ("adaptative (hybride)", "Hybride")):
        ratios = [d.loc[(m, "fixe : 1 méta-chemins"), "aretes"] / d.loc[(m, rule), "aretes"] for m in MODELS]
        M(f"RegleRatioMeta{tag}Min", num(min(ratios), 1))
        M(f"RegleRatioMeta{tag}Max", num(max(ratios), 1))
    for m in MODELS:
        hyb, mod = d.loc[(m, "adaptative (hybride)")], d.loc[(m, "adaptative (modèle)")]
        claim(hyb["reussite"] >= mod["reussite"] - 1e-9 and hyb["aretes"] <= 1.05 * mod["aretes"],
              f"règle hybride moins bonne que la règle guidée par le modèle ({m}) : revoir la section 9")
        claim(hyb["appels"] < 0.5 * mod["appels"],
              f"la règle hybride ne coûte plus moins de la moitié des appels ({m}) : revoir la section 9")
        claim(d.loc[(m, "fixe : 3 voisins"), "reussite"] == 0,
              f"trois voisins réussissent parfois ({m}) : revoir les sections 7, 9 et 10")
        claim(hyb["reussite"] == 1.0, f"la règle hybride ne réussit plus pour toutes les prédictions de test ({m}) : "
                                      "revoir le résumé, l'introduction, les sections 9 et 10 et le README")
        claim(abs(mod["reussite"] - d.loc[("chemins", "adaptative (modèle)"), "reussite"]) < 5e-4,
              f"réussite de la règle guidée par le modèle différente selon le prédicteur ({m}) : revoir la section 9")
    # Règle guidée par la structure : réussite selon le seuil de couverture (figure du seuil).
    sweep = read("tables/regle_seuil_couverture_decision.csv").set_index(["model", "tau_c"])
    for m, short in MODELS.items():
        M(f"RegleSeuilVingtReussite{short}", pct(sweep.loc[(m, 0.2), "reussite"]))
        chosen = summary["regles_movielens"]["decision"]["seuils_couverture"][m]
        claim(sweep.loc[(m, chosen), "reussite"] >= sweep.xs(m)["reussite"].max() - 0.015,
              f"le seuil de couverture réglé en validation ne se transpose plus au test ({m}) : section 9")
        claim(sweep.loc[(m, 0.2), "reussite"] < d.loc[(m, "adaptative (hybride)"), "reussite"] - 0.03 and chosen > 0.2,
              f"règle guidée par la structure : un seuil de 20 % suffit désormais ({m}) : revoir la section 9")
        claim(d.loc[(m, "adaptative (structure)"), "part_méta-chemins"] > 0.5,
              f"la règle guidée par la structure ne retient plus surtout un méta-chemin ({m}) : section 9")
    for suffix, crit, key in CRITERIA:
        t = read(f"tables/regles_movielens_{suffix}.csv")
        _rule_macros(t, "Regle", crit, MODELS)
        for model, v in summary["regles_movielens"][key]["seuils_couverture"].items():
            M(f"SeuilCouverture{crit}{MODELS[model]}", pct(v))
        for model, v in summary["regles_movielens"][key]["seuils_redondance"].items():
            M(f"SeuilRedondance{crit}{MODELS[model]}", integer(v))
        if suffix == "tau80":
            continue
        t = t.set_index(["model", "rule"])
        rows = []
        for rule, _, label in RULES:
            if rule == "adaptative (structure)":
                rows.append(r"\addlinespace")
            cells = [label]
            for model in MODELS:
                r = t.loc[(model, rule)]
                cells += [pct(r["reussite"], 1), num(r["unites"], 1), integer(r["aretes"]), integer(r["appels"])]
            rows.append(cells)
        what = (r"porte au moins la moitié de l'effet des chemins en nécessité et en suffisance ($\tau = 0{,}5$)"
                if suffix == "tau50" else
                "fait sortir le film du top 10 quand on la retire et l'y maintient quand on la garde seule")
        table(f"regles_{suffix}", "l rrrr rrrr rrrr",
              [r" & \multicolumn{4}{c}{Transparent} & \multicolumn{4}{c}{FastRP} & \multicolumn{4}{c}{FastRP hétérogène} \\",
               r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}\cmidrule(lr){10-13}",
               r"Règle & Réussite & Unités & Arêtes & Appels & Réussite & Unités & Arêtes & Appels & Réussite & Unités & Arêtes & Appels \\"],
              rows, f"Règles de construction sur MovieLens (test). Réussite : part des prédictions dont "
                    f"l'explication {what}, avec au plus sept unités. Unités, arêtes et appels au modèle : "
                    f"moyennes par prédiction.",
              "tab:regles-parts" if suffix == "tau50" else "tab:regles-decision", size=r"\scriptsize", tabcolsep="3.5pt")

    synth_models = {"chemins": "Transparent", "fastrp": "Fastrp"}
    tables = {}
    for suffix, crit, tag in (("", "Parts", "tau_0.5"), ("_decision", "Decision", "decision")):
        t = read(f"tables/regles_synthetique_global{suffix}.csv")
        _rule_macros(t, "RegleSynth", crit, synth_models)
        tables[crit] = t.set_index(["model", "rule"])
    M("RegleSynthReussiteHybrideMin", pct(min(tables["Decision"].loc[(m, "adaptative (hybride)"), "reussite"]
                                              for m in synth_models), 1))
    M("RegleSynthReussiteTroisVoisinsMax", pct(max(tables["Decision"].loc[(m, "fixe : 3 voisins"), "reussite"]
                                                   for m in synth_models), 1))
    sd = tables["Decision"]
    # Effectifs exacts des échecs (le tableau est enregistré avec six décimales).
    fails = {(m, rule): int(round(sd.loc[(m, rule), "instances"] * (1 - sd.loc[(m, rule), "reussite"])))
             for m in synth_models for rule in ("oracle", "adaptative (modèle)", "adaptative (hybride)")}
    for m, short in synth_models.items():
        M(f"RegleSynthEchecsOracleDecision{short}", integer(fails[(m, "oracle")]))
        claim(fails[(m, "adaptative (modèle)")] == fails[(m, "oracle")],
              f"graphes synthétiques : la règle guidée par le modèle n'échoue plus exactement comme l'oracle ({m})")
        claim(sd.loc[(m, "adaptative (structure)"), "reussite"] < sd.loc[(m, "adaptative (hybride)"), "reussite"],
              f"graphes synthétiques : la règle guidée par la structure n'est plus en retrait ({m}) : section 9")
    claim(fails[("chemins", "oracle")] == 0 and fails[("chemins", "adaptative (hybride)")] == 0,
          "graphes synthétiques : la règle hybride échoue parfois pour le modèle transparent : revoir la section 9")
    extra = fails[("fastrp", "adaptative (hybride)")] - fails[("fastrp", "oracle")]
    M("RegleSynthPhraseHybride",
      "La règle hybride échoue sur les mêmes prédictions." if extra == 0 else
      f"La règle hybride en manque {integer(extra)} de plus : seules des explications par chemins isolés, "
      "qu'elle n'essaie pas quand la prédiction est redondante, y réussissaient.")
    rows = []
    for rule, _, label in RULES:
        if rule == "adaptative (structure)":
            rows.append(r"\addlinespace")
        cells = [label]
        for crit in ("Parts", "Decision"):
            for model in synth_models:
                r = tables[crit].loc[(model, rule)]
                cells += [pct(r["reussite"], 1), num(r["unites"], 1)]
        rows.append(cells)
    table("regles_synthetique", "l rr rr rr rr",
          [r" & \multicolumn{4}{c}{Critère en parts ($\tau = 0{,}5$)} & \multicolumn{4}{c}{Critère décisionnel} \\",
           r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
           r" & \multicolumn{2}{c}{Transparent} & \multicolumn{2}{c}{FastRP} & \multicolumn{2}{c}{Transparent} & \multicolumn{2}{c}{FastRP} \\",
           r"Règle & Réussite & Unités & Réussite & Unités & Réussite & Unités & Réussite & Unités \\"],
          rows, f"Les mêmes règles sur les {MACROS['NbGraphesSynth']} graphes synthétiques "
                f"({MACROS['NbInstancesSynth']} prédictions), avec les seuils réglés sur MovieLens (ceux de la "
                f"boîte noire hétérogène pour FastRP, qui est la configuration utilisée sur ces graphes).",
          "tab:regles-synth", size=r"\footnotesize", tabcolsep="4pt")

    for suffix, crit in (("", "Parts"), ("_decision", "Decision")):
        lv = read(f"tables/regle_niveaux_neff{suffix}.csv").set_index(["model", "tranche"])
        if crit == "Decision":
            claim(lv.loc[("chemins", "< 30")].get("part_chemins", 0.0) == 1.0,
                  "modèle transparent : la règle ne retient plus toujours des chemins isolés quand N_eff < 30 (section 9)")
            claim(all(lv.loc[("fastrp", b)].get("part_chemins", 0.0) == 0 for b in ("30-100", "100-300", "300-1000", "> 1000")
                      if ("fastrp", b) in lv.index),
                  "boîte noire : des chemins isolés sont retenus au-delà de 30 chemins effectifs (section 9)")
        for model, ms in (("chemins", "Transparent"), ("fastrp", "Fastrp")):
            for label, short in (("< 30", "TresFaible"), ("30-100", "Faible"), ("100-300", "Moyen"),
                                 ("300-1000", "Fort"), ("> 1000", "TresFort")):
                if (model, label) in lv.index:
                    r = lv.loc[(model, label)]
                    M(f"NiveauChemins{short}{crit}{ms}", pct(r.get("part_chemins", 0.0)))
                    M(f"NiveauFaisceaux{short}{crit}{ms}", pct(r.get("part_faisceaux", 0.0)))
                    M(f"NiveauMeta{short}{crit}{ms}", pct(r.get("part_méta-chemins", 0.0)))


# ---------------------------------------------------------------------------
# Compléments, vérification, exemples
# ---------------------------------------------------------------------------
SCORES = [("rw", "", r"Poids du chemin $1/(d(m_1)\,d(x))$"), ("aa", "Aa", r"Adamic-Adar $1/(\log d(m_1) \log d(x))$"),
          ("inv_deg_film_aime", "InvDegFilm", r"$1/d(m_1)$ : film aimé peu connu"),
          ("inv_deg_intermediaire", "InvDegInter", r"$1/d(x)$ : intermédiaire peu connecté")]


def _walk_lengths(weights) -> str:
    """Longueurs (impaires : le graphe est biparti entre les films et le reste) des marches entre
    u et m que mesure, en première approximation, le produit de deux plongements FastRP."""
    used = [k + 1 for k, w in enumerate(weights) if w]
    lengths = sorted({a + b for a in used for b in used if (a + b) % 2 == 1})
    text = [str(n) for n in lengths]
    return text[0] if len(text) == 1 else ", ".join(text[:-1]) + " et " + text[-1]


def part_complements() -> None:
    imp = read("tables/importance_chemins.csv").set_index("model")
    rows = [["Prédictions analysées"] + [integer(imp.loc[m, "instances"]) for m in MODELS],
            ["Chemins par prédiction (médiane)"] + [integer(imp.loc[m, "n_paths"]) for m in MODELS], r"\midrule"]
    for key, _, label in SCORES:
        rows.append([label + r" : $\rho$"] + [num(imp.loc[m, f"spearman_{key}"]) for m in MODELS])
        rows.append([r"\quad précision parmi les 10 premiers"] + [pct(imp.loc[m, f"prec10_{key}"]) for m in MODELS])
    rows += [r"\midrule", ["Précision parmi les 10 premiers d'un classement au hasard"] + [pct(imp.loc[m, "prec10_hasard"]) for m in MODELS]]
    table("importance", "lrrr", [r"Classement des chemins & Transparent & FastRP & FastRP hétérogène \\"], rows,
          r"Le classement structurel des chemins reflète-t-il leur importance pour le modèle ? Importance d'un "
          r"chemin : baisse du logit quand on retire son arête médiane. $\rho$ : corrélation de Spearman (médiane "
          r"sur les prédictions) ; précision : part des dix chemins les plus importants retrouvés parmi les dix "
          r"premiers du classement. Première recommandation des utilisateurs de test ayant de 10 à 600 chemins.",
          "tab:importance")
    for model, short in MODELS.items():
        for key, name, _ in SCORES:
            M(f"Spearman{name}{short}", num(imp.loc[model, f"spearman_{key}"]))
            M(f"PrecDix{name}{short}", pct(imp.loc[model, f"prec10_{key}"]))
        M(f"PrecDixHasard{short}", pct(imp.loc[model, "prec10_hasard"]))
        M(f"NbInstImportance{short}", integer(imp.loc[model, "instances"]))

    from xaigraph.pipeline import REACH_VARIANTS

    q = read("tables/portee_qualite.csv").set_index("variante")
    t = read("tables/portee_modele.csv").set_index(["model", "explainer"])
    pi = read("tables/portee_importance_chemins.csv").set_index("model")
    choice = json.loads((RES / "predicteurs" / "choix.json").read_text(encoding="utf-8"))
    kept = tuple(choice["fastrp"]["iter_weights"])
    rows, short_reach = [], None
    for key, weights in REACH_VARIANTS.items():
        label = "$" + _weights(weights) + "$" + (", retenu" if tuple(weights) == kept else "")
        rows.append([label, _walk_lengths(weights), num(q.loc[key, "auc_global"], 3), pct(q.loc[key, "hit@10"]),
                     num(pi.loc[key, "spearman_rw"]), num(t.loc[(key, "aleatoire"), "nec_share"]),
                     num(t.loc[(key, "chemins_topk"), "nec_share"]), num(t.loc[(key, "aleatoire"), "suf_share"]),
                     num(t.loc[(key, "chemins_topk"), "suf_share"]), num(t.loc[(key, "faisceaux"), "nec_share"])])
        if tuple(weights) == (1.0, 1.0):
            short_reach = key
    table("portee", "llrrrrrrrr",
          [r" & & & & & \multicolumn{2}{c}{Nécessité} & \multicolumn{2}{c}{Suffisance} & \\",
           r"\cmidrule(lr){6-7}\cmidrule(lr){8-9}",
           r"Poids d'itération & Marches & AUC & Hit@10 & $\rho$ & aléa. & top-3 & aléa. & top-3 & Néc. faisc. \\"],
          rows, r"Portée de la boîte noire : FastRP réentraîné avec d'autres poids d'itération. Marches : "
                r"longueurs des marches entre $u$ et $m$ que mesure, en première approximation, le produit des "
                r"plongements. $\rho$ : corrélation de Spearman entre poids et importance des chemins. Nécessité "
                r"et suffisance de trois chemins (deux premières recommandations de chaque utilisateur de test).",
          "tab:portee", size=r"\footnotesize")
    M("SpearmanPorteeMin", num(pi["spearman_rw"].min()))
    M("SpearmanPorteeMax", num(pi["spearman_rw"].max()))
    M("MarchesBoiteNoire", _walk_lengths(kept))
    M("AucPorteeDeux", num(q.loc[short_reach, "auc_global"], 3))
    M("NecTopPorteeDeux", num(t.loc[(short_reach, "chemins_topk"), "nec_share"]))
    M("NecAleaPorteeDeux", num(t.loc[(short_reach, "aleatoire"), "nec_share"]))


SEED_ROWS = [
    ("auc_test", "AUC de test", lambda v: num(v, 3)),
    ("instances_communes", "Prédictions expliquées communes avec l'étude principale", pct),
    ("n_eff_mediane", r"$\Neff$ médian des prédictions expliquées", integer),
    None,
    ("aleatoire_3_nec_share", "Nécessité, 3 chemins aléatoires", num),
    ("chemins_topk_3_nec_share", "Nécessité, top-3 chemins", num),
    ("chemins_topk_3_suf_share", "Suffisance, top-3 chemins", num),
    ("chemins_topk_3_flip_plus", "Bascule, top-3 chemins", pct),
    ("chemins_topk_3_kept_only", "Maintien, top-3 chemins", pct),
    ("voisins_3_nec_share", "Nécessité, 3 voisins de l'utilisateur", num),
    None,
    ("faisceaux_1_flip_plus", "Bascule, 1 faisceau", pct),
    ("faisceaux_3_nec_share", "Nécessité, 3 faisceaux", num),
    ("faisceaux_3_suf_share", "Suffisance, 3 faisceaux", num),
    ("faisceaux_3_flip_plus", "Bascule, 3 faisceaux", pct),
    ("faisceaux_3_kept_only", "Maintien, 3 faisceaux", pct),
    None,
    ("meta_chemins_1_nec_share", "Nécessité, 1 méta-chemin", num),
    ("meta_chemins_1_flip_plus", "Bascule, 1 méta-chemin", pct),
    ("meta_chemins_1_kept_only", "Maintien, 1 méta-chemin", pct),
]
SEED_MACROS = {"auc_test": ("Auc", lambda v: num(v, 3)), "instances_communes": ("Communes", pct),
               "aleatoire_3_nec_share": ("NecAlea", num), "chemins_topk_3_nec_share": ("NecTop", num),
               "chemins_topk_3_suf_share": ("SufTop", num), "faisceaux_3_nec_share": ("NecFaisceaux", num),
               "faisceaux_3_flip_plus": ("BasculeFaisceaux", pct), "faisceaux_3_kept_only": ("MaintienFaisceaux", pct),
               "chemins_topk_3_flip_plus": ("BasculeTop", pct), "chemins_topk_3_kept_only": ("MaintienTop", pct),
               "beta_CF": ("BetaCf", num), "beta_DIRECTOR": ("BetaRealisateur", num),
               "beta_ACTOR": ("BetaActeur", num)}


def part_seeds() -> None:
    """Annexe : robustesse des constats principaux aux tirages aléatoires (graines)."""
    t = read("tables/sensibilite_graines.csv").set_index(["model", "mesure"])
    detail = read("tables/sensibilite_graines_detail.csv")
    n_seeds = int(detail["graine"].nunique())
    M("GrainesNb", integer(n_seeds))
    piv = detail[detail["model"] == "chemins"].pivot(index="graine", columns="mesure", values="valeur")
    claim(piv["chemins_topk_3_nec_share"].idxmin() == piv["beta_DIRECTOR"].idxmin()
          and piv["chemins_topk_3_nec_share"].idxmax() == piv["beta_DIRECTOR"].idxmax(),
          "graines : la nécessité des trois meilleurs chemins ne suit plus le coefficient des chemins par "
          "réalisateur (section 7, robustesse aux tirages)")
    models = (("chemins", "Transparent"), ("fastrp", "Fastrp"))
    rows = []
    for item in SEED_ROWS:
        if item is None:
            rows.append(r"\addlinespace")
            continue
        key, label, fmt = item
        cells = [label]
        for model, _ in models:
            r = t.loc[(model, key)]
            others = detail[(detail["model"] == model) & (detail["mesure"] == key)]
            if key == "instances_communes":       # la graine 0 est commune avec elle-même par définition
                others = others[others["graine"] != 0]
                cells += ["--", fmt(others["valeur"].mean()), f"{fmt(others['valeur'].min())} -- {fmt(others['valeur'].max())}"]
            else:
                cells += [fmt(r["graine_0"]), fmt(r["moyenne"]), f"{fmt(r['minimum'])} -- {fmt(r['maximum'])}"]
        rows.append(cells)
    for (model, key), r in t.iterrows():
        if key in SEED_MACROS and model in dict(models):
            name, fmt = SEED_MACROS[key]
            lo, hi = r["minimum"], r["maximum"]
            if key == "instances_communes":
                v = detail[(detail["model"] == model) & (detail["mesure"] == key) & (detail["graine"] != 0)]["valeur"]
                lo, hi = v.min(), v.max()
            M(f"Graines{name}Min{dict(models)[model]}", fmt(lo))
            M(f"Graines{name}Max{dict(models)[model]}", fmt(hi))
    table("graines", "l rrc rrc",
          [r" & \multicolumn{3}{c}{Transparent} & \multicolumn{3}{c}{Boîte noire FastRP} \\",
           r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}",
           r"Mesure & graine 0 & moyenne & étendue & graine 0 & moyenne & étendue \\"], rows,
          f"Robustesse aux tirages aléatoires : les deux prédicteurs sont réappris avec {integer(n_seeds)} "
          r"graines (tirage des exemples négatifs d'apprentissage ; projection aléatoire de FastRP), puis les "
          r"trois premières recommandations de chaque utilisateur de test sont expliquées. La graine 0 est "
          r"celle de l'étude principale. Étendue : plus petite et plus grande valeur entre graines. "
          f"Coefficients du modèle transparent selon la graine : chemins collaboratifs de "
          f"{MACROS['GrainesBetaCfMinTransparent']} à {MACROS['GrainesBetaCfMaxTransparent']}, par réalisateur de "
          f"{MACROS['GrainesBetaRealisateurMinTransparent']} à {MACROS['GrainesBetaRealisateurMaxTransparent']}, "
          f"par acteur de {MACROS['GrainesBetaActeurMinTransparent']} à {MACROS['GrainesBetaActeurMaxTransparent']}.",
          "tab:graines", size=r"\footnotesize", tabcolsep="4pt")


def part_verification() -> None:
    summary = json.loads((RES / "resume.json").read_text(encoding="utf-8"))
    c, g = summary["verification_cypher"], summary["verification_gds"]
    assert c["tout_identique"], "la vérification Cypher signale un écart"
    M("NbVerifCypher", integer(c["instances"]))
    exponent = int(np.floor(np.log10(c["ecart_max_logit"]))) if c["ecart_max_logit"] > 0 else 0
    M("EcartMaxCypher", "0" if c["ecart_max_logit"] == 0 else rf"\ensuremath{{10^{{{exponent + 1}}}}}")
    M("MsRecoCypher", integer(c["ms_recommandation"]))
    M("MsCheminsCypher", integer(c["ms_chemins"]))
    M("MsInterventionCypher", integer(c["ms_intervention"]))
    M("NbVerifGdsTrain", integer(g["fastrp"]["utilisateurs_train"]))
    M("NbVerifGdsTest", integer(g["fastrp"]["utilisateurs_test"]))
    M("NbPairesGds", integer(g["fastrp"]["paires_test"]))
    for key, short in (("fastrp", ""), ("fastrp_het", "Het")):
        M(f"CorrGds{short}", num(g[key]["correlation_cosinus_python_gds"], 2))
        M(f"AucGdsPython{short}", num(g[key]["auc_test_python"], 3))
        M(f"AucGdsGds{short}", num(g[key]["auc_test_gds"], 3))
        M(f"SecondesInstantaneGds{short}", num(g[key]["secondes_par_instantane_gds"], 2))
    M("AucprPipeline", num(g["fastrp"]["pipeline_gds_aucpr_test"], 2))


def part_examples() -> None:
    ex = json.loads((RES / "exemples.json").read_text(encoding="utf-8"))
    for key, short in (("exemple_explication_redondante", "ExRedondant"),
                       ("exemple_explication_peu_redondante", "ExSimple")):
        e = ex[key]
        M(f"{short}Film", rf"\emph{{{nice_title(e['film'])}}}")
        M(f"{short}Utilisateur", e["utilisateur"])
        M(f"{short}Chemins", integer(e["chemins"]))
        M(f"{short}Neff", num(e["n_eff"], 1 if e["n_eff"] < 10 else 0))
        M(f"{short}Ancre", rf"\emph{{{nice_title(e['meilleur_film_ancre'])}}}")
        M(f"{short}CheminsAncre", integer(e["chemins_du_meilleur_film"]))
        for label, name in (("top3_chemins", "Top"), ("un_faisceau", "Faisceau"), ("un_meta_chemin", "Meta")):
            M(f"{short}Nec{name}", num(e[label]["necessite"]))
            M(f"{short}Suf{name}", num(e[label]["suffisance"]))
            M(f"{short}Aretes{name}", integer(e[label]["aretes"]))
    red = ex["exemple_explication_redondante"]
    M("NbUtilisateursExemple", integer(red["cf_utilisateurs"]))
    M("NbFilmsExemple", integer(red["cf_films"]))

    inst = {m: pd.read_csv(RES / "movielens" / f"instances_{m}_test.csv") for m in MODELS}
    for model, short in MODELS.items():
        M(f"DegFilmMed{short}", integer(inst[model]["deg_m"].median()))
    M("NbInstancesCommunes", integer(len(inst["chemins"][["user", "movie"]].merge(inst["fastrp"][["user", "movie"]]))))
    t = inst["chemins"][["part_CF", "part_GENRE", "part_ACTOR", "part_DIRECTOR", "part_PERSON_MIXED"]].mean()
    M("PartCfTransparent", pct(t["part_CF"] / t.sum()))
    f = inst["fastrp"][["part_plongements", "part_popularite_film", "part_activite_utilisateur"]].mean()
    M("PartPopFastrp", pct(f["part_popularite_film"] / f.sum()))


def tex(text: str) -> str:
    """Échappe les caractères spéciaux de LaTeX dans un texte issu des données."""
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"),
                 ("_", r"\_"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}")):
        text = text.replace(a, b)
    return text


def nice_title(title: str) -> str:
    """« Matrix, The » -> « The Matrix » (les titres de MovieLens rejettent l'article à la fin)."""
    m = re.match(r"^(.*), (The|A|An|Le|La|Les)$", title)
    return tex(f"{m.group(2)} {m.group(1)}" if m else title)


def part_rule_neo4j() -> None:
    t = read("verification/regle_neo4j.csv")
    levels = {"chemins_topk": "chemins", "faisceaux": "faisceaux", "meta_chemins": "méta-chemins", "aucun": "--"}
    assert t["n_eff_identique"].all(), "N_eff diffère entre Cypher et Python"
    rows = [[str(r["userId"]), rf"\emph{{{nice_title(r['film'])}}}", num(r["n_eff"], 1), levels[r["niveau"]],
             integer(r["unites"]), integer(r["aretes"]), integer(r["tests"]), num(r["secondes"], 1)]
            for _, r in t.iterrows()]
    table("regle_neo4j", "rlrlrrrr",
          [r"Utilisateur & Film recommandé & $\Neff$ & Unité retenue & Unités & Arêtes & Tests & Durée (s) \\"], rows,
          r"La règle hybride vérifiée dans Neo4j pour la première recommandation de "
          f"{len(t)} utilisateurs de test répartis sur toute la gamme de redondance (modèle transparent, "
          r"critère décisionnel). Tests : explications candidates vérifiées par transactions annulées.",
          "tab:regle-neo4j", size=r"\footnotesize")
    M("RegleNeoNb", integer(len(t)))
    M("RegleNeoReussite", pct(t["reussite"].mean()))
    M("RegleNeoIdentique", pct(t["identique_en_memoire"].mean()))
    M("RegleNeoSecondesMed", num(t["secondes"].median(), 1))
    M("RegleNeoSecondesMax", num(t["secondes"].max(), 1))
    M("RegleNeoTestsMoy", num(t["tests"].mean(), 1))
    picks = sorted({0, len(t) // 4, len(t) - 1})
    lines = [r"\begin{itemize}"]
    for i in picks:
        r = t.iloc[i]
        parts = re.split(r"« (.*?) »", str(r["phrases"]))       # texte, titre, texte, titre, ...
        phrases = "".join(f"« {nice_title(p)} »" if j % 2 else tex(p) for j, p in enumerate(parts))
        lines.append(rf"  \item Utilisateur {r['userId']}, \emph{{{nice_title(r['film'])}}} "
                     rf"($\Neff = {num(r['n_eff'], 1)}$) : {phrases}.")
    lines.append(r"\end{itemize}")
    write("regle_neo4j_phrases", lines)


def part_colab() -> None:
    """Annexe : exécution du notebook sur Google Colab (profil réduit), comparée au protocole complet."""
    path = RES / "colab" / "resume_colab.json"
    if not path.exists():
        return
    c = json.loads(path.read_text(encoding="utf-8"))
    local = json.loads((RES / "resume.json").read_text(encoding="utf-8"))
    names = {"chemins": "transparent", "fastrp": "FastRP"}

    def k3(source, model, explainer, col):
        rows = source if isinstance(source, list) else source["movielens"]["synthese_k3"]
        r = [x for x in rows if x["model"] == model and x["explainer"] == explainer]
        return num(r[0][col]) if r else "--"

    def rule(table, model, name, col="reussite", fmt=lambda v: pct(v, 1)):
        r = [x for x in table if x["model"] == model and x["rule"] == name]
        return fmt(r[0][col]) if r else "--"

    def auc(source, key):
        v = [val for name, val in source.items() if key in name]
        return num(v[0]["auc_global"] if isinstance(v[0], dict) else v[0], 3) if v else "--"

    lt, ct = local["regles_movielens"]["decision"]["table"], c["regles_decision"]
    rows = [["Utilisateurs de test expliqués par modèle", MACROS["NbUtilisateursTest"], str(c["utilisateurs"])],
            ["Prédictions expliquées par modèle", integer(local["movielens"]["instances"]["chemins"]["instances"]),
             integer(c["instances"]["chemins"]["instances"])]]
    # Même graphe ? Empreinte des tables exportées de Neo4j, ordre des lignes compris.
    fp_local, fp_colab = local_fingerprint(), c.get("empreinte_export")
    phrase = ""
    if fp_colab:
        rows.append(["Empreinte des tables exportées de Neo4j", rf"\texttt{{{fp_local}}}", rf"\texttt{{{fp_colab}}}"])
        phrase = ("Les tables exportées de Neo4j y sont identiques à celles de l'exécution locale, ligne pour ligne "
                  "(même empreinte) : les deux exécutions partent exactement du même graphe."
                  if fp_local == fp_colab else
                  "Les tables exportées de Neo4j n'y ont pas la même empreinte que lors de l'exécution locale : "
                  "l'ordre des lignes renvoyées, dont dépendent les mesures tirées au hasard, ou leur contenu, diffère.")
    M("ColabPhraseExport", phrase)
    rows.append(r"\midrule")
    for key, label in (("appris (rw)", "AUC de test, transparent"), ("LIKES seules", "AUC de test, FastRP")):
        rows.append([label, auc(local["predicteurs"], key), auc(c["auc_test"], key)])
        a = [v["auc_global"] for name, v in local["predicteurs"].items() if key in name]
        b = [v for name, v in c["auc_test"].items() if key in name]
        claim(a and b and abs(a[0] - b[0]) < 1.5e-3,
              f"Colab : l'AUC de test ({label}) n'est plus celle de l'exécution locale à 0,001 près (annexe A)")
    rows.append([r"$\Neff$ médian (transparent)", integer(local["movielens"]["instances"]["chemins"]["n_eff_mediane"]),
                 integer(c["instances"]["chemins"]["n_eff_mediane"])])
    rows.append(r"\midrule")
    for model, name in names.items():
        for explainer, col, label in (("aleatoire", "nec_share", "Nécessité, 3 chemins aléatoires"),
                                      ("chemins_topk", "nec_share", "Nécessité, top-3 chemins"),
                                      ("chemins_topk", "suf_share", "Suffisance, top-3 chemins"),
                                      ("faisceaux", "nec_share", "Nécessité, 3 faisceaux")):
            rows.append([f"{label} ({name})", k3(local, model, explainer, col), k3(c["top3_chemins"], model, explainer, col)])
    rows.append(r"\midrule")
    for model, name in names.items():
        for rule_name, label in (("fixe : 3 chemins", "3 chemins"), ("fixe : 3 faisceaux", "3 faisceaux"),
                                 ("adaptative (hybride)", "règle hybride")):
            rows.append([f"Réussite, {label} ({name})", rule(lt, model, rule_name), rule(ct, model, rule_name)])
    rows.append([r"Appels au modèle, règle hybride (FastRP)",
                 rule(lt, "fastrp", "adaptative (hybride)", "appels", integer),
                 rule(ct, "fastrp", "adaptative (hybride)", "appels", integer)])
    # « Les mêmes conclusions » : affirmations de l'annexe vérifiées sur l'exécution Colab.
    crule = {(x["model"], x["rule"]): x["reussite"] for x in ct}
    ctop = {(x["model"], x["explainer"]): x for x in c["top3_chemins"]}
    for model in names:
        claim(crule.get((model, "adaptative (hybride)")) == 1.0,
              f"Colab : la règle hybride ne réussit pas pour toutes les prédictions ({model}) : revoir l'annexe A")
        claim(crule.get((model, "fixe : 3 chemins"), 1.0) < 0.5 < crule.get((model, "fixe : 3 faisceaux"), 0.0),
              f"Colab : trois chemins / trois faisceaux ne se comparent plus comme en local ({model}) : annexe A")
        claim(ctop[(model, "faisceaux")]["nec_share"] > ctop[(model, "chemins_topk")]["nec_share"],
              f"Colab : trois faisceaux ne sont plus plus nécessaires que trois chemins ({model}) : annexe A")
    claim(abs(ctop[("fastrp", "chemins_topk")]["nec_share"] - ctop[("fastrp", "aleatoire")]["nec_share"]) < 0.03,
          "Colab : pour la boîte noire, top-3 et hasard ne sont plus au même niveau de nécessité : annexe A")
    rows.append(r"\midrule")
    vc = c["verification_cypher"]
    rows.append(["Cypher et Python identiques (prédictions vérifiées)",
                 f"oui ({MACROS['NbVerifCypher']})", f"{'oui' if vc['tout_identique'] else 'non'} ({vc['instances']})"])
    rn = c["regle_neo4j"]
    rows.append(["Règle dans Neo4j identique à la règle en mémoire",
                 f"{MACROS['RegleNeoIdentique']} ({MACROS['RegleNeoNb']})",
                 f"{pct(rn['identique_en_memoire'])} ({rn['predictions']})"])
    table("colab", "lrr", [r" & Protocole complet (local) & Profil réduit (Colab) \\"], rows,
          f"Exécution du notebook sur Google Colab ({c['coeurs']} cœurs, {num(c['minutes'], 0)} minutes, "
          f"Neo4j {c['versions']['neo4j']} et GDS {c['versions']['gds']} installés dans la machine Colab), comparée "
          r"aux résultats du rapport. Critère décisionnel pour les règles.", "tab:colab")
    M("ColabMinutes", num(c["minutes"], 0))
    M("ColabCoeurs", str(c["coeurs"]))
    M("ColabUtilisateurs", str(c["utilisateurs"]))


def copy_figures() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    for pdf in sorted((RES / "figures").glob("*.pdf")):
        shutil.copyfile(pdf, FIG / pdf.name)


def check_sections() -> list[str]:
    """Commandes, figures et tableaux utilisés dans le rapport mais absents."""
    known = set(MACROS) | {"Delta", "G", "C", "Sx", "Neff", "Big", "Bigg", "LaTeX", "Sigma", "H", "Omega", "Pr",
                           "IfFileExists", "Auteurs", "Cadre", "Etablissement", "BlocAuteurs"}
    missing = set()
    for path in [REPORT / "rapport.tex", *sorted((REPORT / "sections").glob("*.tex"))]:
        text = path.read_text(encoding="utf-8")
        for name in re.findall(r"\\([A-Z][A-Za-z]+)", text):
            if name not in known:
                missing.add(f"commande {name} ({path.name})")
        for name in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", text):
            if not (FIG / f"{name}.pdf").exists():
                missing.add(f"figure {name} ({path.name})")
        for name in re.findall(r"\\input\{tables/([^}]+)\}", text):
            if not (TAB / f"{name}.tex").exists() and name != "colab":
                missing.add(f"tableau {name} ({path.name})")
    return sorted(missing)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    for part in (part_graph, part_predictors, part_movielens, part_controls, part_structure, part_rules, part_complements,
                 part_seeds, part_verification, part_examples, part_rule_neo4j, part_colab):
        part()
    lines = ["% Fichier généré par tools/make_report_tables.py -- ne pas modifier à la main."]
    lines += [rf"\newcommand{{\{name}}}{{{value}}}" for name, value in sorted(MACROS.items())]
    write("nombres", lines)
    copy_figures()
    print(f"[rapport] {len(MACROS)} nombres, {len(list(TAB.glob('*.tex'))) - 1} tableaux, "
          f"{len(list(FIG.glob('*.pdf')))} figures -> {REPORT}")
    missing = check_sections()
    if missing:
        print("[rapport] utilisés dans le rapport mais absents :\n  " + "\n  ".join(missing))
    for warning in WARNINGS:
        print("[rapport] ATTENTION :", warning)


if __name__ == "__main__":
    main()
