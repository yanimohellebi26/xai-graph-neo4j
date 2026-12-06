// =====================================================================
// 01 - Schéma du Property Graph : identifiants, contraintes, index
// Jeu de données : Neo4j "Recommendations" (MovieLens + TMDB)
// =====================================================================
// Types de noeuds   : (:User) (:Movie) (:Genre) (:Person [:Actor|:Director])
// Types de relations: (:User)-[:RATED {rating, timestamp}]->(:Movie)
//                     (:Movie)-[:IN_GENRE]->(:Genre)
//                     (:Person)-[:ACTED_IN {role}]->(:Movie)
//                     (:Person)-[:DIRECTED {role}]->(:Movie)
// Relation dérivée  : (:User)-[:LIKES {ts}]->(:Movie)   (note >= 4, voir script 02)
// ---------------------------------------------------------------------

// Identifiants : une contrainte d'unicité par type de noeud (crée aussi l'index).
CREATE CONSTRAINT user_id IF NOT EXISTS FOR (u:User) REQUIRE u.userId IS UNIQUE;
CREATE CONSTRAINT movie_id IF NOT EXISTS FOR (m:Movie) REQUIRE m.movieId IS UNIQUE;
CREATE CONSTRAINT genre_name IF NOT EXISTS FOR (g:Genre) REQUIRE g.name IS UNIQUE;
CREATE CONSTRAINT person_tmdb IF NOT EXISTS FOR (p:Person) REQUIRE p.tmdbId IS UNIQUE;

// Index utiles aux requêtes temporelles ("que sait-on à l'instant t ?").
CREATE INDEX rated_timestamp IF NOT EXISTS FOR ()-[r:RATED]-() ON (r.timestamp);
CREATE INDEX likes_ts IF NOT EXISTS FOR ()-[l:LIKES]-() ON (l.ts);
CREATE INDEX movie_available_from IF NOT EXISTS FOR (m:Movie) ON (m.availableFrom);

// Index utiles au protocole expérimental.
CREATE INDEX user_split IF NOT EXISTS FOR (u:User) ON (u.split);
CREATE INDEX user_tpred IF NOT EXISTS FOR (u:User) ON (u.tPred);
