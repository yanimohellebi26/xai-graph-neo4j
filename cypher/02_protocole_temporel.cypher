// =====================================================================
// 02 - Protocole temporel : que sait-on au moment de la prédiction ?
// =====================================================================
// Paramètres : $likeThreshold (4.0), $histFrac (0.8), $qTrain (0.6), $qValid (0.8)
//
// Principe. Chaque utilisateur u possède un instant de prédiction u.tPred :
//   - ses notes antérieures à tPred forment son HISTORIQUE (information connue) ;
//   - ses notes à partir de tPred sont les CIBLES à prédire (information future).
// Toute prédiction et toute explication pour u sont calculées sur l'instantané
// G(tPred) : relations LIKES telles que ts < tPred et films tels que
// availableFrom < tPred. Aucune relation postérieure n'est visible.
//
// Les utilisateurs sont répartis chronologiquement (train / valid / test) selon tPred.
// Pour que rien de ce qui est appris ou sélectionné ne dépende de la période suivante,
// les cibles d'un utilisateur d'apprentissage s'arrêtent à la coupe train/valid, celles
// d'un utilisateur de validation à la coupe valid/test (u.tLabel). Une note postérieure
// à cette borne a la phase 'later' : elle n'est ni une donnée connue, ni une cible.
// ---------------------------------------------------------------------

// (a) Date de disponibilité d'un film = première note reçue dans la base.
MATCH (m:Movie)<-[r:RATED]-()
WITH m, min(r.timestamp) AS firstTs, count(r) AS n
SET m.availableFrom = firstTs, m.nRatings = n;

// (b) Instant de prédiction par utilisateur : rang floor(histFrac * n) de ses
//     notes triées par date (les ex aequo à tPred sont des cibles).
MATCH (u:User)-[r:RATED]->(m:Movie)
WITH u, r, m ORDER BY r.timestamp, m.movieId
WITH u, collect(r.timestamp) AS ts
SET u.nRatings = size(ts),
    u.tPred = ts[toInteger(floor($histFrac * size(ts)))];

// (c) Répartition chronologique des utilisateurs (train / valid / test) selon tPred.
MATCH (u:User)
WITH percentileDisc(u.tPred, $qTrain) AS cutTrain, percentileDisc(u.tPred, $qValid) AS cutValid
MERGE (p:Protocol {name: 'default'})
SET p.likeThreshold = $likeThreshold, p.histFrac = $histFrac,
    p.cutTrain = cutTrain, p.cutValid = cutValid,
    p.cutTrainDate = toString(datetime({epochSeconds: cutTrain})),
    p.cutValidDate = toString(datetime({epochSeconds: cutValid}));

//     u.tLabel : fin de la fenêtre d'observation des cibles (absente pour la période de test).
MATCH (p:Protocol {name: 'default'})
MATCH (u:User)
SET u.split = CASE WHEN u.tPred < p.cutTrain THEN 'train'
                   WHEN u.tPred < p.cutValid THEN 'valid'
                   ELSE 'test' END,
    u.tLabel = CASE WHEN u.tPred < p.cutTrain THEN p.cutTrain
                    WHEN u.tPred < p.cutValid THEN p.cutValid
                    ELSE null END;

// (d) Rôle de chaque note du point de vue de son auteur.
MATCH (u:User)-[r:RATED]->(:Movie)
SET r.phase = CASE WHEN r.timestamp < u.tPred THEN 'history'
                   WHEN u.tLabel IS NULL OR r.timestamp < u.tLabel THEN 'target'
                   ELSE 'later' END;

// (e) Relation dérivée LIKES : "u a aimé m" (note >= seuil), datée.
//     C'est la seule relation utilisateur-film parcourue par les prédicteurs
//     et les explicateurs, toujours filtrée par l.ts < $t.
MATCH (u:User)-[r:RATED]->(m:Movie)
WHERE r.rating >= $likeThreshold
MERGE (u)-[l:LIKES]->(m)
SET l.ts = r.timestamp, l.phase = r.phase;

// (f) Nettoyage défensif : une ancienne relation LIKES sous le seuil est supprimée.
MATCH (u:User)-[l:LIKES]->(m:Movie)
WHERE NOT EXISTS { (u)-[r:RATED]->(m) WHERE r.rating >= $likeThreshold }
DELETE l;

// (g) Statistiques du planificateur. Sur une base neuve, l'index likes_ts est créé avant les
//     relations LIKES : tant que ses statistiques n'ont pas été recalculées (tâche de fond,
//     quelques secondes plus tard), le planificateur le croit vide et parcourt tout l'index dans
//     chaque sous-requête. La requête `protocole` passe alors de 0,1 s à plus de dix minutes.
//     On recalcule donc les statistiques et on vide le cache de plans avant toute autre requête.
CALL db.prepareForReplanning();
