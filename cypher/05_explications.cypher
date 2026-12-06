// =====================================================================
// 05 - Explications extraites du Property Graph par requêtes Cypher
// =====================================================================
// Une explication de la prédiction (u, m) à l'instant $t est construite à partir des
// chemins  u -[:LIKES]-> m1 - x - m  de l'instantané G($t), où x est :
//   un autre utilisateur ayant aimé m1 et m           (méta-chemin CF)
//   un genre commun à m1 et m                         (GENRE)
//   une personne ayant joué / réalisé m1 et m         (ACTOR, DIRECTOR, PERSON_MIXED)
// Poids d'un chemin : 1 / (d(m1) * d(x)) -- les chemins passant par des hubs
// (films ou genres très connectés) sont pénalisés.
// Paramètres communs : $userId, $movieId, $t ; $k pour les requêtes classées.
// ---------------------------------------------------------------------

// @name: chemins_topk
// Explication par chemins : les $k chemins de plus fort poids.
MATCH (u:User {userId: $userId}), (m:Movie {movieId: $movieId})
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
WITH m1, x, meta,
     COUNT { (m1)<-[q:LIKES]-() WHERE q.ts < $t }
     + COUNT { (m1)-[:IN_GENRE]->() }
     + COUNT { MATCH (m1)<-[:ACTED_IN|DIRECTED]-(p:Person) RETURN DISTINCT p } AS d1
WITH m1, x, meta, d1,
     CASE WHEN x:User THEN COUNT { (x)-[q:LIKES]->() WHERE q.ts < $t }
          WHEN x:Genre THEN COUNT { (x)<-[:IN_GENRE]-(mm:Movie) WHERE mm.availableFrom < $t }
          ELSE COUNT { MATCH (x)-[:ACTED_IN|DIRECTED]->(mm:Movie) WHERE mm.availableFrom < $t RETURN DISTINCT mm }
     END AS dx
RETURN m1.movieId AS m1Id, m1.title AS filmAime,
       CASE WHEN x:User THEN 'User' WHEN x:Genre THEN 'Genre' ELSE 'Person' END AS typeX,
       coalesce(x.userId, x.name) AS x, meta, d1 AS degreFilm, dx AS degreX,
       1.0 / (d1 * dx) AS poids
ORDER BY poids DESC, toInteger(m1.movieId), x
LIMIT $k;

// @name: voisins
// Explication par voisins immédiats : les $k films aimés par u les plus liés à m
// (poids total des chemins passant par chaque film aimé).
MATCH (u:User {userId: $userId}), (m:Movie {movieId: $movieId})
CALL {
  WITH u, m
  MATCH (u)-[l1:LIKES]->(m1:Movie)<-[l2:LIKES]-(x:User)-[l3:LIKES]->(m)
  WHERE l1.ts < $t AND l2.ts < $t AND l3.ts < $t AND x <> u AND m1 <> m
  RETURN m1, x
  UNION ALL
  WITH u, m
  MATCH (u)-[l1:LIKES]->(m1:Movie)-[:IN_GENRE]->(x:Genre)<-[:IN_GENRE]-(m)
  WHERE l1.ts < $t AND m.availableFrom < $t AND m1 <> m
  RETURN m1, x
  UNION ALL
  WITH u, m
  MATCH (u)-[l1:LIKES]->(m1:Movie)<-[:ACTED_IN|DIRECTED]-(x:Person)-[:ACTED_IN|DIRECTED]->(m)
  WHERE l1.ts < $t AND m.availableFrom < $t AND m1 <> m
  RETURN DISTINCT m1, x
}
WITH m1, x,
     COUNT { (m1)<-[q:LIKES]-() WHERE q.ts < $t }
     + COUNT { (m1)-[:IN_GENRE]->() }
     + COUNT { MATCH (m1)<-[:ACTED_IN|DIRECTED]-(p:Person) RETURN DISTINCT p } AS d1
WITH m1, d1,
     CASE WHEN x:User THEN COUNT { (x)-[q:LIKES]->() WHERE q.ts < $t }
          WHEN x:Genre THEN COUNT { (x)<-[:IN_GENRE]-(mm:Movie) WHERE mm.availableFrom < $t }
          ELSE COUNT { MATCH (x)-[:ACTED_IN|DIRECTED]->(mm:Movie) WHERE mm.availableFrom < $t RETURN DISTINCT mm }
     END AS dx
RETURN m1.movieId AS m1Id, m1.title AS filmAime, count(*) AS chemins, sum(1.0 / (d1 * dx)) AS poids
ORDER BY poids DESC, toInteger(m1.movieId)
LIMIT $k;

// @name: resume_meta_chemins
// Explication agrégée : une phrase par famille de chemins (méta-chemin), au lieu d'une
// liste de chemins. C'est l'unité d'explication la plus lisible quand les chemins abondent.
MATCH (u:User {userId: $userId}), (m:Movie {movieId: $movieId})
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
WITH m1, x, meta,
     COUNT { (m1)<-[q:LIKES]-() WHERE q.ts < $t }
     + COUNT { (m1)-[:IN_GENRE]->() }
     + COUNT { MATCH (m1)<-[:ACTED_IN|DIRECTED]-(p:Person) RETURN DISTINCT p } AS d1
WITH m1, x, meta, d1,
     CASE WHEN x:User THEN COUNT { (x)-[q:LIKES]->() WHERE q.ts < $t }
          WHEN x:Genre THEN COUNT { (x)<-[:IN_GENRE]-(mm:Movie) WHERE mm.availableFrom < $t }
          ELSE COUNT { MATCH (x)-[:ACTED_IN|DIRECTED]->(mm:Movie) WHERE mm.availableFrom < $t RETURN DISTINCT mm }
     END AS dx
WITH meta, count(*) AS chemins, count(DISTINCT m1) AS films, count(DISTINCT x) AS intermediaires,
     sum(1.0 / (d1 * dx)) AS poids,
     [n IN collect(DISTINCT coalesce(x.name, ''))[0..3] WHERE n <> ''] AS exemples
RETURN meta, chemins, films, intermediaires, poids,
       CASE meta
         WHEN 'CF' THEN toString(intermediaires) + ' utilisateur(s) ayant aimé ' + toString(films)
                        + ' de vos films ont aussi aimé ce film'
         WHEN 'GENRE' THEN 'ce film partage ' + toString(intermediaires) + ' genre(s) avec '
                           + toString(films) + ' de vos films'
         WHEN 'ACTOR' THEN toString(intermediaires) + ' acteur(s) de ce film jouent dans '
                           + toString(films) + ' de vos films'
         WHEN 'DIRECTOR' THEN 'ce film a le même réalisateur que ' + toString(films) + ' de vos films'
         ELSE toString(intermediaires) + ' personne(s) relient ce film à ' + toString(films) + ' de vos films'
       END AS phrase, exemples
ORDER BY poids DESC;

// @name: redondance
// Mesure structurelle de la redondance : nombre de chemins et nombre effectif de chemins
// N_eff = (somme des poids)^2 / somme des carrés (1 = un seul chemin compte ; grand = poids dispersé).
MATCH (u:User {userId: $userId}), (m:Movie {movieId: $movieId})
CALL {
  WITH u, m
  MATCH (u)-[l1:LIKES]->(m1:Movie)<-[l2:LIKES]-(x:User)-[l3:LIKES]->(m)
  WHERE l1.ts < $t AND l2.ts < $t AND l3.ts < $t AND x <> u AND m1 <> m
  RETURN m1, x
  UNION ALL
  WITH u, m
  MATCH (u)-[l1:LIKES]->(m1:Movie)-[:IN_GENRE]->(x:Genre)<-[:IN_GENRE]-(m)
  WHERE l1.ts < $t AND m.availableFrom < $t AND m1 <> m
  RETURN m1, x
  UNION ALL
  WITH u, m
  MATCH (u)-[l1:LIKES]->(m1:Movie)<-[:ACTED_IN|DIRECTED]-(x:Person)-[:ACTED_IN|DIRECTED]->(m)
  WHERE l1.ts < $t AND m.availableFrom < $t AND m1 <> m
  RETURN DISTINCT m1, x
}
WITH m1, x,
     COUNT { (m1)<-[q:LIKES]-() WHERE q.ts < $t }
     + COUNT { (m1)-[:IN_GENRE]->() }
     + COUNT { MATCH (m1)<-[:ACTED_IN|DIRECTED]-(p:Person) RETURN DISTINCT p } AS d1
WITH 1.0 / (d1 * CASE WHEN x:User THEN COUNT { (x)-[q:LIKES]->() WHERE q.ts < $t }
                      WHEN x:Genre THEN COUNT { (x)<-[:IN_GENRE]-(mm:Movie) WHERE mm.availableFrom < $t }
                      ELSE COUNT { MATCH (x)-[:ACTED_IN|DIRECTED]->(mm:Movie) WHERE mm.availableFrom < $t RETURN DISTINCT mm }
                 END) AS w
WITH count(*) AS chemins, sum(w) AS s1, sum(w * w) AS s2
RETURN chemins, CASE WHEN s2 > 0 THEN s1 * s1 / s2 ELSE 0.0 END AS nEff;

// @name: retirer_likes
// Intervention : retire des relations LIKES (à exécuter dans une transaction que l'on ANNULE).
// Paramètre : $pairs = [{userId, movieId}, ...]
UNWIND $pairs AS p
MATCH (:User {userId: p.userId})-[l:LIKES]->(:Movie {movieId: p.movieId})
DELETE l;

// @name: retirer_genres
// Paramètre : $pairs = [{movieId, genre}, ...]
UNWIND $pairs AS p
MATCH (:Movie {movieId: p.movieId})-[r:IN_GENRE]->(:Genre {name: p.genre})
DELETE r;

// @name: retirer_personnes
// Paramètre : $pairs = [{tmdbId, movieId}, ...]
UNWIND $pairs AS p
MATCH (:Person {tmdbId: p.tmdbId})-[r:ACTED_IN|DIRECTED]->(:Movie {movieId: p.movieId})
DELETE r;
