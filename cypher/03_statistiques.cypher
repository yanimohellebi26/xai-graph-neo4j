// =====================================================================
// 03 - Statistiques descriptives du Property Graph et contrôles du protocole
// Chaque bloc "// @name: ..." est une requête nommée (voir neo4j_io.load_queries).
// =====================================================================

// @name: volumes_noeuds
CALL {
  MATCH (:User) RETURN 'User' AS type, count(*) AS n
  UNION ALL MATCH (:Movie) RETURN 'Movie' AS type, count(*) AS n
  UNION ALL MATCH (:Genre) RETURN 'Genre' AS type, count(*) AS n
  UNION ALL MATCH (:Person) RETURN 'Person' AS type, count(*) AS n
  UNION ALL MATCH (:Actor) RETURN 'Person:Actor' AS type, count(*) AS n
  UNION ALL MATCH (:Director) RETURN 'Person:Director' AS type, count(*) AS n
}
RETURN type, n;

// @name: volumes_relations
MATCH ()-[r]->()
RETURN type(r) AS type, count(*) AS n
ORDER BY n DESC;

// @name: notes
MATCH ()-[r:RATED]->()
RETURN count(*) AS notes, avg(r.rating) AS moyenne,
       sum(CASE WHEN r.rating >= 4 THEN 1 ELSE 0 END) AS aimes,
       toString(date(datetime({epochSeconds: min(r.timestamp)}))) AS premiere,
       toString(date(datetime({epochSeconds: max(r.timestamp)}))) AS derniere;

// @name: duree_activite
// La plupart des utilisateurs notent tous leurs films en une seule session.
MATCH (u:User)-[r:RATED]->()
WITH u, (max(r.timestamp) - min(r.timestamp)) / 86400.0 AS jours
RETURN count(*) AS utilisateurs,
       sum(CASE WHEN jours < 1 THEN 1 ELSE 0 END) AS actifsMoinsDunJour,
       sum(CASE WHEN jours > 365 THEN 1 ELSE 0 END) AS actifsPlusDunAn,
       percentileCont(jours, 0.5) AS medianeJours;

// @name: split_global_naif
// Avec une coupe temporelle globale (80 % des notes avant), combien d'utilisateurs
// ont à la fois un historique suffisant avant la coupe et des notes après ?
MATCH ()-[r:RATED]->()
WITH percentileDisc(r.timestamp, 0.8) AS coupe
MATCH (u:User)-[r:RATED]->()
WITH coupe, u,
     sum(CASE WHEN r.timestamp < coupe AND r.rating >= 4 THEN 1 ELSE 0 END) AS aimesAvant,
     sum(CASE WHEN r.timestamp >= coupe THEN 1 ELSE 0 END) AS notesApres
RETURN toString(date(datetime({epochSeconds: coupe}))) AS coupe,
       count(u) AS utilisateurs,
       sum(CASE WHEN notesApres > 0 THEN 1 ELSE 0 END) AS actifsApresLaCoupe,
       sum(CASE WHEN notesApres > 0 AND aimesAvant >= 5 THEN 1 ELSE 0 END) AS testables;

// @name: protocole
// Répartition chronologique des utilisateurs. Un utilisateur est évaluable s'il a au moins
// cinq films aimés avant tPred et au moins une cible aimée (dans sa fenêtre d'observation)
// déjà aimée par quelqu'un à cet instant.
MATCH (u:User)
WITH u,
     COUNT { (u)-[l:LIKES]->() WHERE l.ts < u.tPred } AS aimesAvant,
     COUNT { MATCH (u)-[l:LIKES {phase: 'target'}]->(m:Movie)
             WHERE EXISTS { (m)<-[q:LIKES]-() WHERE q.ts < u.tPred }
             RETURN m } AS ciblesChaudes
WITH u.split AS split, count(*) AS utilisateurs,
     sum(CASE WHEN aimesAvant >= 5 AND ciblesChaudes >= 1 THEN 1 ELSE 0 END) AS evaluables,
     min(u.tPred) AS tmin, max(u.tPred) AS tmax
RETURN split, utilisateurs, evaluables,
       toString(date(datetime({epochSeconds: tmin}))) AS premierTPred,
       toString(date(datetime({epochSeconds: tmax}))) AS dernierTPred
ORDER BY tmin;

// @name: cibles_par_periode
// Notes postérieures à l'instant de prédiction de leur auteur : cibles retenues (dans la fenêtre
// d'observation de la période) et notes écartées car postérieures à la coupe de la période.
MATCH (u:User)-[r:RATED]->()
WHERE r.phase <> 'history'
RETURN u.split AS split,
       sum(CASE WHEN r.phase = 'target' THEN 1 ELSE 0 END) AS cibles,
       sum(CASE WHEN r.phase = 'target' AND r.rating >= $likeThreshold THEN 1 ELSE 0 END) AS ciblesAimees,
       sum(CASE WHEN r.phase = 'later' THEN 1 ELSE 0 END) AS ecartees,
       sum(CASE WHEN r.phase = 'later' AND r.rating >= $likeThreshold THEN 1 ELSE 0 END) AS ecarteesAimees,
       count(DISTINCT CASE WHEN r.phase = 'later' THEN u END) AS utilisateursConcernes
ORDER BY split;

// @name: likes_par_phase
MATCH (u:User)-[l:LIKES]->()
RETURN u.split AS split, l.phase AS phase, count(*) AS n
ORDER BY split, phase;

// @name: degres
CALL {
  MATCH (u:User) RETURN 'User : films aimés' AS noeud, COUNT { (u)-[:LIKES]->() } AS d
  UNION ALL
  MATCH (m:Movie) WHERE m.availableFrom IS NOT NULL
  RETURN 'Movie : utilisateurs qui aiment' AS noeud, COUNT { (m)<-[:LIKES]-() } AS d
  UNION ALL
  MATCH (g:Genre) RETURN 'Genre : films' AS noeud, COUNT { (g)<-[:IN_GENRE]-() } AS d
  UNION ALL
  MATCH (p:Person) RETURN 'Person : films' AS noeud, COUNT { MATCH (p)-[:ACTED_IN|DIRECTED]->(m) RETURN DISTINCT m } AS d
}
RETURN noeud, count(*) AS n, min(d) AS min, percentileCont(d, 0.5) AS mediane,
       round(avg(d), 2) AS moyenne, percentileCont(d, 0.9) AS p90, max(d) AS max;

// @name: controle_fuite_historique
// Invariant : aucune note d'historique n'est postérieure à l'instant de prédiction de son auteur.
MATCH (u:User)-[r:RATED]->()
WHERE r.phase = 'history' AND r.timestamp >= u.tPred
RETURN count(*) AS violations;

// @name: controle_fuite_cibles
// Invariant : aucune cible n'est antérieure à l'instant de prédiction de son auteur.
MATCH (u:User)-[r:RATED]->()
WHERE r.phase = 'target' AND r.timestamp < u.tPred
RETURN count(*) AS violations;

// @name: controle_fuite_etiquettes
// Invariant : aucune cible d'un utilisateur d'apprentissage n'est postérieure à la coupe
// train/valid, aucune cible d'un utilisateur de validation à la coupe valid/test. Rien de ce
// qui est appris ou sélectionné ne dépend donc d'une relation de la période suivante.
MATCH (p:Protocol {name: 'default'})
MATCH (u:User)-[r:RATED]->()
WHERE r.phase = 'target'
  AND ((u.split = 'train' AND r.timestamp >= p.cutTrain) OR (u.split = 'valid' AND r.timestamp >= p.cutValid))
RETURN count(*) AS violations;

// @name: controle_likes
// Invariant : LIKES est exactement l'ensemble des notes >= seuil, avec la même date.
MATCH (u:User)-[r:RATED]->(m:Movie)
OPTIONAL MATCH (u)-[l:LIKES]->(m)
WITH r, l
RETURN sum(CASE WHEN r.rating >= $likeThreshold AND l IS NULL THEN 1 ELSE 0 END) AS likesManquants,
       sum(CASE WHEN r.rating < $likeThreshold AND l IS NOT NULL THEN 1 ELSE 0 END) AS likesEnTrop,
       sum(CASE WHEN l IS NOT NULL AND l.ts <> r.timestamp THEN 1 ELSE 0 END) AS datesIncoherentes;
