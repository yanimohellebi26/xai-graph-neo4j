// =====================================================================
// 06 - Graph Data Science : instantanés projetés, FastRP, pipeline de prédiction de liens
// =====================================================================
// Une projection GDS est une copie en mémoire d'une partie du graphe. Projeter
// l'instantané G($t) garantit que les algorithmes ne voient aucune relation future.
// ---------------------------------------------------------------------

// @name: projeter_instantane
// Instantané collaboratif : relations LIKES antérieures à $t, non orientées.
MATCH (u:User)-[l:LIKES]->(m:Movie)
WHERE l.ts < $t
WITH gds.graph.project($graph, u, m,
       {sourceNodeLabels: 'User', targetNodeLabels: 'Movie', relationshipType: 'LIKES'},
       {undirectedRelationshipTypes: ['LIKES']}) AS g
RETURN g.graphName AS graphe, g.nodeCount AS noeuds, g.relationshipCount AS relations;

// @name: projeter_instantane_hetero
// Instantané hétérogène pondéré : LIKES (poids 1) et relations de contenu (poids $wContent)
// des films disponibles avant $t. Une personne à la fois actrice et réalisatrice d'un
// film n'y est reliée qu'une fois.
CALL {
  MATCH (s:User)-[l:LIKES]->(t:Movie)
  WHERE l.ts < $t
  RETURN s, t, 'LIKES' AS type, 1.0 AS w
  UNION ALL
  MATCH (s:Movie)-[:IN_GENRE]->(t:Genre)
  WHERE s.availableFrom < $t
  RETURN s, t, 'IN_GENRE' AS type, $wContent AS w
  UNION ALL
  MATCH (s:Person)-[:ACTED_IN|DIRECTED]->(t:Movie)
  WHERE t.availableFrom < $t
  WITH DISTINCT s, t
  RETURN s, t, 'WORKED_ON' AS type, $wContent AS w
}
WITH gds.graph.project($graph, s, t,
       {relationshipType: type, relationshipProperties: {weight: w}},
       {undirectedRelationshipTypes: ['*']}) AS g
RETURN g.graphName AS graphe, g.nodeCount AS noeuds, g.relationshipCount AS relations;

// @name: fastrp_noeuds
// Plongements FastRP de quelques noeuds. $config = paramètres de gds.fastRP.stream.
CALL gds.fastRP.stream($graph, $config)
YIELD nodeId, embedding
WITH gds.util.asNode(nodeId) AS n, embedding
WHERE (n:User AND n.userId IN $userIds) OR (n:Movie AND n.movieId IN $movieIds)
RETURN CASE WHEN n:User THEN 'User' ELSE 'Movie' END AS label,
       coalesce(n.userId, n.movieId) AS key, embedding;

// @name: supprimer_graphe
CALL gds.graph.drop($graph, false) YIELD graphName
RETURN graphName;

// @name: adamic_adar_films
// Fonction topologique native : Adamic-Adar entre deux films (utilisateurs communs).
// Attention : elle lit la base entière et ignore l'instant de prédiction.
MATCH (a:Movie {movieId: $movieA}), (b:Movie {movieId: $movieB})
RETURN a.title AS filmA, b.title AS filmB,
       gds.alpha.linkprediction.adamicAdar(a, b, {relationshipQuery: 'LIKES'}) AS adamicAdar,
       gds.alpha.linkprediction.commonNeighbors(a, b, {relationshipQuery: 'LIKES'}) AS voisinsCommuns;

// ---- Pipeline natif de prédiction de liens (FastRP + régression logistique) ---------

// @name: pipeline_creer
CALL gds.beta.pipeline.linkPrediction.create($pipeline) YIELD name
RETURN name;

// @name: pipeline_fastrp
CALL gds.beta.pipeline.linkPrediction.addNodeProperty($pipeline, 'fastRP', {
  mutateProperty: 'embedding', embeddingDimension: 128,
  iterationWeights: [0.0, 1.0, 1.0], normalizationStrength: 0.5, randomSeed: 42
}) YIELD nodePropertySteps
RETURN size(nodePropertySteps) AS etapes;

// @name: pipeline_feature
CALL gds.beta.pipeline.linkPrediction.addFeature($pipeline, 'hadamard', {nodeProperties: ['embedding']})
YIELD featureSteps
RETURN size(featureSteps) AS features;

// @name: pipeline_split
// Découpage ALÉATOIRE des relations (propre à GDS) : il ne respecte pas le temps.
CALL gds.beta.pipeline.linkPrediction.configureSplit($pipeline, {
  testFraction: 0.1, trainFraction: 0.3, validationFolds: 3, negativeSamplingRatio: 1.0
}) YIELD splitConfig
RETURN splitConfig;

// @name: pipeline_regression
CALL gds.beta.pipeline.linkPrediction.addLogisticRegression($pipeline, {penalty: 0.01, maxEpochs: 200})
YIELD parameterSpace
RETURN size(parameterSpace.LogisticRegression) AS candidats;

// @name: pipeline_entrainer
CALL gds.beta.pipeline.linkPrediction.train($graph, {
  pipeline: $pipeline, modelName: $model, targetRelationshipType: 'LIKES',
  sourceNodeLabel: 'User', targetNodeLabel: 'Movie', metrics: ['AUCPR'], randomSeed: 42
}) YIELD trainMillis, modelInfo
RETURN trainMillis,
       modelInfo.metrics.AUCPR.train.avg AS aucprEntrainement,
       modelInfo.metrics.AUCPR.validation.avg AS aucprValidation,
       modelInfo.metrics.AUCPR.test AS aucprTest;

// @name: pipeline_supprimer_modele
CALL gds.model.drop($model, false) YIELD modelName
RETURN modelName;

// @name: pipeline_supprimer
CALL gds.pipeline.drop($pipeline, false) YIELD pipelineName
RETURN pipelineName;
