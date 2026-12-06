// =====================================================================
// 04 - Prédicteur transparent en Cypher : score de chemins de longueur 3
// =====================================================================
// logit(u, m) = $bias + somme_t $coef[t] * S_t(u, m)
// S_t(u, m)   = (1 / d(u)) * somme des chemins u - m1 - x - m du méta-chemin t
//               de 1 / (d(m1) * d(x))          (pénalité de degré : marche aléatoire)
// Tous les degrés et tous les chemins sont évalués dans l'instantané G($t) :
//   relations LIKES de date < $t, films tels que availableFrom < $t.
// Paramètres : $userId, $t, $coef {CF, GENRE, ACTOR, DIRECTOR, PERSON_MIXED}, $bias, $topN
// ---------------------------------------------------------------------

// @name: recommandations
// Top-N films recommandés à l'utilisateur à l'instant $t. Le score est propagé saut par
// saut (agrégation à chaque étape) au lieu d'énumérer les chemins un par un.
MATCH (u:User {userId: $userId})-[l1:LIKES]->(m1:Movie)
WHERE l1.ts < $t
WITH u, m1,
     COUNT { (m1)<-[q:LIKES]-() WHERE q.ts < $t }
     + COUNT { (m1)-[:IN_GENRE]->() }
     + COUNT { MATCH (m1)<-[:ACTED_IN|DIRECTED]-(p:Person) RETURN DISTINCT p } AS d1
WITH u, collect({node: m1, w: 1.0 / d1}) AS hist
CALL {
  // (1) collaboratif : u - m1 - v - m, v un autre utilisateur ayant aimé m1
  WITH u, hist
  UNWIND hist AS h
  WITH u, h.node AS m1, h.w AS w1
  MATCH (m1)<-[l2:LIKES]-(v:User)
  WHERE l2.ts < $t AND v <> u
  WITH v, sum(w1) AS a
  WITH v, a / COUNT { (v)-[q:LIKES]->() WHERE q.ts < $t } AS b
  MATCH (v)-[l3:LIKES]->(m:Movie)
  WHERE l3.ts < $t
  RETURN m, 'CF' AS meta, sum(b) AS s
  UNION ALL
  // (2) genre commun : u - m1 - g - m
  WITH hist
  UNWIND hist AS h
  WITH h.node AS m1, h.w AS w1
  MATCH (m1)-[:IN_GENRE]->(g:Genre)
  WITH g, sum(w1) AS a
  WITH g, a / COUNT { (g)<-[:IN_GENRE]-(mm:Movie) WHERE mm.availableFrom < $t } AS b
  MATCH (g)<-[:IN_GENRE]-(m:Movie)
  WHERE m.availableFrom < $t
  RETURN m, 'GENRE' AS meta, sum(b) AS s
  UNION ALL
  // (3) personne commune : u - m1 - p - m ; le rôle de p (réalisateur prioritaire) fixe le méta-chemin
  WITH hist
  UNWIND hist AS h
  WITH h.node AS m1, h.w AS w1
  MATCH (m1)<-[:ACTED_IN|DIRECTED]-(p:Person)
  WITH DISTINCT m1, w1, p
  WITH p, w1, EXISTS { (p)-[:DIRECTED]->(m1) } AS dir1
  WITH p, sum(CASE WHEN dir1 THEN w1 ELSE 0.0 END) AS aD, sum(CASE WHEN dir1 THEN 0.0 ELSE w1 END) AS aA
  WITH p, aD, aA,
       COUNT { MATCH (p)-[:ACTED_IN|DIRECTED]->(mm:Movie) WHERE mm.availableFrom < $t RETURN DISTINCT mm } AS dp
  MATCH (p)-[:ACTED_IN|DIRECTED]->(m:Movie)
  WHERE m.availableFrom < $t
  WITH DISTINCT p, aD, aA, dp, m
  WITH m, aD / dp AS bD, aA / dp AS bA, EXISTS { (p)-[:DIRECTED]->(m) } AS dir2
  UNWIND [{meta: 'ACTOR', s: CASE WHEN dir2 THEN 0.0 ELSE bA END},
          {meta: 'DIRECTOR', s: CASE WHEN dir2 THEN bD ELSE 0.0 END},
          {meta: 'PERSON_MIXED', s: CASE WHEN dir2 THEN bA ELSE bD END}] AS part
  WITH m, part.meta AS meta, sum(part.s) AS s
  WHERE s > 0
  RETURN m, meta, s
}
WITH u, hist, m, meta, s
WHERE NOT m IN [h IN hist | h.node]
  AND EXISTS { (m)<-[q:LIKES]-() WHERE q.ts < $t }
  AND NOT EXISTS { (u)-[r:RATED]->(m) WHERE r.timestamp < $t }
WITH m, size(hist) AS du, sum($coef[meta] * s) AS raw, collect({meta: meta, s: s}) AS detail
RETURN m.movieId AS movieId, m.title AS title, $bias + raw / du AS logit,
       [d IN detail | {meta: d.meta, S: d.s / du}] AS detail
ORDER BY logit DESC, toInteger(m.movieId)
LIMIT $topN;

// @name: score_paire
// Logit d'une paire (u, m) par énumération explicite des chemins (même formule).
// Paramètres : $userId, $movieId, $t, $coef, $bias
MATCH (u:User {userId: $userId}), (m:Movie {movieId: $movieId})
WITH u, m, COUNT { (u)-[q:LIKES]->() WHERE q.ts < $t } AS du
CALL {
  WITH u, m
  MATCH (u)-[l1:LIKES]->(m1:Movie)<-[l2:LIKES]-(x:User)-[l3:LIKES]->(m)
  WHERE l1.ts < $t AND l2.ts < $t AND l3.ts < $t AND x <> u AND m1 <> m
  RETURN m1, x, 'CF' AS meta
  UNION ALL
  WITH u, m
  MATCH (u)-[l1:LIKES]->(m1:Movie)-[:IN_GENRE]->(x:Genre)<-[:IN_GENRE]-(m)
  WHERE l1.ts < $t AND m.availableFrom < $t AND m1 <> m
  RETURN m1, x, 'GENRE' AS meta
  UNION ALL
  WITH u, m
  MATCH (u)-[l1:LIKES]->(m1:Movie)<-[:ACTED_IN|DIRECTED]-(x:Person)-[:ACTED_IN|DIRECTED]->(m)
  WHERE l1.ts < $t AND m.availableFrom < $t AND m1 <> m
  WITH DISTINCT m1, x, m
  WITH m1, x, EXISTS { (x)-[:DIRECTED]->(m1) } AS dir1, EXISTS { (x)-[:DIRECTED]->(m) } AS dir2
  RETURN m1, x, CASE WHEN dir1 AND dir2 THEN 'DIRECTOR'
                     WHEN NOT dir1 AND NOT dir2 THEN 'ACTOR'
                     ELSE 'PERSON_MIXED' END AS meta
}
WITH du, meta, x, m1,
     COUNT { (m1)<-[q:LIKES]-() WHERE q.ts < $t }
     + COUNT { (m1)-[:IN_GENRE]->() }
     + COUNT { MATCH (m1)<-[:ACTED_IN|DIRECTED]-(p:Person) RETURN DISTINCT p } AS d1
WITH du, meta, d1,
     CASE WHEN x:User THEN COUNT { (x)-[q:LIKES]->() WHERE q.ts < $t }
          WHEN x:Genre THEN COUNT { (x)<-[:IN_GENRE]-(mm:Movie) WHERE mm.availableFrom < $t }
          ELSE COUNT { MATCH (x)-[:ACTED_IN|DIRECTED]->(mm:Movie) WHERE mm.availableFrom < $t RETURN DISTINCT mm }
     END AS dx
WITH du, meta, count(*) AS chemins, sum(1.0 / (d1 * dx)) AS s
WITH du, collect({meta: meta, chemins: chemins, S: s / du}) AS detail, sum($coef[meta] * s) AS raw
RETURN $bias + raw / du AS logit, detail;
