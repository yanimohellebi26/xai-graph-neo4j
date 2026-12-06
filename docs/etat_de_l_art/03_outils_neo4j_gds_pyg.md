# 03 — Outils : Neo4j 5.26 + GDS 2.13, pilotes Python, PyTorch Geometric (aide-mémoire vérifié)

> **Date de vérification : 2026-12-03.** Chaque nom de procédure, paramètre, valeur par défaut et URL ci-dessous a été recopié d'une page officielle récupérée ce jour-là ; l'URL de la page est donnée à côté (« Source : … »).
>
> Conventions de lecture :
> - `(non verifie)` : non confirmé par une page officielle récupérée — à tester avant de s'y fier ;
> - **(observé)** : constaté par requête HTTP directe ou lecture d'un fichier officiel (tarball, `versions.json`, code source), et non par une page de documentation ;
> - **(exemple adapté)** : exemple écrit pour le projet à partir de la syntaxe vérifiée, **non exécuté** ;
> - les blocs « Syntaxe » et les citations sont recopiés tels quels (anglais conservé).
>
> Rien n'a été installé ni démarré pour produire ce document (aucun conteneur Docker, aucun serveur Neo4j) : tout ce qui relève du comportement à l'exécution est donc marqué `(non verifie)`.

## Versions retenues

| Composant | Version retenue | Preuve |
|---|---|---|
| Neo4j | **5.26.34** Community (dernier patch de la 5.26 LTS au 2026-12-03) | la doc 5 cite `neo4j-enterprise-5.26.34-unix.tar.gz` et `neo4j:5.26.34` ; **(observé)** `HEAD https://dist.neo4j.org/neo4j-community-5.26.34-unix.tar.gz` → 200, `…-5.26.35-…` → 404 |
| GDS | **2.13.15** (série 2.13 = seule série compatible Neo4j 5.26) | table de compatibilité officielle + **(observé)** `https://graphdatascience.ninja/versions.json` : `5.26.34 → 2.13.15` |
| Java | 17 ou 21 (21 recommandé par Neo4j) | https://neo4j.com/docs/operations-manual/5/installation/requirements/ |
| Pilote Python `neo4j` | 5.28.x (`pip install neo4j~=5.28`) | https://neo4j.com/docs/python-manual/5/install/ ; **(observé)** PyPI : 5.28.8 (2026-10-15) est le dernier 5.x, la branche courante est 6.4.1 |
| Client `graphdatascience` | **2.4** (API snake_case) ou **1.22** (dernière 1.x, API camelCase « classique ») | https://neo4j.com/docs/graph-data-science-client/current/installation/ ; **(observé)** PyPI : 2.4 (2026-11-19), 1.22 (2026-06-04) |
| PyTorch Geometric | 2.8.1 sur PyPI (2026-10-12) ; la doc « stable » affiche `2.8.0.post1` | **(observé)** https://pypi.org/pypi/torch-geometric/json ; https://pytorch-geometric.readthedocs.io/en/stable/ |

## 0. Pièges principaux (résumé)

1. **La doc GDS `current` n'est pas la bonne** : `…/graph-data-science/current/…` documente GDS **2026.10**. Pour Neo4j 5.26 il faut lire `https://neo4j.com/docs/graph-data-science/2.13/…`. Différences constatées : en 2026.x le jar GDS est livré dans le répertoire `products` du serveur (pas en 5.26, cf. point 3) ; le changelog 2026.10 cite un `gds.beta.pipeline.linkPrediction.predict.write` qui ne figure pas dans la référence 2.13.
2. **Le patch GDS dépend du patch Neo4j** : `versions.json` associe chaque `5.26.x` à un `2.13.y` précis (5.26.34 → 2.13.15). Le lien donné par la doc 2.13 (`2.13.9.zip`) et les releases GitHub (dernière 2.13 = 2.13.4) sont en retard.
3. **Le tarball Community 5.26.34 ne contient pas GDS** (`products/` ne contient que `neo4j-genai-plugin` et `neo4j-fleet-management-plugin`) : il faut télécharger le jar séparément.
4. **Client `graphdatascience` 2.x = rupture d'API** (2.0 sorti le 2026-09-18) : `gds.graph.project` → `gds.graph.project.native`, `gds.fastRP.stream` → `gds.fast_rp.stream`, `gds.beta.pipeline.linkPrediction.create` → `gds.pipeline.link_prediction.create`. Pour garder l'API camelCase, épingler `graphdatascience==1.22`.
5. **Pipeline de prédiction de liens GDS** : découpage **aléatoire** (pas temporel), relation cible obligatoirement **UNDIRECTED**, aucune option documentée pour noter une liste donnée de paires, catalogue de modèles limité à **3** modèles en édition Community, concurrence limitée à **4**.
6. **Fonctions topologiques (`gds.alpha.linkprediction.*`)** : tier alpha, elles travaillent sur les nœuds de la **base** (pas sur un graphe projeté).
7. **Dump** : `neo4j-admin database load` cherche un fichier nommé `<database>.dump` ; en Community il n'y a qu'une base utilisateur (`neo4j`) et pas de format `block` → prendre `recommendations-5.26.dump` (format `aligned`). La commande du README du dépôt (`--from …`) est obsolète.
8. **`neo4j.conf`** : validation stricte par défaut, un doublon de clé empêche le démarrage (sauf `server.jvm.additional`).
9. **Variables d'environnement Docker** : `_` s'écrit `__` (`NEO4J_server_memory_heap_max__size`) ; un exemple de la doc Docker ne respecte pas sa propre règle.
10. **PyG** : `PGExplainer` ne supporte **pas** `task_level='edge'` ; `CaptumExplainer` exige `return_type='probs'` en classification binaire.
11. **Jeu de données** : `userId`, `movieId`, `imdbId`, `tmdbId` sont des **chaînes** ; GDS ne projette que des propriétés `Integer`, `Float`, `List of Integer`, `List of Float`.
12. **Le manuel Cypher « 5 » contient des ajouts postérieurs à 5.26** (ex. `ON ERROR RETRY`, « Introduced in 2025.03 ») : vérifier la mention « Introduced in … » de chaque fonctionnalité.

---

## 1. Compatibilité des versions

### 1.1 Table officielle Neo4j ↔ GDS

Extraits recopiés des deux pages (colonnes « Neo4j version » / « Neo4j Graph Data Science ») :

| Neo4j version | Neo4j Graph Data Science | Page |
|---|---|---|
| `2026.10.0` | `2026.10` | current |
| `2025.01` | `2.14` | current |
| **`5.26`** | **`2.13`** | current **et** 2.13 |
| `5.25` | `2.12` | 2.13 |
| `5.24` | `2.12`, `2.11`, `2.10` | 2.13 |
| `4.4.9` or later | `2.6` | current et 2.13 |

> « In general, the latest version of GDS supports the latest version of Neo4j and vice versa. […] If your version of GDS or Neo4j is not listed in the matrix, you should upgrade. »

Sources : https://neo4j.com/docs/graph-data-science/current/installation/supported-neo4j-versions/ (page 2026.10) et https://neo4j.com/docs/graph-data-science/2.13/installation/supported-neo4j-versions/

Conclusion : **seule la série GDS 2.13 supporte Neo4j 5.26**.

### 1.2 Correspondance au niveau patch (observé)

**(observé)** `https://graphdatascience.ninja/versions.json` (fichier utilisé par l'image Docker officielle, cf. §9.5) contient une entrée par patch Neo4j. Entrée pour 5.26.34, recopiée :

```json
{"neo4jVersion":"5.26.34","version":"2.13.15","downloadUrl":"https://graphdatascience.ninja/neo4j-graph-data-science-2.13.15.jar","config":{"+:dbms.security.procedures.unrestricted":["gds.*"]},"neo4j":"5.26.34","jar":"https://graphdatascience.ninja/neo4j-graph-data-science-2.13.15.jar"}
```

| Neo4j 5.26.x | GDS |
|---|---|
| 5.26.0 – 5.26.3 | 2.13.2 |
| 5.26.4 | 2.13.3 |
| 5.26.5 – 5.26.8 | 2.13.4 |
| 5.26.9 – 5.26.10 | 2.13.5 |
| 5.26.11 | 2.13.6 |
| 5.26.12 – 5.26.20 | 2.13.7 |
| 5.26.22 – 5.26.23 | 2.13.8 (aucune entrée pour 5.26.21) |
| 5.26.24 – 5.26.25 | 2.13.9 |
| 5.26.26 – 5.26.27 | 2.13.10 |
| 5.26.28 | 2.13.11 |
| 5.26.29 – 5.26.30 | 2.13.12 |
| 5.26.31 | 2.13.13 |
| 5.26.32 | 2.13.14 |
| **5.26.33 – 5.26.34** | **2.13.15** |

`(non verifie)` : qu'un autre couple (p. ex. GDS 2.13.4 sur Neo4j 5.26.34) fonctionne ou échoue. Par prudence, utiliser exactement le couple de `versions.json`.

### 1.3 URLs de téléchargement

| Fichier | URL | Vérification (observé, requête `HEAD` du 2026-12-03) |
|---|---|---|
| jar GDS 2.13.15 | `https://graphdatascience.ninja/neo4j-graph-data-science-2.13.15.jar` | 200, 65 771 848 octets, `Last-Modified: 06 Nov 2026` |
| zip GDS 2.13.15 | `https://graphdatascience.ninja/neo4j-graph-data-science-2.13.15.zip` | 200, 57 892 505 octets |
| GDS 2.13.16 | `…-2.13.16.jar` | 403 (n'existe pas) |
| zip cité par la doc 2.13 | `https://graphdatascience.ninja/neo4j-graph-data-science-2.13.9.zip` | 200 (mais 2.13.9 correspond à Neo4j 5.26.24–25) |
| release GitHub 2.13.4 | `https://github.com/neo4j/graph-data-science/releases/download/2.13.4/neo4j-graph-data-science-2.13.4.jar` (et `.zip`) | 200, 64 058 557 octets |
| release GitHub 2.13.15 | `https://github.com/neo4j/graph-data-science/releases/download/2.13.15/…` | **404** |
| tarball Neo4j Community | `https://dist.neo4j.org/neo4j-community-5.26.34-unix.tar.gz` | 200, 139 661 386 octets |

- **(observé)** via l'API GitHub : les seules releases `2.13.*` du dépôt `neo4j/graph-data-science` sont `2.13.1`, `2.13.2` et `2.13.4`. La dernière 2.13 n'est donc **pas** sur GitHub ; elle n'est distribuée que par `graphdatascience.ninja` (et, d'après la doc, par le Deployment Center).
- La doc 2.13 renvoie au « Neo4j Deployment Center » : https://neo4j.com/deployment-center/#gds-tab — contenu de cette page `(non verifie)` (page non récupérée).
- Procédure d'installation documentée (2.13) : décompresser, déplacer `neo4j-graph-data-science-[version].jar` dans `$NEO4J_HOME/plugins`, ajouter `dbms.security.procedures.unrestricted=gds.*` dans `$NEO4J_HOME/conf/neo4j.conf`, n'ajouter `dbms.security.procedures.allowlist=gds.*` **que si** l'allowlist est déjà activée, puis redémarrer. Source : https://neo4j.com/docs/graph-data-science/2.13/installation/neo4j-server/
- À ne pas confondre avec la page `current` (2026.10), qui dit : « For both the Neo4j Enterprise Edition and Neo4j Community Edition, you will find the GDS plugin bundled within the Neo4j Server distribution. […] The GDS plugin is located in the `products` directory. » (https://neo4j.com/docs/graph-data-science/current/installation/neo4j-server/). Pour 5.26.34 Community, le répertoire `products/` du tarball ne contient **pas** GDS (**observé**, §10.1) ; le manuel d'exploitation 5 le prévoit : « If your Neo4j CE installation does not include the bundled GDS plugin, check the Neo4j Graph Data Science Library Manual → Supported Neo4j versions to find your matching GDS library version and download it separately. » (https://neo4j.com/docs/operations-manual/5/configuration/plugins/).

### 1.4 Java requis par Neo4j 5.26

Table « Neo4j version and JVM requirements », recopiée :

| Neo4j Version | JVM compliancy |
|---|---|
| 5.x | Java SE 17 Platform Specification |
| 5.14 | Java SE 17 and Java SE 21 Platform Specification |
| **5.26 LTS** | **Java SE 17 and Java SE 21 Platform Specification** |

> « The Neo4j 5.26 LTS is the last version that uses the Java SE 17 Platform. It is recommended to move to Java SE 21, which is supported in Neo4j 5.14 onwards. »
>
> « It is required to have a pre-installed, compatible Java Virtual Machine (JVM) to run a Neo4j instance. The minimum requirement is Java Runtime Environment (JRE). »

JDK supportés sur Ubuntu (Server 22.04/24.04, Desktop 22.04/24.04) : « OpenJDK 17/21, OracleJDK 17/21, and ZuluJDK 17/21 ».

Source : https://neo4j.com/docs/operations-manual/5/installation/requirements/

`(non verifie)` : la doc GDS 2.13 (« System Requirements ») ne mentionne aucune contrainte Java propre à GDS.

### 1.5 Limitations de GDS en édition Community

Section « Editions », recopiée :

> « By default, GDS will operate as the Community Edition. […]
> The open source Community Edition:
> - Includes all algorithms.
> - Limits the catalog operations to manage graphs and models. Unavailable operations are listed under the Enterprise Edition below.
> - **Limits the concurrency to maximum 4 CPU cores.**
> - **Limits the capacity of the model catalog to 3 models.** »

Réservé à l'édition Enterprise (même page) : exécution sur un nombre quelconque de cœurs ; écritures GDS dans un cluster ; supervision de capacité/charge ; sauvegarde/restauration de graphes ; import/export Apache Arrow ; nombre illimité de modèles ; publication de modèles ; persistance des modèles sur disque ; implémentation de graphe optimisée ; configuration des « defaults and limits ».

Source : https://neo4j.com/docs/graph-data-science/2.13/introduction/

Compléments :
- « The default concurrency used for most operations in the Graph Data Science library is 4. » ; « Neo4j Graph Data Science Library - Community Edition (GDS CE) : The maximum concurrency in the library is limited to 4. » ; « The maximum concurrency limit in the graph data science library is not set based on your edition of the Neo4j database. » — https://neo4j.com/docs/graph-data-science/2.13/installation/System-requirements/
- Procédures marquées « Enterprise Edition » dans la référence : `gds.model.store`, `gds.model.load`, `gds.model.delete`, `gds.model.publish` (donc l'option d'entraînement `storeModelToDisk` aussi). Disponibles partout : `gds.model.list`, `gds.model.exists`, `gds.model.drop`, `gds.pipeline.list`, `gds.pipeline.exists`, `gds.pipeline.drop`. — https://neo4j.com/docs/graph-data-science/2.13/operations-reference/machine-learning-references/
- Conséquence pratique (déduction, comportement `(non verifie)` par exécution) : la persistance sur disque étant réservée à l'édition Enterprise, un modèle entraîné en Community est perdu au redémarrage du serveur ; et il faut faire `CALL gds.model.drop('nom')` avant d'entraîner un 4ᵉ modèle.

### 1.6 Limitations de Neo4j Community utiles au projet

Table « Community Edition vs Enterprise Edition key features » (les cases cochées ont été lues dans le HTML) :

| Fonctionnalité | Community | Enterprise |
|---|---|---|
| Standard and Aligned store format | oui | oui |
| Block format (GA from 5.16) | **non** | oui |
| Slotted Cypher runtime | oui | oui |
| Pipelined Cypher runtime | **non** | oui |
| Parallel Cypher runtime (5.13) | **non** | oui |
| Support for Neo4j Graph Data Science Community Edition | oui | oui |
| Property uniqueness constraints | oui | oui |
| Property existence / type / key constraints | **non** | oui |
| Multiple databases (beyond the `system` and default databases) | **non** | oui |

Source : https://neo4j.com/docs/operations-manual/5/introduction/ — et « `aligned` is the default format for Community Edition » : https://neo4j.com/docs/operations-manual/5/database-internals/store-formats/

### 1.7 Vérifier l'installation de GDS

```cypher
RETURN gds.version();
CALL gds.list();
```

Source : https://neo4j.com/docs/graph-data-science/2.13/installation/ (la même page indique `RETURN gds.isLicensed();` pour l'édition Enterprise).

Licence : « OpenGDS is licensed under the GNU Public License version 3.0. » — README du dépôt, branche `2.13` : https://github.com/neo4j/graph-data-science

---

## 2. Projection de graphes (catalogue GDS)

Cycle de vie (identique pour les deux types de projection) :

> « Projected graphs reside in memory (in the graph catalog) until any of the following happens: The graph is dropped with the `gds.graph.drop` procedure. / The Neo4j database from which the graph was projected is stopped or dropped. / The Neo4j DBMS is stopped. »

Types de propriétés supportés dans un graphe projeté : « The property type is either `Integer`, `Float`, `List of Integer` or `List of Float`. » (https://neo4j.com/docs/graph-data-science/2.13/management-ops/graph-list/) → les propriétés chaîne (`title`, `userId`, `movieId`…) ne sont pas projetables ; on revient à la base avec `gds.util.asNode(nodeId)`.

### 2.1 Projection native — `gds.graph.project` (procédure)

Syntaxe :

```cypher
CALL gds.graph.project(
  graphName: String,
  nodeProjection: String or List or Map,
  relationshipProjection: String or List or Map,
  configuration: Map
) YIELD
  graphName: String,
  nodeProjection: Map,
  nodeCount: Integer,
  relationshipProjection: Map,
  relationshipCount: Integer,
  projectMillis: Integer
```

Configuration :

| Name | Type | Default | Description |
|---|---|---|---|
| readConcurrency | Integer | 4 | The number of concurrent threads used for creating the graph. |
| nodeProperties | String, List or Map | {} | The node properties to load from nodes that match any of the labels specified in `nodeProjection`. |
| relationshipProperties | String, List or Map | {} | The relationship properties to load from relationships that match any of the types specified in `relationshipProjection`. |
| validateRelationships | Boolean | false | Whether to throw an error if the `relationshipProjection` includes relationships between nodes not part of the `nodeProjection`. |
| jobId | String | Generated internally | An ID that can be provided to more easily track the projection's progress. |

**Projection de nœuds** : une chaîne (`<label>` ou `*`), une liste de labels, ou une map :

```
{
    <projected_label_1>: {
        label: <label_1>,                        // défaut : même nom que le label projeté
        properties: <prop_1>                     // ou [<prop_1>, <prop_2>, ...] ou map ci-dessous ; défaut : map vide
    },
    <projected_label_3>: {
        label: <label_3>,
        properties: {
            <projected_prop_1>: {
                property: <prop_1>,              // défaut : même nom
                defaultValue: <default_1>        // défaut : valeur de repli selon le type
            }
        }
    }
}
```

**Projection de relations** : une chaîne (`<type>` ou `*`), une liste de types, ou une map :

```
{
    <projected_type_1>: {
        type: <type_1>,                          // défaut : même nom que le type projeté
        orientation: <orientation_1>,            // NATURAL (défaut) | UNDIRECTED | REVERSE
        aggregation: <aggregation_1>,            // NONE (défaut) | SINGLE | COUNT | MIN | MAX | SUM
        properties: <prop_1>                     // ou liste, ou map ci-dessous ; défaut : map vide
    },
    <projected_type_3>: {
        type: <type_3>,
        orientation: <orientation_3>,
        aggregation: <aggregation_3>,
        properties: {
            <projected_prop_1>: {
                property: <prop_1>,              // défaut : même nom
                defaultValue: <default_1>,       // défaut : Double.NaN
                aggregation: <aggregation_1>     // NONE (défaut) | SINGLE | COUNT | MIN | MAX | SUM
            }
        }
    }
}
```

Notes de la doc :
- « When specified as a string or a list, the projection does not include any node [/relationship] properties. »
- « The wildcard form does not retain the labels on the projected nodes. » (idem pour les types de relations)
- « All relationships with any of the specified relationship types, and whose endpoint nodes are included in the node projection, are projected into the GDS graph. The `validateRelationships` configuration parameter controls whether to fail or silently discard relationships whose endpoint nodes are not included in the node projection. »
- « Projecting the `KNOWS` relationships `UNDIRECTED`, loads each relationship in both directions. » (le `relationshipCount` double.)

Exemples de la doc :

```cypher
CALL gds.graph.project(
  'undirectedKnows',
  'Person',
  {KNOWS: {orientation: 'UNDIRECTED'}}
)
YIELD graphName AS graph, relationshipProjection AS knowsProjection, nodeCount AS nodes, relationshipCount AS rels
```

```cypher
CALL gds.graph.project(
  'readWithProperties',
  ['Person', 'Book'],
  { READ: { properties: "numberOfPages" } }
)
```

```cypher
CALL gds.graph.project(
  'graphWithProperties',
  {
    Person: {properties: 'age'},
    Book: {properties: {price: {defaultValue: 5.0}}}
  },
  ['KNOWS', 'READ'],
  {nodeProperties: 'ratings'}
)
```

Source : https://neo4j.com/docs/graph-data-science/2.13/management-ops/graph-creation/graph-project/

Projection du graphe biparti du projet — c'est exactement celle du **guide officiel du jeu de données** (`documentation/recommendations.adoc`, section « Calculating KNN with GDS », cf. §8.1) :

```cypher
CALL gds.graph.project(
	'ratings',
    ['User', 'Movie'],
    {
    	RATED: {
        	orientation: 'UNDIRECTED',
            properties: 'rating'
        }
    }
)
```

### 2.2 Projection Cypher — fonction d'agrégation `gds.graph.project`

> « A Cypher projection is an aggregation function over the relationships that are being projected; as such, it returns an object containing information on the projected graph. »

Syntaxe (même nom que la procédure native, mais appelée dans `RETURN`/`WITH`) :

```cypher
RETURN gds.graph.project(
    graphName: String,
    sourceNode: Node or Integer,
    targetNode: Node or Integer,
    dataConfig: Map,
    configuration: Map
) YIELD
    graphName: String,
    nodeCount: Integer,
    relationshipCount: Integer,
    projectMillis: Integer,
    query: String,
    configuration: Map
```

`graphName` et `sourceNode` obligatoires ; `targetNode` peut être `null` (nœud non connecté, p. ex. après `OPTIONAL MATCH`).

`dataConfig` :

| Name | Type | Default | Description |
|---|---|---|---|
| sourceNodeProperties | Map | {} | The properties of the source node. |
| targetNodeProperties | Map | {} | The properties of the target node. |
| sourceNodeLabels | List of String or String | [] | The label(s) of the source node. |
| targetNodeLabels | List of String or String | [] | The label(s) of the target node. |
| relationshipProperties | Map | {} | The properties of the relationship. |
| relationshipType | String | '*' | The type of the relationship. |

`configuration` :

| Name | Type | Default | Description |
|---|---|---|---|
| readConcurrency | Integer | 4 | The number of concurrent threads used for creating the graph. |
| undirectedRelationshipTypes | List of String | [] | Declare a number of relationship types as undirected. […] `*` can be used to declare all relationship types as undirected. |
| inverseIndexedRelationshipTypes | List of String | [] | Declare a number of relationship types which will also be indexed in inverse direction. `*` can be used […]. |

Points de vigilance documentés :
- « If a node occurs multiple times, the node properties and labels of the first occurrence will be used for the projection. »
- `sourceNodeLabels`/`targetNodeLabels` acceptent une liste (`labels(s)`), une chaîne, `true` (= `labels(s)`) ou `false`.
- « By default, GDS preserves the parallel relationships. » ; pour dédupliquer : `DISTINCT` ou agrégation (`count(r)`) avant la projection.
- Le runtime parallèle (`CYPHER runtime=parallel`) n'existe qu'en Enterprise.

Exemples de la doc :

```cypher
MATCH (source:Person)-[r:KNOWS]->(target:Person)
WITH gds.graph.project('persons', source, target) AS g
RETURN g.graphName AS graph, g.nodeCount AS nodes, g.relationshipCount AS rels
```

```cypher
MATCH (source)
WHERE source:Person OR source:Book
OPTIONAL MATCH (source)-[r:KNOWS|READ]->(target)
WHERE target:Person OR target:Book
WITH gds.graph.project(
  'personsAndBooks',
  source,
  target,
  {
    sourceNodeLabels: labels(source),
    targetNodeLabels: labels(target),
    relationshipType: type(r)
  }
) AS g
RETURN g.graphName AS graph, g.nodeCount AS nodes, g.relationshipCount AS rels
```

```cypher
MATCH (source)-[r:KNOWS|READ]->(target)
WHERE source:Book OR source:Person
WITH gds.graph.project(
  'graphWithUndirectedRelationships',
  source,
  target,
  {},
  {undirectedRelationshipTypes: ['*']}
) as g
RETURN g.graphName AS graph, g.nodeCount AS nodes, g.relationshipCount AS rels
```

```cypher
MATCH (source) OPTIONAL MATCH (source)-[r:READ]->(target)
WHERE r.numberOfPages IS NOT NULL
WITH gds.graph.project('existingNumberOfPages', source, target, { relationshipProperties: r { .numberOfPages } }) AS g
RETURN g.graphName AS graph, g.nodeCount AS nodes, g.relationshipCount AS rels
```

Propriétés de nœuds avec valeur par défaut : `sourceNodeProperties: source { age: coalesce(source.age, 18), .ratings }`.

Source : https://neo4j.com/docs/graph-data-science/2.13/management-ops/graph-creation/graph-project-cypher-projection/

**(exemple adapté)** graphe d'entraînement « temporel » (notes antérieures à une date) :

```cypher
MATCH (source:User)-[r:RATED]->(target:Movie)
WHERE r.timestamp < $cutoff
RETURN gds.graph.project(
  'ratings_train',
  source,
  target,
  {
    sourceNodeLabels: labels(source),
    targetNodeLabels: labels(target),
    relationshipType: 'RATED',
    relationshipProperties: r { .rating }
  },
  { undirectedRelationshipTypes: ['RATED'] }
)
```

### 2.3 Sous-graphe filtré — `gds.graph.filter` (tier Beta)

```cypher
CALL gds.graph.filter(
  graphName: String,
  fromGraphName: String,
  nodeFilter: String,
  relationshipFilter: String,
  configuration: Map
) YIELD
  graphName: String,
  fromGraphName: String,
  nodeFilter: String,
  relationshipFilter: String,
  nodeCount: Integer,
  relationshipCount: Integer,
  projectMillis: Integer
```

Configuration : `concurrency` (Integer, `4`), `jobId`, `parameters` (Map, `{}` — « A map of user-defined query parameters that are passed into the node and relationship filters »).

Règles des prédicats :
- `*` autorise tous les nœuds / toutes les relations.
- La variable de nœud est **toujours `n`**, celle de relation **toujours `r`**.
- Expressions : `n:Person`, `r:KNOWS`, `n.age`, `r.since` ; littéraux flottants, entiers, booléens (`TRUE`, `FALSE`).
- Opérateurs : `>`, `<`, `>=`, `<=`, `=`, `AND`, `OR`, `XOR`, `IS NOT` (la page affiche `⇐` à la place de `<=`, défaut de rendu).
- Fonction `degree()` : `degree() > 42`, `degree('Foo', 'Bar') > 42`.
- « A relationship is contained in the subgraph if the relationship filter evaluates to `true` and its source and target nodes are contained in the subgraph. »

Exemples de la doc :

```cypher
CALL gds.graph.filter(
  'teenagers',
  'social-graph',
  'n.age > 13 AND n.age <= 18',
  'r.since >= 2012.0'
)
YIELD graphName, fromGraphName, nodeCount, relationshipCount
```

```cypher
CALL gds.graph.filter(
  'teenagers-books',
  'social-graph',
  'n:Book OR (n:Person AND n.age > 18)',
  'r:READS'
)
```

```cypher
CALL gds.graph.filter(
  'teenagers-parameterized',
  'social-graph',
  'n.age > $lower AND n.age <= $upper',
  '*',
  { parameters: { lower: 13, upper: 18 } }
)
```

Source : https://neo4j.com/docs/graph-data-science/2.13/management-ops/graph-creation/graph-filter/

### 2.4 `gds.graph.drop` et `gds.graph.list`

```cypher
CALL gds.graph.drop(
  graphName: String,
  failIfMissing: Boolean,
  dbName: String,
  username: String
) YIELD
  graphName, database, databaseLocation, configuration, nodeCount, relationshipCount,
  schema, schemaWithOrientation, density, creationTime, modificationTime, sizeInBytes, memoryUsage
```

`failIfMissing` vaut `true` par défaut ; `CALL gds.graph.drop('my-fictive-graph', false) YIELD graphName;` ne lève pas d'erreur si le graphe n'existe pas. Source : https://neo4j.com/docs/graph-data-science/2.13/management-ops/graph-drop/

```cypher
CALL gds.graph.list(
  graphName: String
) YIELD
  graphName, database, databaseLocation, configuration, nodeCount, relationshipCount,
  schema, schemaWithOrientation, degreeDistribution, density, creationTime, modificationTime,
  sizeInBytes, memoryUsage
```

- `graphName` optionnel (sans nom : tous les graphes).
- « The `degreeDistribution` field can be fairly time-consuming to compute for larger graphs. […] To avoid computing the degree distribution, specify a `YIELD` clause that omits it. »
- `relationshipCount` compte les relations **orientées** (un type `UNDIRECTED` compte double).

Source : https://neo4j.com/docs/graph-data-science/2.13/management-ops/graph-list/

### 2.5 Lire, muter, écrire des propriétés

Modes d'exécution d'un algorithme (https://neo4j.com/docs/graph-data-science/2.13/common-usage/running-algos/) :

| Mode | Effet |
|---|---|
| `stream` | renvoie les résultats ligne par ligne, sans effet de bord |
| `stats` | une ligne de statistiques, aucune modification |
| `mutate` | écrit le résultat **dans le graphe projeté** (« the specified `mutateProperty` value must not exist in the projected graph beforehand ») |
| `write` | écrit le résultat **dans la base Neo4j** (« This is the only execution mode that will attempt to make modifications to the Neo4j database ») |

Paramètres communs : `concurrency` (défaut 4), `nodeLabels`, `relationshipTypes`, `relationshipWeightProperty`, `maxIterations`, `tolerance`, `seedProperty`, `writeProperty`, `writeConcurrency`, `jobId`, `logProgress`.

Il n'existe pas de procédure « mutate node property » autonome : on **mute** via le mode `mutate` d'un algorithme (paramètre `mutateProperty`).

**Lire (stream)** — https://neo4j.com/docs/graph-data-science/2.13/management-ops/graph-reads/graph-stream-nodes/

```cypher
CALL gds.graph.nodeProperty.stream(
    graphName: String,
    nodeProperties: String,
    nodeLabels: String or List of Strings,
    configuration: Map
)
YIELD nodeId: Integer, propertyValue: Integer or Float or List of Integer or List of Float, nodeLabels: List of Strings

CALL gds.graph.nodeProperties.stream(
    graphName: String,
    nodeProperties: String or List of Strings,
    nodeLabels: String or List of Strings,
    configuration: Map
)
YIELD nodeId: Integer, nodeProperty: String, propertyValue: Integer or Float or List of Integer or List of Float, nodeLabels: List of Strings
```

Configuration : `concurrency` (4), `listNodeLabels` (Boolean, `false`). Exemple :

```cypher
CALL gds.graph.nodeProperty.stream('socialGraph', 'score')
YIELD nodeId, propertyValue
RETURN gds.util.asNode(nodeId).name AS name, propertyValue AS score
ORDER BY score DESC
```

Fonction d'accès unitaire : `gds.util.nodeProperty(graphName: String, nodeId: Node or Integer, propertyKey: String, nodeLabel: String)` (renvoie `null` si la valeur manque).

**Écrire dans Neo4j** — https://neo4j.com/docs/graph-data-science/2.13/management-ops/graph-write-to-neo4j/write-back-to-nodes/

```cypher
CALL gds.graph.nodeProperties.write(
    graphName: String,
    nodeProperties: String or Map of Strings or List of Strings and/or Maps of Strings,
    nodeLabels: String or List of Strings,
    configuration: Map
)
YIELD writeMillis: Integer, propertiesWritten: Integer, graphName: String, nodeProperties: String or List of String, configuration: Map

CALL gds.graph.nodeLabel.write(
    graphName: String,
    nodeLabel: String,
    configuration: Map
)
YIELD writeMillis, nodeLabelsWritten, nodeLabel, graphName, nodeCount, configuration
```

Exemples : `CALL gds.graph.nodeProperties.write('socialGraph', ['age', {score: 'writtenScore'}])` (renommage) ; `CALL gds.graph.nodeLabel.write('socialGraph', 'Reader', { nodeFilter: 'n.score > 0.0' })`.

**Relations** :

```cypher
CALL gds.graph.relationships.stream(graphName: String, relationshipTypes: String or List of Strings, configuration: Map)
YIELD sourceNodeId: Integer, targetNodeId: Integer, relationshipType: String

CALL gds.graph.relationshipProperty.stream(graphName: String, relationshipProperty: String, relationshipTypes: String or List of Strings, configuration: Map)
YIELD sourceNodeId, targetNodeId, relationshipType, propertyValue: Integer or Float

CALL gds.graph.relationshipProperties.stream(graphName: String, relationshipProperties: List of String, relationshipTypes: String or List of Strings, configuration: Map)
YIELD sourceNodeId, targetNodeId, relationshipType, relationshipProperty, propertyValue

CALL gds.graph.relationship.write(graphName: String, relationshipType: String, relationshipProperty: String, configuration: Map)
YIELD writeMillis, graphName, relationshipType, relationshipsWritten, relationshipProperty, propertiesWritten, configuration
```

Sources : https://neo4j.com/docs/graph-data-science/2.13/management-ops/graph-reads/graph-stream-relationships/ et https://neo4j.com/docs/graph-data-science/2.13/management-ops/graph-write-to-neo4j/write-back-relationships/ (« By default, no relationship properties will be written. »)

**Supprimer / convertir** :

```cypher
CALL gds.graph.nodeProperties.drop(graphName: String, nodeProperties: String or List of Strings, configuration: Map)
YIELD propertiesRemoved, graphName, nodeProperties

CALL gds.graph.relationships.drop(graphName: String, relationshipType: String)
YIELD graphName, relationshipType, deletedRelationships, deletedProperties

CALL gds.graph.relationships.toUndirected(graphName: String, configuration: Map)   // tier Beta
YIELD inputRelationships, relationshipsWritten, mutateMillis, postProcessingMillis, preProcessingMillis, computeMillis, configuration
// configuration : relationshipType (obligatoire), mutateRelationshipType (obligatoire), aggregation (NONE), concurrency (4)
```

Sources : https://neo4j.com/docs/graph-data-science/2.13/management-ops/graph-update/dropping-parts/ et https://neo4j.com/docs/graph-data-science/2.13/management-ops/graph-update/to-undirected/ (« some algorithms such as Triangle Count and Link Prediction expect undirected relationships »).

**Fonctions utilitaires** : `gds.util.asNode(nodeId: Number)`, `gds.util.asNodes(nodeIds: List of Number)`, `gds.util.isFinite(value: Number)`, `gds.util.NaN()` — https://neo4j.com/docs/graph-data-science/2.13/management-ops/utility-functions/

---

## 3. FastRP dans GDS

Source unique de la section : https://neo4j.com/docs/graph-data-science/2.13/machine-learning/node-embeddings/fastrp/

### 3.1 Procédures

`gds.fastRP.stream`, `gds.fastRP.stats`, `gds.fastRP.mutate`, `gds.fastRP.write` (et les variantes `.estimate` de chacune, cf. https://neo4j.com/docs/graph-data-science/2.13/operations-reference/machine-learning-references/).

```cypher
CALL gds.fastRP.stream(
  graphName: String,
  configuration: Map
) YIELD
  nodeId: Integer,
  embedding: List of Float

CALL gds.fastRP.mutate(
  graphName: String,
  configuration: Map
) YIELD
  nodeCount: Integer,
  nodePropertiesWritten: Integer,
  preProcessingMillis: Integer,
  computeMillis: Integer,
  mutateMillis: Integer,
  configuration: Map

CALL gds.fastRP.write(
  graphName: String,
  configuration: Map
) YIELD
  nodeCount: Integer,
  nodePropertiesWritten: Integer,
  preProcessingMillis: Integer,
  computeMillis: Integer,
  writeMillis: Integer,
  configuration: Map
```

Traits affichés : graphes dirigés et non dirigés, nœuds et relations hétérogènes (« allowed »), relations pondérées.

### 3.2 Paramètres (table « Configuration », mode stream)

| Name | Type | Default | Optional | Description |
|---|---|---|---|---|
| nodeLabels | List of String | `['*']` | yes | Filter the named graph using the given node labels. |
| relationshipTypes | List of String | `['*']` | yes | Filter the named graph using the given relationship types. |
| concurrency | Integer | `4` | yes | The number of concurrent threads used for running the algorithm. |
| jobId | String | Generated internally | yes | |
| logProgress | Boolean | `true` | yes | |
| propertyRatio | Float | `0.0` | yes | The desired ratio of the property embedding dimension to the total `embeddingDimension`. A positive value requires `featureProperties` to be non-empty. |
| featureProperties | List of String | `[]` | yes | The names of the node properties that should be used as input features. All property names must exist in the projected graph and be of type Float or List of Float. |
| **embeddingDimension** | Integer | `n/a` | **no** | The dimension of the computed node embeddings. Minimum value is 1. |
| iterationWeights | List of Float | `[0.0, 1.0, 1.0]` | yes | Contains a weight for each iteration. The weight controls how much the intermediate embedding from the iteration contributes to the final embedding. |
| nodeSelfInfluence | Float | `0.0` | yes | Controls for each node how much its initial random vector contributes to its final embedding. |
| normalizationStrength | Float | `0.0` | yes | The initial random vector for each node is scaled by its degree to the power of `normalizationStrength`. |
| randomSeed | Integer | `n/a` | yes | A random seed which is used for all randomness in computing the embeddings. |
| relationshipWeightProperty | String | `null` | yes | Name of the relationship property to use for weighted random projection. If unspecified, the algorithm runs unweighted. |

Paramètres supplémentaires : `mutateProperty` (String, obligatoire en mode `mutate` — « The node property in the GDS graph to which the embedding is written ») ; `writeProperty` (obligatoire en mode `write`).

Notes sous la table : « The number of iterations is equal to the length of `iterationWeights`. » ; « It is required that `iterationWeights` is non-empty or `nodeSelfInfluence` is non-zero. »

### 3.3 Ce que calcule l'algorithme (tel que documenté)

> « The FastRP algorithm initially assigns random vectors to all nodes using a technique called very sparse random projection. Starting with random vectors (node projections) and iteratively averaging over node neighborhoods, the algorithm constructs a sequence of intermediate embeddings e_n^(i) for each node n. »

Les deux formules sont des images dans la page ; leurs textes alternatifs sont « e n to the ith equals average of e m to the ith minus one » et « e n equals w zero times normalise r n plus sum from i equals 1 to k of w i times normalise e n to the ith », soit :

```
e_n^(i) = moyenne( e_m^(i-1) )   pour m parcourant les voisins de n ;  e_n^(0) = r_n  (vecteur aléatoire initial du nœud)

e_n = w_0 * normalise(r_n) + SOMME_{i=1..k}  w_i * normalise(e_n^(i))
```

> « where `normalize` is the function which divides a vector with its L2 norm, the value of `nodeSelfInfluence` is w_0, and the values of `iterationWeights` are w_1, w_2, …, w_k. »
>
> « Therefore, each node's embedding depends on a neighborhood of radius equal to the number of iterations. »

Récapitulatif par étape :

| Étape | Ce qui est documenté |
|---|---|
| Initialisation | vecteur aléatoire par nœud (« very sparse random projection »), mis à l'échelle par `degré^normalizationStrength` |
| Itération i | moyenne des embeddings intermédiaires des voisins à l'itération i−1 ; moyenne **pondérée** si `relationshipWeightProperty` est fourni (« compute weighted averages of the neighboring embeddings ») |
| Combinaison finale | somme des embeddings intermédiaires **normalisés L2**, pondérés par `iterationWeights` ; le vecteur initial normalisé est ajouté avec le poids `nodeSelfInfluence` |
| Propriétés de nœuds | les `propertyDimension = embeddingDimension * propertyRatio` dernières coordonnées du vecteur initial sont une combinaison linéaire de vecteurs aléatoires associés aux `featureProperties`, pondérée par les valeurs des propriétés du nœud |

Extensions par rapport à l'article original (liste de la doc) : propriétés de nœuds dans les vecteurs initiaux, paramètre `nodeSelfInfluence`, graphes dirigés, graphes pondérés.

### 3.4 Conseils de réglage documentés

- **Dimension** : « A typical value is a power of two in the range 128 - 1024. A value of at least 256 gives good results on graphs in the order of 10^5 nodes ».
- **`normalizationStrength`** : « Using a negative value will downplay the importance of high degree neighbors, while a positive value will instead increase their importance. » ; l'article original explore `[-1,0]`.
- **`iterationWeights`** : avec 1 itération, seuls les voisins directs comptent ; avec 2, voisins directs et de second degré, etc. « It is good to have at least one non-zero weight in an even and in an odd position. » ; « using at least a few iterations, for example three, is recommended ». Sur un graphe non dirigé, un nœud atteignable par un chemin de longueur `L` l'est aussi en `L+2k` ; un nœud « may reach back to itself on each even iteration ».
- **Orientation** : « The FastRP algorithm is designed to work with undirected graphs, and we expect this to be the best in most cases. »
- **`nodeSelfInfluence`** : utile si le graphe est peu connecté ou contient des nœuds isolés (« Isolated nodes combined with using `propertyRatio = 0.0` leads to embeddings that contain all zeros »).
- **Dans un pipeline ML** : « a value for the `randomSeed` configuration parameter must be provided when adding the FastRP node property step to the training pipeline » ; si `propertyRatio<1.0`, la graine dépend des identifiants des nœuds dans la base → le modèle ne doit être appliqué qu'à un graphe contenant essentiellement les mêmes nœuds ; avec graine fixée et `propertyRatio=1`, « FastRP is inductive ».
- **Remarque propre au projet (raisonnement, pas la doc)** : sur un graphe biparti User–Movie non dirigé, les itérations impaires agrègent le type de nœud opposé et les itérations paires le même type ; le défaut `[0.0, 1.0, 1.0]` couvre déjà une position impaire et une paire.

### 3.5 Exemples de la doc

```cypher
CALL gds.fastRP.stream('persons',
  {
    embeddingDimension: 4,
    randomSeed: 42
  }
)
YIELD nodeId, embedding

CALL gds.fastRP.mutate('persons', { embeddingDimension: 8, mutateProperty: 'fastrp-embedding' })
YIELD nodePropertiesWritten

CALL gds.fastRP.write('persons', { embeddingDimension: 8, writeProperty: 'fastrp-embedding' })
YIELD nodePropertiesWritten

CALL gds.fastRP.stream('persons', { embeddingDimension: 4, randomSeed: 42, relationshipWeightProperty: 'weight' })
YIELD nodeId, embedding

CALL gds.fastRP.stream('persons', {
    randomSeed: 42,
    embeddingDimension: 2,
    propertyRatio: 1.0,
    featureProperties: ['age'],
    iterationWeights: [1.0]
}) YIELD nodeId, embedding
```

Les appels et leurs `YIELD` sont ceux de la doc ; seul le `RETURN gds.util.asNode(nodeId).name as person, embedding ORDER BY person` qui suit les exemples `stream` est omis. Estimation mémoire (doc) : `CALL gds.fastRP.stream.estimate('persons', {embeddingDimension: 128}) YIELD nodeCount, relationshipCount, bytesMin, bytesMax, requiredMemory`.

---

## 4. Pipeline de prédiction de liens dans GDS 2.13 (tier Beta)

Sources de la section :
- vue d'ensemble : https://neo4j.com/docs/graph-data-science/2.13/machine-learning/linkprediction-pipelines/link-prediction/
- configuration : https://neo4j.com/docs/graph-data-science/2.13/machine-learning/linkprediction-pipelines/config/
- entraînement : https://neo4j.com/docs/graph-data-science/2.13/machine-learning/linkprediction-pipelines/training/
- prédiction : https://neo4j.com/docs/graph-data-science/2.13/machine-learning/linkprediction-pipelines/predict/
- théorie : https://neo4j.com/docs/graph-data-science/2.13/machine-learning/linkprediction-pipelines/theory/
- liste des procédures et tiers : https://neo4j.com/docs/graph-data-science/2.13/operations-reference/machine-learning-references/

### 4.1 Principe et ordre des procédures

> « A training pipeline is a sequence of three phases:
> - From the graph three sets of node pairs are derived: feature set, training set, test set. The latter two are labeled.
> - The nodes in the graph are augmented with new properties by running a series of steps on the graph with only relationships from the feature set.
> - The train and test sets are used for training a link prediction pipeline. Link features are derived by combining node properties of node pairs. »
>
> « Prediction can only be done with a prediction model (not with a training pipeline). »

| # | Procédure (nom exact en 2.13) | Tier | Rôle |
|---|---|---|---|
| 1 | `gds.beta.pipeline.linkPrediction.create` | beta | crée le pipeline dans le catalogue de pipelines |
| 2 | `gds.beta.pipeline.linkPrediction.addNodeProperty` | beta | ajoute une étape « propriété de nœud » (algorithme en mode `mutate`) |
| 3 | `gds.beta.pipeline.linkPrediction.addFeature` | beta | ajoute une étape « feature de lien » (combinaison de propriétés des deux extrémités) |
| 4 | `gds.beta.pipeline.linkPrediction.configureSplit` | beta | configure le découpage test / train / feature-input |
| 5a | `gds.beta.pipeline.linkPrediction.addLogisticRegression` | beta | candidat régression logistique |
| 5b | `gds.beta.pipeline.linkPrediction.addRandomForest` | beta | candidat forêt aléatoire |
| 5c | `gds.alpha.pipeline.linkPrediction.addMLP` | **alpha** | candidat perceptron multicouche |
| 6 | `gds.alpha.pipeline.linkPrediction.configureAutoTuning` | **alpha** | nombre maximal d'essais d'hyperparamètres |
| 7 | `gds.beta.pipeline.linkPrediction.train` (+ `.train.estimate`) | beta | découpe, calcule les features, sélectionne et entraîne le modèle |
| 8 | `gds.beta.pipeline.linkPrediction.predict.stream` / `.predict.mutate` (+ `.estimate`) | beta | applique le modèle entraîné |

- La référence 2.13 ne liste **pas** de `predict.write` : pour persister des prédictions, `predict.mutate` puis `gds.graph.relationship.write` (§2.5).
- Catalogues : `CALL gds.pipeline.list(pipelineName: String)`, `CALL gds.pipeline.drop(pipelineName: String, failIfMissing: Boolean)`, `CALL gds.model.list(modelName: String)`, `CALL gds.model.drop(modelName: String, failIfMissing: Boolean)` (`failIfMissing` vaut `true` par défaut). Sources : https://neo4j.com/docs/graph-data-science/2.13/pipeline-catalog/list/ , https://neo4j.com/docs/graph-data-science/2.13/pipeline-catalog/drop/ , https://neo4j.com/docs/graph-data-science/2.13/model-catalog/list/ et https://neo4j.com/docs/graph-data-science/2.13/model-catalog/drop/
- « At least one model candidate must be added to the pipeline before training it. »
- « Parallel executions of the same pipeline on the same graph is not supported. »

Toutes les procédures de configuration (1 à 6) renvoient les mêmes colonnes :

```
YIELD
  name: String,
  nodePropertySteps: List of Map,
  featureSteps: List of Map,
  splitConfig: Map,
  autoTuningConfig: Map,
  parameterSpace: List of Map
```

### 4.2 Création et étapes « propriété de nœud »

```cypher
CALL gds.beta.pipeline.linkPrediction.create(
  pipelineName: String
)
```

Résultat de la doc pour `CALL gds.beta.pipeline.linkPrediction.create('pipe')` — ce sont les **valeurs par défaut** :

| name | nodePropertySteps | featureSteps | splitConfig | autoTuningConfig | parameterSpace |
|---|---|---|---|---|---|
| "pipe" | [] | [] | {negativeSamplingRatio=1.0, testFraction=0.1, trainFraction=0.1, validationFolds=3} | {maxTrials=10} | {LogisticRegression=[], MultilayerPerceptron=[], RandomForest=[]} |

```cypher
CALL gds.beta.pipeline.linkPrediction.addNodeProperty(
  pipelineName: String,
  procedureName: String,
  procedureConfiguration: Map
)
```

- `procedureName` : « a fully qualified GDS procedure name ending with `.mutate`. The ending `.mutate` may be omitted and one may also use shorthand forms such as `node2vec` instead of `gds.node2vec.mutate`. But please note that a tier qualification must still be given as part of the name. »
- `procedureConfiguration` : configuration propre à la procédure, « except `nodeLabels` and `relationshipTypes` », plus éventuellement :

| Name | Type | Default | Description |
|---|---|---|---|
| contextNodeLabels | List of String | `[]` | Additional node labels which are added as context. |
| contextRelationshipTypes | List of String | `[]` | Additional relationship types which are added as context. |

- « the node property steps that are added to the pipeline will be executed both when training a pipeline and when the trained model is applied for prediction. »
- « A step can only use node properties that are already present in the input graph or produced by steps, which were added before. »

Exemple de la doc :

```cypher
CALL gds.beta.pipeline.linkPrediction.addNodeProperty('pipe', 'fastRP', {
  mutateProperty: 'embedding',
  embeddingDimension: 256,
  randomSeed: 42
})
```

### 4.3 Features de lien — `addFeature` et combinateurs supportés

```cypher
CALL gds.beta.pipeline.linkPrediction.addFeature(
  pipelineName: String,
  featureType: String,
  configuration: Map
)
```

Configuration : `nodeProperties` (List of String, obligatoire) — « The names of the node properties that should be used as input. »

> « For each node in each potential link, the values of `nodeProperties` are concatenated, in the configured order, into a vector f. That is, for each potential link the feature vector for the source node, s = (s1, s2, …, sd), is combined with the one for the target node, t = (t1, t2, …, td), into a single feature vector f. »

Table « Supported feature types » (les formules sont des images ; elles sont transcrites depuis leur texte alternatif) :

| Feature Type | Formule / description |
|---|---|
| `L2` | `f = [(s1 - t1)^2, (s2 - t2)^2, …, (sd - td)^2]` |
| `HADAMARD` | `f = [s1·t1, s2·t2, …, sd·td]` |
| `COSINE` | `f = SOMME_i(s_i·t_i) / ( sqrt(SOMME_i s_i^2) · sqrt(SOMME_i t_i^2) )` (un scalaire) |
| `SAME_CATEGORY` | « The feature is `1` if the category value of source and target are the same, otherwise its `0`. » |

Il n'y a **pas** d'autre combinateur documenté (pas de concaténation simple, pas de L1). Les vecteurs des étapes successives sont concaténés dans l'ordre des étapes.

```cypher
CALL gds.beta.pipeline.linkPrediction.addFeature('pipe', 'hadamard', {
  nodeProperties: ['embedding', 'age']
}) YIELD featureSteps
```

(le type est accepté en minuscules ; le résultat affiche `name="HADAMARD"`.)

### 4.4 Découpage des relations — `configureSplit`

```cypher
CALL gds.beta.pipeline.linkPrediction.configureSplit(
  pipelineName: String,
  configuration: Map
)
```

| Name | Type | Default | Description |
|---|---|---|---|
| validationFolds | Integer | 3 | Number of divisions of the training graph used during model selection. |
| testFraction | Double | 0.1 | Fraction of the graph reserved for testing. Must be in the range (0, 1). |
| trainFraction | Double | 0.1 | Fraction of the test-complement set reserved for training. Must be in the range (0, 1). |
| negativeSamplingRatio | Double | 1.0 | The desired ratio of negative to positive samples in the test and train set. […] It is a mutually exclusive parameter with `negativeRelationshipType`. |
| negativeRelationshipType | String | n/a | Specifies which relationships should be used as negative relationships, added to the `test` and `train` sets. It is a mutually exclusive parameter with `negativeSamplingRatio`. |

Déroulement documenté (« The splitting of relationships proceeds internally in the following steps ») :

1. Le graphe est filtré selon `sourceNodeLabel`, `targetNodeLabel` et `targetRelationshipType` (donnés à l'entraînement).
2. Les relations restantes (« positive ») sont réparties en `test`, `train` et `feature-input` :
   - `test` = `testFraction` des relations positives ; le reste = `testComplement` ;
   - `train` = `trainFraction` du `testComplement` ;
   - `feature-input` = le reste.
3. « Random negative relationships, which conform to the `sourceNodeLabel` and `targetNodeLabel` filter, are added to the `test` and `train` sets. » — leur nombre = nombre de positives × `negativeSamplingRatio` ; « The negative relationships do not coincide with positive relationships. »
4. Si `negativeRelationshipType` est fourni, les relations de ce type remplacent l'échantillonnage et sont réparties au prorata des tailles de `test` et `train`.
5. « The positive and negative relationships are given relationship weights of `1.0` and `0.0` respectively ».

**Attention au défaut** : avec `testFraction=0.1` et `trainFraction=0.1`, 10 % des relations vont au test, 9 % à l'entraînement du classifieur et **81 %** au graphe `feature-input` (celui sur lequel tournent les étapes de propriétés de nœuds, p. ex. FastRP). Exemple chiffré de la doc (12 relations, `testFraction` 0.25, `trainFraction` 0.6) : `12 * 0.25 = 3` positives de test, `9 * 0.6 = 5.4 ≈ 5` positives d'entraînement, `12 * (1 - 0.25) * (1 - 0.6) = 3.6 ≈ 4` relations `feature-input`.

```cypher
CALL gds.beta.pipeline.linkPrediction.configureSplit('pipe', {
  testFraction: 0.25,
  trainFraction: 0.6,
  validationFolds: 3
})
YIELD splitConfig
```

### 4.5 Candidats de modèle

```cypher
CALL gds.beta.pipeline.linkPrediction.addLogisticRegression(pipelineName: String, config: Map)
CALL gds.beta.pipeline.linkPrediction.addRandomForest(pipelineName: String, config: Map)
CALL gds.alpha.pipeline.linkPrediction.addMLP(pipelineName: String, config: Map)
```

Toute valeur numérique peut être remplacée par une plage `{range: [minValue, maxValue]}` explorée par l'auto-tuning (échelle logarithmique pour `learningRate`, `tolerance`, `penalty`).

**Régression logistique**

| Name | Type | Default | Description |
|---|---|---|---|
| batchSize | Integer or Map | `100` | Number of nodes per batch. |
| minEpochs | Integer or Map | `1` | Minimum number of training epochs. |
| maxEpochs | Integer or Map | `100` | Maximum number of training epochs. |
| learningRate | Float or Map | `0.001` | The learning rate determines the step size at each epoch while moving in the direction dictated by the Adam optimizer for minimizing the loss. |
| patience | Integer or Map | `1` | Maximum number of unproductive consecutive epochs. |
| tolerance | Float or Map | `0.001` | The minimal improvement of the loss to be considered productive. |
| penalty | Float or Map | `0.0` | Penalty used for the logistic regression. By default, no penalty is applied. |
| focusWeight | Float or Map | `0.0` | Exponent for the focal loss factor […]. The default of `0.0` implies that focus is not applied and cross entropy is used. |
| classWeights | List of Float | `[1.0, 1.0]` | Weights for each class in loss function. The list must have length 2. The first weight is for negative examples (missing relationships), and the second for positive examples (actual relationships). |

**Forêt aléatoire**

| Name | Type | Default | Description |
|---|---|---|---|
| maxFeaturesRatio | Float or Map | `1 / sqrt(\|features\|)` | The ratio of features to consider when looking for the best split |
| numberOfSamplesRatio | Float or Map | `1.0` | The ratio of samples to consider per decision tree. We use sampling with replacement. A value of `0` indicates using every training example (no sampling). |
| numberOfDecisionTrees | Integer or Map | `100` | The number of decision trees. |
| maxDepth | Integer or Map | `No max depth` | The maximum depth of a decision tree. |
| minLeafSize | Integer or Map | `1` | The minimum number of samples for a leaf node in a decision tree. Must be strictly smaller than `minSplitSize`. |
| minSplitSize | Integer or Map | `2` | The minimum number of samples required to split an internal node in a decision tree. Must be strictly larger than `minLeafSize`. |
| criterion | String | `"GINI"` | Valid options are `"GINI"` and `"ENTROPY"` (both case-insensitive). |

**Perceptron multicouche** : mêmes paramètres que la régression logistique (`batchSize` 100, `minEpochs` 1, `maxEpochs` 100, `learningRate` 0.001, `patience` 1, `tolerance` 0.001, `penalty` 0.0, `focusWeight` 0.0, `classWeights` [1.0, 1.0]) plus `hiddenLayerSizes` (List of Integers, défaut `[100]` — « The default value specifies an MLP with 1 hidden layer of 100 neurons »).

Exemples de la doc :

```cypher
CALL gds.beta.pipeline.linkPrediction.addLogisticRegression('pipe') YIELD parameterSpace
CALL gds.beta.pipeline.linkPrediction.addRandomForest('pipe', {numberOfDecisionTrees: 10}) YIELD parameterSpace
CALL gds.alpha.pipeline.linkPrediction.addMLP('pipe',
  {hiddenLayerSizes: [4, 2], penalty: 0.5, patience: 2, classWeights: [0.55, 0.45], focusWeight: {range: [0.0, 0.1]}})
YIELD parameterSpace
CALL gds.beta.pipeline.linkPrediction.addLogisticRegression('pipe', {maxEpochs: 500, penalty: {range: [1e-4, 1e2]}})
YIELD parameterSpace
```

### 4.6 Auto-tuning

```cypher
CALL gds.alpha.pipeline.linkPrediction.configureAutoTuning(
  pipelineName: String,
  configuration: Map
)
```

Seul paramètre : `maxTrials` (Integer, défaut **10**) — « determines the maximum allowed model candidates that should be evaluated and compared when training the pipeline. If no ranges are present in the parameter space, `maxTrials` is ignored and the each model candidate in the parameter space is evaluated. »

```cypher
CALL gds.alpha.pipeline.linkPrediction.configureAutoTuning('pipe', { maxTrials: 2 }) YIELD autoTuningConfig
```

### 4.7 Entraînement — `train`

```cypher
CALL gds.beta.pipeline.linkPrediction.train(
  graphName: String,
  configuration: Map
) YIELD
  trainMillis: Integer,
  modelInfo: Map,
  modelSelectionStats: Map,
  configuration: Map
```

| Name | Type | Default | Optional | Description |
|---|---|---|---|---|
| modelName | String | `n/a` | no | The name of the model to train, must not exist in the Model Catalog. |
| pipeline | String | `n/a` | no | The name of the pipeline to execute. |
| targetRelationshipType | String | `n/a` | no | The name of the relationship type to train the model on. **The relationship type must be undirected.** |
| sourceNodeLabel | String | `'*'` | yes | The name of the node label relationships in the training and test sets should start from. |
| targetNodeLabel | String | `'*'` | yes | The name of the node label relationships in the training and test sets should end at. |
| negativeClassWeight | Float | `1.0` | yes | Weight of negative examples in model evaluation. Positive examples have weight 1. |
| metrics | List of String | `[AUCPR]` | no | Metrics used to evaluate the models. |
| randomSeed | Integer | `n/a` | yes | Seed for the random number generator used during training. |
| concurrency | Integer | `4` | yes | The number of concurrent threads used for running the algorithm. |
| jobId | String | Generated internally | yes | |
| storeModelToDisk | Boolean | `false` | yes | Automatically store model to disk after training. *(note du rédacteur : la persistance sur disque est une fonctionnalité Enterprise, cf. §1.5)* |

Étapes logiques documentées (« the procedure will in order ») :

1. filtrage des nœuds par `sourceNodeLabel` / `targetNodeLabel` et des relations par `targetRelationshipType` ;
2. découpage en graphes `test`, `train` et `feature-input` (« These graphs are internally managed and exist only for the duration of the training. ») ;
3. exécution des étapes de propriétés de nœuds ; filtre de chaque étape = `contextNodeLabels + targetNodeLabel + sourceNodeLabel` et `contextRelationships + feature-input relationships` ;
4. calcul des features de lien sur le graphe `train` (un vecteur + une étiquette binaire par relation) ;
5. validation croisée stratifiée à k plis (`validationFolds`) ;
6. entraînement de chaque candidat sur chaque pli et évaluation avec la métrique ;
7. « Declare as winner the model with the highest average metric across the folds. » ;
8. ré-entraînement du gagnant sur tout l'ensemble d'entraînement, évaluation sur `train` et `test` ;
9. enregistrement du modèle gagnant dans le catalogue de modèles (type `LinkPrediction`).

**Métriques supportées** (page « Theoretical considerations ») :

- `AUCPR` — aire sous la courbe précision-rappel ; les exemples sont triés par force de prédiction décroissante, chaque force sert de seuil, la courbe `(r, p)` est interpolée linéairement et l'aire calculée par trapèzes ;
- `OUT_OF_BAG_ERROR` — « only for RandomForest and only gives a validation score ».

Il n'y a **pas** d'AUROC, de précision@k ni de métrique de classement : à calculer soi-même à partir des probabilités streamées. Justification de la doc : l'AUCPR « is considered more suitable than the commonly used AUROC […] for imbalanced data ».

Structure de `modelInfo` :

```
{
    bestParameters: Map,
    nodePropertySteps: List of Map,
    linkFeatures: List of Map,
    metrics: {
        AUCPR: {
            test: Float,
            outerTrain: Float,
            train: { avg: Float, max: Float, min: Float },
            validation: { avg: Float, max: Float, min: Float }
        }
    }
}
```

`modelSelectionStats` contient `bestParameters`, `modelCandidates` (liste) et `bestTrial`. Les pertes par époque ne sont pas renvoyées : elles vont dans `debug.log` ; les performances de chaque candidat dans `neo4j.log`.

Exemple de la doc :

```cypher
CALL gds.beta.pipeline.linkPrediction.train('myGraph', {
  pipeline: 'pipe',
  modelName: 'lp-pipeline-model',
  metrics: ['AUCPR', 'OUT_OF_BAG_ERROR'],
  targetRelationshipType: 'KNOWS',
  randomSeed: 18
}) YIELD modelInfo, modelSelectionStats
RETURN
  modelInfo.bestParameters AS winningModel,
  modelInfo.metrics.AUCPR.train.avg AS avgTrainScore,
  modelInfo.metrics.AUCPR.outerTrain AS outerTrainScore,
  modelInfo.metrics.AUCPR.test AS testScore,
  [cand IN modelSelectionStats.modelCandidates | cand.metrics.AUCPR.validation.avg] AS validationScores
```

### 4.8 Relations non dirigées, filtres de labels et contexte

- « For the relationships we must use the `UNDIRECTED` orientation. This is because the Link Prediction pipelines are defined only for undirected graphs. » ; « The Link Prediction model requires the graph to be created using the `UNDIRECTED` orientation for relationships. »
- `sourceNodeLabel` / `targetNodeLabel` / `targetRelationshipType` sont **supportés** (paramètres de `train`) : « This helps to train the model to predict links with a certain label combination. »
- `contextNodeLabels` / `contextRelationshipTypes` sont **supportés** (paramètres de chaque étape `addNodeProperty`) ; « we do not require the UNDIRECTED orientation for the context relationship types, as these are excluded from the LinkPrediction training. »

Exemple de la doc (graphe hétérogène, modèle Person–KNOWS–Person, contexte City) :

```cypher
MATCH (source:Person)-[r:KNOWS|LIVES|BORN]->(target:Person|City)
RETURN gds.graph.project(
  'fullGraph',
  source,
  target,
  {
    sourceNodeLabels: labels(source),
    targetNodeLabels: labels(target),
    sourceNodeProperties: source { age: coalesce(source.age, 1) },
    targetNodeProperties: target { age: coalesce(target.age, 1) },
    relationshipType: type(r)
  },
  { undirectedRelationshipTypes: ['KNOWS'] }
)

CALL gds.beta.pipeline.linkPrediction.addNodeProperty('pipe-with-context', 'fastRP', {
  mutateProperty: 'embedding',
  embeddingDimension: 256,
  randomSeed: 42,
  contextNodeLabels: ['City'],
  contextRelationshipTypes: ['LIVES', 'BORN']
})

CALL gds.beta.pipeline.linkPrediction.train('fullGraph', {
  pipeline: 'pipe-with-context',
  modelName: 'lp-pipeline-model-filtered',
  metrics: ['AUCPR', 'OUT_OF_BAG_ERROR'],
  sourceNodeLabel: 'Person',
  targetNodeLabel: 'Person',
  targetRelationshipType: 'KNOWS',
  randomSeed: 12
}) YIELD modelInfo, modelSelectionStats
```

### 4.9 Prédiction — `predict.stream` / `predict.mutate`

```cypher
CALL gds.beta.pipeline.linkPrediction.predict.stream(
  graphName: String,
  configuration: Map
)
YIELD
  node1: Integer,
  node2: Integer,
  probability: Float

CALL gds.beta.pipeline.linkPrediction.predict.mutate(
  graphName: String,
  configuration: Map
)
YIELD
  preProcessingMillis: Integer,
  computeMillis: Integer,
  postProcessingMillis: Integer,
  mutateMillis: Integer,
  relationshipsWritten: Integer,
  probabilityDistribution: Integer,
  samplingStats: Map,
  configuration: Map
```

Configuration (table du mode `mutate`) :

| Name | Type | Default | Optional | Description |
|---|---|---|---|---|
| modelName | String | `n/a` | no | The name of a Link Prediction model in the model catalog. |
| sourceNodeLabel | String | `from trainConfig` | yes | The name of the node label predicted links should start from. |
| targetNodeLabel | String | `from trainConfig` | yes | The name of the node label predicted links should end at. |
| relationshipTypes | List of String | `from trainConfig` | yes | The names of the existing relationships. As a default we use the `targetRelationshipType` from the training. |
| concurrency | Integer | `4` | yes | |
| mutateRelationshipType | String | `n/a` | no | The relationship type used for the new relationships written to the projected graph. |
| mutateProperty | String | `'probability'` | yes | The relationship property in the GDS graph to which the result is written. |
| sampleRate | Float | `n/a` | no | Sample rate to determine how many links are considered for each node. If set to 1, all possible links are considered, i.e., exhaustive-search. Otherwise, an approximate search strategy will be used. Value must be between 0 (exclusive) and 1 (inclusive). |
| topN ¹ | Integer | `n/a` | no | Limit on predicted relationships to output. |
| threshold ¹ | Float | `0.0` | yes | Minimum predicted probability on relationships to output. |
| topK ² | Integer | `10` | yes | Limit on number of predicted relationships to output for each node. This value cannot be lower than 1. |
| deltaThreshold ² | Float | `0.001` | yes | |
| maxIterations ² | Integer | `100` | yes | |
| randomJoins ² | Integer | `10` | yes | |
| initialSampler ² | String | `"uniform"` | yes | "uniform" and "randomWalk", both case-insensitive, are valid inputs. |
| randomSeed ² | Integer | `n/a` | yes | Note that `concurrency` must be set to 1 when setting this parameter. |

¹ « Only applicable in the exhaustive-search. » ² « Only applicable in the approximate search strategy. »

Incohérences de la doc à connaître :
- la table marque `sampleRate` comme obligatoire sans défaut, mais les exemples l'omettent et le texte dit « As the default samplingRate is `1`, we use the exhaustive-search. » ;
- la table du mode `stream` liste `nodeLabels` / `relationshipTypes` (défaut `['*']`) au lieu de `sourceNodeLabel` / `targetNodeLabel` ; le texte précise que, par défaut, « the configuration will be the same as the configuration used for training the pipeline ».
- le client Python 2.4 tranche dans le même sens que les exemples : `predict_stream(G, *, relationship_types=None, sample_rate: float = 1.0, source_node_label=None, target_node_label=None, threshold=None, top_k=None, top_n=None, …)` (https://neo4j.com/docs/graph-data-science-client/current/api/endpoints/pipeline_endpoints/).

**Recherche exhaustive** : « simply run through all possible new links, that is, check all node pairs that are not already connected by a relationship » ; résultat borné par `topN` et `threshold`.

**Recherche approchée** (`sampleRate < 1`) : s'appuie sur l'algorithme kNN « with our model's prediction function as its similarity measure » ; l'ensemble initial est tiré au hasard puis raffiné ; résultat borné par `topK` **par nœud**.

Autres faits documentés :
- « The algorithm excludes predictions for existing relationships in the graph as well as self-loops. » ; « The target relationship type is used to prevent predicting already existing relationships. »
- « The relationships that are produced by the write and mutate procedures are undirected, just like the input. However, no parallel relationships are produced. […] The stream procedure will yield a node pair only once. » ; en `mutate`, `relationshipsWritten` vaut donc 2 × le nombre de paires.
- Le graphe de prédiction doit contenir les propriétés requises par le pipeline, avec les mêmes dimensions de tableaux qu'à l'entraînement.
- Les propriétés de nœuds intermédiaires créées par le pipeline « are transient and not visible after execution ».

Exemples de la doc :

```cypher
CALL gds.beta.pipeline.linkPrediction.predict.stream('myGraph', {
  modelName: 'lp-pipeline-model',
  topN: 5,
  threshold: 0.5
})
 YIELD node1, node2, probability
 RETURN gds.util.asNode(node1).name AS person1, gds.util.asNode(node2).name AS person2, probability
 ORDER BY probability DESC, person1

CALL gds.beta.pipeline.linkPrediction.predict.mutate('myGraph', {
  modelName: 'lp-pipeline-model',
  relationshipTypes: ['KNOWS'],
  mutateRelationshipType: 'KNOWS_EXHAUSTIVE_PREDICTED',
  topN: 5,
  threshold: 0.5
}) YIELD relationshipsWritten, samplingStats

CALL gds.beta.pipeline.linkPrediction.predict.mutate('myGraph', {
  modelName: 'lp-pipeline-model',
  relationshipTypes: ['KNOWS'],
  mutateRelationshipType: 'KNOWS_APPROX_PREDICTED',
  sampleRate: 0.5,
  topK: 1,
  randomJoins: 2,
  maxIterations: 3,
  // necessary for deterministic results
  concurrency: 1,
  randomSeed: 42
})
 YIELD relationshipsWritten, samplingStats
```

`samplingStats` renvoie p. ex. `{linksConsidered=16, strategy="exhaustive"}` ou `{didConverge=true, linksConsidered=56, ranIterations=3, strategy="approximate"}`.

### 4.10 Peut-on noter une liste précise de paires de nœuds ?

**Non documenté.** Les tables de configuration de `predict.stream` et `predict.mutate` ne contiennent aucun paramètre du type « liste de paires » : les seules entrées sont le graphe, les filtres de labels/types et les bornes `topN`/`threshold`/`topK`. L'absence d'une option cachée est `(non verifie)`.

Contournements construits sur des briques vérifiées (raisonnement, non exécuté) :

1. `predict.stream` exhaustif avec `threshold: 0.0` et un `topN` très grand, puis jointure avec la liste de paires — coûteux (671 × 9 125 ≈ 6,1 M paires User–Movie, moins les relations existantes) ;
2. calculer soi-même les features : `gds.fastRP.stream` / `.write` pour les embeddings, puis classifieur en Python (scikit-learn, PyTorch) appliqué aux paires voulues — c'est aussi la seule façon de maîtriser le découpage (§4.11) ;
3. scores topologiques par paire avec les fonctions `gds.alpha.linkprediction.*` (§5) ;
4. similarité d'embeddings par paire avec `gds.similarity.cosine(vector1, vector2)` (§6.9).

### 4.11 Découpage aléatoire et fuite de données

- Le découpage du pipeline est **aléatoire** : « it randomly picks `12 * 0.25 = 3` positive relationships […] as the `test` set » ; les négatifs sont des « Random negative relationships ». **Aucun paramètre** de `configureSplit` ne permet un découpage temporel ou par propriété (cf. table §4.4). Reproductibilité : `randomSeed` dans `train`.
- Ce que la doc dit sur la fuite de données :
  > « The `train` and `test` relationship sets are used for: determining the label (positive or negative) for each training or test example ; identifying the node pair for which link features are to be computed. However, they are not used by the algorithms run in the node property steps. The reason for this is that otherwise the model would use the prediction target (existence of a relationship) as a feature. »
  >
  > « Each node property step uses a feature-input graph. […] The node properties generated in the `feature-input` graph are used in training and testing. »
- Corollaire : le jeu `test` du pipeline est tiré dans **le même graphe** et à **la même période** que `train` ; ce n'est pas une évaluation « prédire le futur ».
- FastRP en étape de pipeline : fixer `randomSeed` (§3.4).

Briques documentées pour un découpage maîtrisé (temporel) hors pipeline :
- projection Cypher filtrée (`WHERE r.timestamp < $cutoff`, §2.2) ou `gds.graph.filter` avec un prédicat de relation (p. ex. `'r.timestamp < 1400000000.0'`, sur le modèle de l'exemple officiel `'r.since >= 2012.0'` ; la propriété doit avoir été projetée, §2.3) ;
- `gds.alpha.ml.splitRelationships.mutate` (tier alpha) — découpage **aléatoire** lui aussi, mais explicite :

```cypher
CALL gds.alpha.ml.splitRelationships.mutate(
  graphName: String,
  configuration: Map
)
YIELD preProcessingMillis, computeMillis, mutateMillis, relationshipsWritten, configuration
```

Paramètres obligatoires : `holdoutFraction` (Float), `negativeSamplingRatio` (Float), `holdoutRelationshipType` (String — chaque relation porte une propriété `label` positive/négative), `remainingRelationshipType` (String). Optionnels : `sourceNodeLabels` / `targetNodeLabels` (`['*']`), `relationshipTypes` (`['*']`), `nonNegativeRelationshipTypes`, `relationshipWeightProperty`, `randomSeed`, `concurrency` (4). Source : https://neo4j.com/docs/graph-data-science/2.13/machine-learning/pre-processing/split-relationships/

### 4.12 Déséquilibre des classes (page « Theoretical considerations »)

- « The recommended value for `negativeSamplingRatio` is the true class ratio of the graph, in other words, not applying undersampling. However, the higher the value, the bigger the test set and thus the time to evaluate. »
- Vrai ratio : `(q - r) / r` avec `q = n(n-1)/2` (relations non dirigées possibles) et `r` le nombre de relations non dirigées existantes. Comptage conseillé :

```cypher
MATCH (a)-[rel:T | R]-(b)
WHERE a < b
RETURN count(rel) AS r
```

- « To be consistent with traditional evaluation, one should choose parameters so that `negativeSamplingRatio * negativeClassWeight = 1.0` ».
- La formule `q = n(n-1)/2` vaut pour un graphe homogène ; pour le biparti User–Movie le nombre de paires possibles est `|User| × |Movie|` (remarque du rédacteur, pas dans la doc).

### 4.13 (exemple adapté) Pipeline complet sur le graphe User–RATED–Movie

Tous les noms de procédures et de paramètres sont ceux vérifiés ci-dessus ; l'enchaînement n'a **pas** été exécuté.

```cypher
// Graphe 'ratings' projeté comme au §2.1 : ['User','Movie'], RATED en UNDIRECTED
CALL gds.beta.pipeline.linkPrediction.create('lp-pipe');

CALL gds.beta.pipeline.linkPrediction.addNodeProperty('lp-pipe', 'fastRP', {
  mutateProperty: 'embedding',
  embeddingDimension: 128,
  randomSeed: 42
});

CALL gds.beta.pipeline.linkPrediction.addFeature('lp-pipe', 'hadamard', { nodeProperties: ['embedding'] });

CALL gds.beta.pipeline.linkPrediction.configureSplit('lp-pipe', {
  testFraction: 0.1, trainFraction: 0.1, validationFolds: 3, negativeSamplingRatio: 1.0
});

CALL gds.beta.pipeline.linkPrediction.addLogisticRegression('lp-pipe');

CALL gds.beta.pipeline.linkPrediction.train('ratings', {
  pipeline: 'lp-pipe',
  modelName: 'lp-model',
  targetRelationshipType: 'RATED',
  sourceNodeLabel: 'User',
  targetNodeLabel: 'Movie',
  metrics: ['AUCPR'],
  randomSeed: 42
}) YIELD modelInfo, modelSelectionStats
RETURN modelInfo.bestParameters AS winningModel, modelInfo.metrics.AUCPR.test AS testScore;

CALL gds.beta.pipeline.linkPrediction.predict.stream('ratings', {
  modelName: 'lp-model',
  topN: 100,
  threshold: 0.5
})
YIELD node1, node2, probability
RETURN gds.util.asNode(node1) AS a, gds.util.asNode(node2) AS b, probability
ORDER BY probability DESC;

// Nettoyage (limite de 3 modèles en Community)
CALL gds.model.drop('lp-model');
CALL gds.pipeline.drop('lp-pipe');
```

---

## 5. Fonctions topologiques de prédiction de liens (tier Alpha)

Liste officielle (« grouped by quality tier : Alpha ») : Adamic Adar, Common Neighbors, Preferential Attachment, Resource Allocation, Same Community, Total Neighbors. Source : https://neo4j.com/docs/graph-data-science/2.13/algorithms/linkprediction/ — noms confirmés par https://neo4j.com/docs/graph-data-science/2.13/operations-reference/algorithm-references/

Ce sont des **fonctions** Cypher (appel dans `RETURN`, pas `CALL`), qui prennent deux **nœuds de la base** : elles ne lisent pas un graphe projeté. Chaque page porte la mention « This feature is not available in GDS Sessions. »

| Mesure | Signature exacte | Formule (décodée depuis l'image SVG officielle) | Page |
|---|---|---|---|
| Adamic Adar | `gds.alpha.linkprediction.adamicAdar(node1:Node, node2:Node, {relationshipQuery:String, direction:String})` | `A(x,y) = SOMME_{u ∈ N(x) ∩ N(y)} 1 / log\|N(u)\|` | …/2.13/alpha-algorithms/adamic-adar/ |
| Common Neighbors | `gds.alpha.linkprediction.commonNeighbors(node1:Node, node2:Node, {relationshipQuery:String, direction:String})` | `CN(x,y) = \|N(x) ∩ N(y)\|` | …/2.13/alpha-algorithms/common-neighbors/ |
| Preferential Attachment | `gds.alpha.linkprediction.preferentialAttachment(node1:Node, node2:Node, {relationshipQuery:String, direction:String})` | `PA(x,y) = \|N(x)\| * \|N(y)\|` | …/2.13/alpha-algorithms/preferential-attachment/ |
| Resource Allocation | `gds.alpha.linkprediction.resourceAllocation(node1:Node, node2:Node, {relationshipQuery:String, direction:String})` | `RA(x,y) = SOMME_{u ∈ N(x) ∩ N(y)} 1 / \|N(u)\|` | …/2.13/alpha-algorithms/resource-allocation/ |
| Total Neighbors | `gds.alpha.linkprediction.totalNeighbors(node1:Node, node2:Node, {relationshipQuery: null, direction: "BOTH"})` | `TN(x,y) = \|N(x) ∪ N(y)\|` | …/2.13/alpha-algorithms/total-neighbors/ |
| Same Community | `gds.alpha.linkprediction.sameCommunity(node1:Node, node2:Node, communityProperty:String)` | 1 si même communauté, 0 sinon | …/2.13/alpha-algorithms/same-community/ |

(préfixe des pages : `https://neo4j.com/docs/graph-data-science`)

Paramètres communs aux cinq premières :

| Name | Type | Default | Optional | Description |
|---|---|---|---|---|
| `node1` | Node | null | no | A node |
| `node2` | Node | null | no | Another node |
| `relationshipQuery` | String | null | yes | The relationship type used to compute similarity between `node1` and `node2` |
| `direction` | String | BOTH | yes | The relationship direction used to compute similarity between `node1` and `node2`. Possible values are `OUTGOING`, `INCOMING` and `BOTH`. |

`sameCommunity` : `communityProperty` (String, défaut `'community'`) — propriété **de la base** contenant la communauté ; « If one of the nodes doesn't have a community, this means it doesn't belong to the same community as any other node. »

**Formule d'Adamic-Adar telle que documentée** : « The Adamic Adar algorithm was introduced in 2003 by Lada Adamic and Eytan Adar to predict links in a social network. It is computed using the following formula: [image] where `N(u)` is the set of nodes adjacent to `u`. A value of 0 indicates that two nodes are not close, while higher values indicate nodes are closer. » La formule elle-même est une image (`…/2.13/_images/equations/adamic-adar.svg`, générée par dvisvgm) sans texte alternatif exploitable ; la transcription ci-dessus a été obtenue en décodant les glyphes du SVG : `A ( x , y ) =`, signe somme, indice `u ∈ N ( x ) ∩ N ( y )`, numérateur `1`, dénominateur `log | N ( u ) |`. La base du logarithme n'est pas précisée `(non verifie)`.

Exemples de la doc :

```cypher
MATCH (p1:Person {name: 'Michael'})
MATCH (p2:Person {name: 'Karin'})
RETURN gds.alpha.linkprediction.adamicAdar(p1, p2) AS score
// score = 0.9102392266268373 sur le graphe d'exemple

MATCH (p1:Person {name: 'Michael'})
MATCH (p2:Person {name: 'Karin'})
RETURN gds.alpha.linkprediction.adamicAdar(p1, p2, {relationshipQuery: 'FRIENDS'}) AS score

MATCH (p1:Person {name: 'Arya'})
MATCH (p2:Person {name: 'Karin'})
RETURN gds.alpha.linkprediction.sameCommunity(p1, p2, 'partition') AS score
```

Remarques pour le projet (raisonnement, pas la doc) :
- sur un graphe **biparti** User–Movie, un utilisateur et un film n'ont aucun voisin commun via `RATED` : Adamic-Adar, Common Neighbors et Resource Allocation valent 0 pour une paire (User, Movie) ; ces mesures s'appliquent aux paires de même type (User–User, Movie–Movie) ou après ajout de relations de similarité ;
- comme ces fonctions lisent la base, elles voient **toutes** les relations stockées, y compris celles que l'on voudrait garder pour le test : pour une évaluation sans fuite il faut filtrer par type de relation (`relationshipQuery`) sur des relations d'entraînement dédiées, ou recalculer la mesure en Cypher.

---

## 6. Autres algorithmes utiles (GDS 2.13)

Toutes les procédures ci-dessous existent aussi en `stats`, `mutate` et `write` (sauf mention contraire) et acceptent les paramètres communs `nodeLabels` (`['*']`), `relationshipTypes` (`['*']`), `concurrency` (`4`), `jobId`, `logProgress` (`true`). Préfixe des URLs : `https://neo4j.com/docs/graph-data-science/2.13/algorithms/`.

### 6.1 PageRank et PageRank personnalisé — `…/page-rank/`

```cypher
CALL gds.pageRank.stream(graphName: String, configuration: Map)
YIELD nodeId: Integer, score: Float
```

| Name | Type | Default | Description |
|---|---|---|---|
| dampingFactor | Float | `0.85` | The damping factor of the Page Rank calculation. Must be in [0, 1). |
| maxIterations | Integer | `20` | The maximum number of iterations of Page Rank to run. |
| tolerance | Float | `0.0000001` | Minimum change in scores between iterations. |
| relationshipWeightProperty | String | `null` | |
| **sourceNodes** | List of Node or Number | `[]` | The nodes or node ids to use for computing Personalized Page Rank. |
| scaler | String or Map | `None` | Supported values are `None`, `MinMax`, `Max`, `Mean`, `Log`, and `StdScore`. |

> « Personalized PageRank is a variation of PageRank which is biased towards a set of `sourceNodes`. This variant of PageRank is often used as part of recommender systems. »

```cypher
MATCH (siteA:Page {name: 'Site A'})
CALL gds.pageRank.stream('myGraph', {
  maxIterations: 20,
  dampingFactor: 0.85,
  sourceNodes: [siteA]
})
YIELD nodeId, score
RETURN gds.util.asNode(nodeId).name AS name, score
ORDER BY score DESC, name ASC
```

### 6.2 Node Similarity — `…/node-similarity/`

```cypher
CALL gds.nodeSimilarity.stream(graphName: String, configuration: Map)
YIELD node1: Integer, node2: Integer, similarity: Float
```

| Name | Type | Default | Description |
|---|---|---|---|
| similarityCutoff | Float | `1e-42` | Lower limit for the similarity score to be present in the result. |
| degreeCutoff | Integer | `1` | Inclusive lower bound on the node degree for a node to be considered in the comparisons. |
| upperDegreeCutoff | Integer | `2147483647` | Inclusive upper bound on the node degree. |
| topK | Integer | `10` | Limit on the number of scores per node. The K largest results are returned. |
| bottomK | Integer | `10` | Limit on the number of scores per node. The K smallest results are returned. |
| topN | Integer | `0` | Global limit on the number of scores computed (0 = no global limit). |
| bottomN | Integer | `0` | |
| relationshipWeightProperty | String | `null` | |
| similarityMetric | String | `JACCARD` | Can be either `JACCARD`, `OVERLAP` or `COSINE`. |
| useComponents | Boolean or String | `false` | |

À savoir : « The input of this algorithm is a bipartite, connected graph containing two disjoint node sets. Each relationship starts from a node in the first node set and ends at a node in the second node set. » ; l'algorithme compare les nœuds ayant des relations **sortantes** (donc les `User` si `RATED` est projeté en `NATURAL`) ; complexité annoncée « time complexity O(n3) and space complexity O(n2) ». En mode `mutate` : `mutateRelationshipType` et `mutateProperty` obligatoires ; en mode `write` : `writeRelationshipType` et `writeProperty` obligatoires (idem pour kNN). Variantes avec filtres source/cible : `gds.nodeSimilarity.filtered.stream|stats|mutate|write` (« Filtered NodeSimilarity ») et `gds.knn.filtered.*` (« Filtered KNN »), noms relevés dans https://neo4j.com/docs/graph-data-science/2.13/operations-reference/algorithm-references/ ; leurs paramètres de filtrage n'ont pas été relevés `(non verifie)`.

### 6.3 k plus proches voisins — `…/knn/`

```cypher
CALL gds.knn.stream(graphName: String, configuration: Map)
YIELD node1: Integer, node2: Integer, similarity: Float
```

| Name | Type | Default | Description |
|---|---|---|---|
| **nodeProperties** | String or Map or List of Strings / Maps | `n/a` (obligatoire) | The node properties to use for similarity computation along with their selected similarity metrics. |
| topK | Integer | `10` | The number of neighbors to find for each node. |
| sampleRate | Float | `0.5` | Sample rate to limit the number of comparisons per node. |
| deltaThreshold | Float | `0.001` | |
| maxIterations | Integer | `100` | |
| randomJoins | Integer | `10` | |
| initialSampler | String | `"uniform"` | "uniform" and "randomWalk" |
| randomSeed | Integer | `n/a` | Note that `concurrency` must be set to 1 when setting this parameter. |
| similarityCutoff | Float | `0` | |
| perturbationRate | Float | `0` | |

Métriques par défaut selon le type de propriété : scalaire → `1 / (1 + |a - b|)` ; liste d'entiers → Jaccard (ou Overlap) ; liste de flottants → **Cosine** par défaut (score ramené dans `[0, 1]` par `(score + 1) / 2`), sinon Pearson ou Euclidean. « existing relationships between nodes will be ignored ». kNN est l'algorithme utilisé par la recherche approchée du pipeline LP (§4.9).

### 6.4 k plus courts chemins de Yen — `…/yens/`

```cypher
CALL gds.shortestPath.yens.stream(graphName: String, configuration: Map)
YIELD index: Integer, sourceNode: Integer, targetNode: Integer, totalCost: Float,
      nodeIds: List of Integer, costs: List of Float, path: Path
```

Paramètres : `sourceNode` (obligatoire), `targetNode` (obligatoire), `k` (Integer, défaut `1`), `relationshipWeightProperty` (`null` → non pondéré).

```cypher
MATCH (source:Location {name: 'A'}), (target:Location {name: 'F'})
CALL gds.shortestPath.yens.stream('myGraph', {
    sourceNode: source,
    targetNode: target,
    k: 3,
    relationshipWeightProperty: 'cost'
})
YIELD index, sourceNode, targetNode, totalCost, nodeIds, costs, path
RETURN index, totalCost, [nodeId IN nodeIds | gds.util.asNode(nodeId).name] AS nodeNames, costs, nodes(path) as path
ORDER BY index
```

### 6.5 Dijkstra source–cible — `…/dijkstra-source-target/`

```cypher
CALL gds.shortestPath.dijkstra.stream(graphName: String, configuration: Map)
YIELD index, sourceNode, targetNode, totalCost, nodeIds, costs, path
```

Paramètres : `sourceNode` (obligatoire), `targetNodes` (Integer or List of Integer, obligatoire), `targetNode` (« Deprecated, please used `targetNodes` instead »), `relationshipWeightProperty`. `concurrency` vaut `1` (« The algorithm is single-threaded »).

### 6.6 Dijkstra source unique et tous les plus courts chemins

```cypher
// …/dijkstra-single-source/  — depuis une source vers tous les nœuds atteignables
CALL gds.allShortestPaths.dijkstra.stream(graphName: String, configuration: Map)
YIELD index, sourceNode, targetNode, totalCost, nodeIds, costs, path
// paramètres : sourceNode (obligatoire), relationshipWeightProperty

// …/all-pairs-shortest-path/  — toutes les paires (tier Alpha), distances seulement
CALL gds.allShortestPaths.stream(graphName: string, configuration: map)
YIELD sourceNodeId, targetNodeId, distance
// paramètre : relationshipWeightProperty ; distance = Infinity si non atteignable (filtrer avec gds.util.isFinite)
```

En mode `mutate`, les procédures de chemins créent une relation par chemin, avec la propriété `totalCost`.

### 6.7 Louvain — `…/louvain/`

```cypher
CALL gds.louvain.stream(graphName: String, configuration: Map)
YIELD nodeId: Integer, communityId: Integer, intermediateCommunityIds: List of Integer
```

| Name | Type | Default |
|---|---|---|
| relationshipWeightProperty | String | `null` |
| seedProperty | String | `n/a` |
| maxLevels | Integer | `10` |
| maxIterations | Integer | `10` |
| tolerance | Float | `0.0001` |
| includeIntermediateCommunities | Boolean | `false` |
| consecutiveIds | Boolean | `false` |
| minCommunitySize | Integer | `0` |

### 6.8 Degré, coefficient de clustering local, triangles

```cypher
// …/degree-centrality/
CALL gds.degree.stream(graphName: String, configuration: Map)
YIELD nodeId: Integer, score: Float
// orientation : NATURAL (défaut) | REVERSE | UNDIRECTED ; relationshipWeightProperty : null

// …/local-clustering-coefficient/
CALL gds.localClusteringCoefficient.stream(graphName: String, configuration: Map)
YIELD nodeId: Integer, localClusteringCoefficient: Double
// triangleCountProperty : String, optionnel (triangles pré-calculés)

// …/triangle-count/
CALL gds.triangleCount.stream(graphName: String, configuration: Map)
YIELD nodeId: Integer, triangleCount: Integer
// maxDegree : Integer, défaut 2^63 - 1 ; triangleCount = -1 pour les nœuds exclus
```

- « The Triangle Count algorithm requires the graph to use the `UNDIRECTED` orientation for relationships. » ; même exigence pour le coefficient de clustering local.
- Remarque (raisonnement) : un graphe strictement biparti ne contient aucun triangle ; ces deux mesures n'ont d'intérêt que sur un graphe unimodal (p. ex. User–User par similarité).

### 6.9 Fonctions de similarité entre deux vecteurs — `…/similarity-functions/`

`gds.similarity.jaccard`, `gds.similarity.overlap`, `gds.similarity.cosine` (valeurs dans `[-1, 1]`), `gds.similarity.pearson`, `gds.similarity.euclideanDistance`, `gds.similarity.euclidean` (valeurs dans `(0, 1]`).

```cypher
RETURN gds.similarity.cosine(
  [1.0, 5.0, 3.0, 6.7],
  [5.0, 2.5, 3.1, 9.0]
) AS cosineSimilarity
```

---

## 7. Rappels Cypher 5 (syntaxe exacte)

Manuel utilisé : `https://neo4j.com/docs/cypher-manual/5/…`. **Attention** : ce manuel « 5 » documente Cypher 5 tel qu'il existe aussi dans les serveurs 2025.x/2026.x ; certaines fonctionnalités portent la mention « Introduced in 2025.xx » et n'existent donc pas dans Neo4j 5.26.

### 7.1 Contraintes d'unicité

```cypher
CREATE CONSTRAINT [constraint_name] [IF NOT EXISTS]
FOR (n:LabelName)
REQUIRE n.propertyName IS [NODE] UNIQUE

CREATE CONSTRAINT [constraint_name] [IF NOT EXISTS]
FOR (n:LabelName)
REQUIRE (n.propertyName_1, ..., n.propertyName_n) IS [NODE] UNIQUE

CREATE CONSTRAINT [constraint_name] [IF NOT EXISTS]
FOR ()-"["r:RELATIONSHIP_TYPE"]"-()
REQUIRE r.propertyName IS [REL[ATIONSHIP]] UNIQUE          // Introduced in 5.7

DROP CONSTRAINT constraint_name [IF EXISTS]

SHOW [ALL | NODE UNIQUE[NESS] | REL[ATIONSHIP] UNIQUE[NESS] | UNIQUE[NESS] | … ] CONSTRAINT[S]
  [WHERE expression]
```

(dans la grammaire, `"["` et `"]"` désignent les crochets littéraux.)

- « Property uniqueness constraints are index-backed. » ; le nom doit être unique parmi index **et** contraintes ; avec `IF NOT EXISTS`, aucune erreur si une contrainte de même nom ou de même schéma existe.
- Contraintes d'existence, de type et de clé : « Enterprise Edition » uniquement.

Exemples de la doc :

```cypher
CREATE CONSTRAINT book_isbn
FOR (book:Book) REQUIRE book.isbn IS UNIQUE

CREATE CONSTRAINT sequels
FOR ()-[sequel:SEQUEL_OF]-() REQUIRE sequel.order IS UNIQUE
```

Sources : https://neo4j.com/docs/cypher-manual/5/constraints/syntax/ et https://neo4j.com/docs/cypher-manual/5/constraints/create-constraints/

### 7.2 Index « range » sur propriétés de nœuds et de **relations**

```cypher
CREATE [RANGE] INDEX [index_name] [IF NOT EXISTS]
FOR (n:LabelName)
ON (n.propertyName_1[,
    n.propertyName_2,
    ...
    n.propertyName_n])

CREATE [RANGE] INDEX [index_name] [IF NOT EXISTS]
FOR ()-"["r:TYPE_NAME"]"-()
ON (r.propertyName_1[,
    r.propertyName_2,
    ...
    r.propertyName_n])

SHOW [ALL | FULLTEXT | LOOKUP | POINT | RANGE | TEXT | VECTOR] INDEX[ES]
[YIELD { * | field[,...] } [ORDER BY field[,...]] [SKIP n] [LIMIT n]]
[WHERE expression]
[RETURN field[, ...] [ORDER BY field[, ...]] [SKIP n] [LIMIT n]]

DROP INDEX index_name [IF EXISTS]
```

« Range indexes have no supported index configuration. » Prédicats servis par un index range : égalité (`n.prop = value`), appartenance (`n.prop IN list`), existence (`n.prop IS NOT NULL`), intervalle (`n.prop > value`), préfixe (`STARTS WITH`).

Exemples de la doc :

```cypher
CREATE INDEX node_range_index_name FOR (n:Person) ON (n.surname)
CREATE INDEX rel_range_index_name FOR ()-[r:KNOWS]-() ON (r.since)
CREATE INDEX composite_range_node_index_name FOR (n:Person) ON (n.age, n.country)
CREATE INDEX composite_range_rel_index_name FOR ()-[r:PURCHASED]-() ON (r.date, r.amount)
CREATE INDEX node_range_index_name IF NOT EXISTS
FOR (n:Person) ON (n.surname)
```

Sources : https://neo4j.com/docs/cypher-manual/5/indexes/syntax/ et https://neo4j.com/docs/cypher-manual/5/indexes/performance-indexes/create-indexes/

**(exemple adapté)** : `CREATE INDEX rated_timestamp IF NOT EXISTS FOR ()-[r:RATED]-() ON (r.timestamp)`.

### 7.3 Sous-requêtes `COUNT { }` (degrés)

```cypher
MATCH (person:Person)
WHERE COUNT { (person)-[:HAS_DOG]->(:Dog) } > 1
RETURN person.name AS name

MATCH (person:Person)
RETURN person.name, COUNT { (person)-[:HAS_DOG]->(:Dog) } as howManyDogs

MATCH (person:Person)
WHERE COUNT {
  (person)-[:HAS_DOG]->(dog:Dog)
  WHERE person.name = dog.name
} = 1
RETURN person.name AS name
```

Règles : les variables de la portée externe sont visibles sans import ; « The `MATCH` keyword can be omitted in subqueries in cases where the `COUNT` consists of only a pattern and an optional `WHERE` clause. » ; `RETURN` final facultatif (sauf `UNION` distinct) ; `UNION` et `WITH` dans la sous-requête : « Introduced in 5.3 » ; seules les requêtes sans écriture sont permises.

Source : https://neo4j.com/docs/cypher-manual/5/subqueries/count/

**(exemple adapté, forme exécutée le 2026-12-03 sur la base de démo publique, cf. §8)** :

```cypher
MATCH (u:User)
WITH u, COUNT { (u)-[:RATED]->() } AS d
RETURN min(d), max(d), avg(d), percentileCont(d, 0.5)
```

### 7.4 Motifs de chemins quantifiés (« Introduced in 5.9 »)

Grammaire :

```
quantifiedPathPattern ::= parenthesizedPathPatternExpression quantifier
quantifiedRelationship ::= relationshipPattern quantifier

quantifier ::= "*" | "+" | fixedQuantifier | generalQuantifier
fixedQuantifier ::= "{" unsignedDecimalInteger "}"
generalQuantifier ::= "{" lowerBound "," upperBound "}"
```

| Variante | Forme canonique | Description |
|---|---|---|
| `{m,n}` | `{m,n}` | Between m and n iterations. |
| `+` | `{1,}` | 1 or more iterations. |
| `*` | `{0,}` | 0 or more iterations. |
| `{n}` | `{n,n}` | Exactly n iterations. |
| `{m,}` | `{m,}` | m or more iterations. |
| `{,n}` | `{0,n}` | Between 0 and n iterations. |

Exemples de la doc :

```cypher
MATCH (:Station { name: 'Denmark Hill' })<-[:CALLS_AT]-(d:Stop)
      ((:Stop)-[:NEXT]->(:Stop)){1,3}
      (a:Stop)-[:CALLS_AT]->(:Station { name: 'Clapham Junction' })
RETURN d.departs AS departureTime, a.arrives AS arrivalTime

MATCH (d:Station { name: 'Denmark Hill' })<-[:CALLS_AT]-
        (n:Stop)-[:NEXT]->{1,10}(m:Stop)-[:CALLS_AT]->
        (a:Station { name: 'Clapham Junction' })
WHERE m.arrives < time('17:18')
RETURN n.departs AS departureTime
```

- Une relation quantifiée `-[:NEXT]->{1,10}` abrège `(()-[:NEXT]->()){1,10}`.
- Les variables déclarées à l'intérieur d'un motif quantifié deviennent des **variables de groupe** (listes).
- L'ancienne syntaxe `-[:R*1..5]-` (« variable-length relationships ») reste disponible mais « is not GQL conformant » ; elle n'accepte pas de `WHERE` interne.

Sources : https://neo4j.com/docs/cypher-manual/5/patterns/variable-length-paths/ et https://neo4j.com/docs/cypher-manual/5/patterns/reference/variable-length-paths/

### 7.5 `CALL { } IN TRANSACTIONS`

```cypher
CALL {
    subQuery
} IN [[concurrency] CONCURRENT] TRANSACTIONS
[OF batchSize ROW[S]]
[REPORT STATUS AS statusVar]
[ON ERROR {CONTINUE | BREAK | FAIL | RETRY [FOR] [duration SEC[OND[S]]] [THEN {CONTINUE | BREAK | FAIL}]}]
```

- « By default, inner transactions group together batches of 1000 rows. »
- « `CALL { … } IN TRANSACTIONS` is only allowed in implicit transactions. If you are using Neo4j Browser, you must prepend any queries using `CALL { … } IN TRANSACTIONS` with `:auto`. »
- Jalons de version : `ON ERROR CONTINUE | BREAK | FAIL` « Introduced in 5.7 » ; `CONCURRENT TRANSACTIONS` « Introduced in 5.21 » ; clause de portée `CALL (var) { … }` « introduced in Neo4j 5.23 » (avant : `WITH` importateur, désormais « Deprecated ») ; **`ON ERROR RETRY` « Introduced in 2025.03 » → indisponible en 5.26**.
- Restrictions : pas de `CALL { … } IN TRANSACTIONS` imbriqué dans un `CALL { … }`, pas dans un `UNION`, pas après une clause d'écriture.
- « Queries using `CONCURRENT TRANSACTIONS` can currently only use the slotted runtime. »

```cypher
LOAD CSV FROM 'file:///friends.csv' AS line
CALL (line) {
  CREATE (:Person {name: line[1], age: toInteger(line[2])})
} IN TRANSACTIONS OF 2 ROWS
```

Source : https://neo4j.com/docs/cypher-manual/5/subqueries/subqueries-in-transactions/ — côté pilote Python : « Implicit transactions are the only ones that can be used for `CALL { … } IN TRANSACTIONS` queries. » → `session.run(...)`, pas `execute_query` (https://neo4j.com/docs/python-manual/5/query-advanced/).

### 7.6 `shortestPath()` / `allShortestPaths()` et le mot-clé `SHORTEST`

Fonctions historiques (toujours disponibles, « not GQL conformant ») :

```
shortestPathFunction ::= "shortestPath(" + oneHopPathPatternExpression + ")"
allShortestPathsFunction ::= "allShortestPaths(" + oneRelPathPatternExpression + ")"
oneRelPathPatternExpression ::= nodePattern varLengthRelationship nodePattern
```

```cypher
MATCH shortestPath((:A)-[:R*0..10]->(:B))
MATCH allShortestPaths((:A)-[:R*0..10]->(:B))

MATCH p = shortestPath(()-[*]-())
WHERE all(n in nodes(p) WHERE n.p < 42)          // pré-filtre (même MATCH)
```

Règles : exactement **une** relation à longueur variable (pas de motif quantifié) ; borne basse 0 ou 1 (`shortestPath((a)-[:R*2..5]-(b))` est interdit) ; un `WHERE` du même `MATCH` agit comme pré-filtre ; `shortestPath()` renvoie **un** chemin parmi les plus courts, de façon non déterministe ; `allShortestPaths()` les renvoie tous ; pour autoriser début = fin il faut modifier `dbms.cypher.forbid_shortestpath_common_nodes`.

Syntaxe par mot-clé (« Shortest paths — Introduced in 5.21 », donc disponible en 5.26) :

```cypher
MATCH p = SHORTEST 1 (wos:Station)-[:LINK]-+(bmv:Station)
WHERE wos.name = "Worcester Shrub Hill" AND bmv.name = "Bromsgrove"
RETURN length(p) AS result

MATCH p = ALL SHORTEST (wos:Station)-[:LINK]-+(bmv:Station)
WHERE wos.name = "Worcester Shrub Hill" AND bmv.name = "Bromsgrove"
RETURN [n in nodes(p) | n.name] AS stops

MATCH p = SHORTEST 2 GROUPS (wos:Station)-[:LINK]-+(bmv:Station)
WHERE wos.name = "Worcester Shrub Hill" AND bmv.name = "Bromsgrove"
RETURN [n in nodes(p) | n.name] AS stops, length(p) AS pathLength

MATCH path = ANY
  (:Station {name: 'Pershore'})-[l:LINK WHERE l.distance < 10]-+(b:Station {name: 'Bromsgrove'})
RETURN [r IN relationships(path) | r.distance] AS distances
```

Sélecteurs : `SHORTEST k`, `ALL SHORTEST`, `SHORTEST k GROUPS`, `ANY k`, `ALL` ; longueur = nombre de sauts. Quand choisir Cypher ou GDS (doc) : Cypher pour une navigation complexe par motifs quantifiés ou si la projection est trop coûteuse ; GDS « if you need to compute a weighted shortest path » ou « a specific algorithm like A* or Yen's ».

Sources : https://neo4j.com/docs/cypher-manual/5/patterns/shortest-paths/ et https://neo4j.com/docs/cypher-manual/5/patterns/reference/shortest-paths/

### 7.7 Compter les chemins distincts entre deux nœuds

Règle de correspondance par défaut :

> « By default Cypher does not allow the same relationship to be traversed more than once in a given `MATCH` result, regardless of the direction it is traversed in. The same restriction does not hold for nodes, which may be re-traversed any number of times in a matched path. »

Exemples de la doc (comptage par `count(p)`) :

```cypher
MATCH p = (:Location {name: 'Kneiphof'})-[:BRIDGE]-{6}()
WITH count(p) AS pathCount, collect(p)[0] AS samplePath
RETURN pathCount, [n IN nodes(samplePath) | n.name] AS samplePathLocations

MATCH p = (:Location {name: 'Kneiphof'})--{7}()
RETURN count(p) AS pathCount
```

`count()` : « `count(*)` includes rows returning `null`. » ; « `count(input)` ignores `null` values. » ; `count(DISTINCT expr)` élimine les doublons.

Sources : https://neo4j.com/docs/cypher-manual/5/patterns/unique-relationship-paths/ et https://neo4j.com/docs/cypher-manual/5/functions/aggregating/

**(exemple adapté)** nombre de chemins de longueur exactement 3 (ou 1 à 3) entre un utilisateur et un film :

```cypher
MATCH p = (u:User {userId: $userId})-[:RATED]-{3}(m:Movie {movieId: $movieId})
RETURN count(p) AS nbChemins

MATCH p = (u:User {userId: $userId})-[:RATED|IN_GENRE|ACTED_IN|DIRECTED]-{1,3}(m:Movie {movieId: $movieId})
RETURN length(p) AS longueur, count(p) AS nbChemins
ORDER BY longueur
```

Chaque ligne correspond à un chemin distinct (suite de relations) ; des nœuds peuvent être revisités mais pas une relation. Le nombre de chemins explose avec la longueur : toujours borner le quantificateur.

### 7.8 `EXPLAIN` / `PROFILE`

> « Query plans can be shown by prepending a query with either `EXPLAIN` or `PROFILE`.
> - `EXPLAIN`: plans the query but does not run it. Only returns estimated rows.
> - `PROFILE`: runs the query, and the plan shows real measurements (for example, the number of DB hits the plan involved). Unlike `EXPLAIN`, queries prepended with `PROFILE` can write data to the database. »

```cypher
PROFILE
MATCH (me:Person {name: 'me'}), (other:Person)
WHERE NOT (me)-[:FRIENDS_WITH]->(other)
RETURN other.name
```

Colonnes du plan : `Operator`, `Id`, `Details`, `Estimated Rows`, `Rows`, `DB Hits`, `Memory (Bytes)`, `Page Cache Hits/Misses`, `Time (ms)`, `Pipeline`, `Indexes Used`. L'exemple de la doc affiche `Runtime PIPELINED` ; en Community le runtime est `SLOTTED` (cf. §1.6), la colonne `Pipeline` n'est donc pas attendue `(non verifie)`.

Source : https://neo4j.com/docs/cypher-manual/5/planning-and-tuning/execution-plans/

---

## 8. Jeu de données « Recommendations » (neo4j-graph-examples/recommendations)

Dépôt : https://github.com/neo4j-graph-examples/recommendations (branche `main`, dernier push 2026-04-20, non archivé).

### 8.1 Ce que documente le dépôt

- `README.adoc` : `:description: Generate personalized real-time recommendations using a dataset of movie reviews` ; `:author: William Lyon, updated for GDS 2 by Clair Sullivan` ; **`:nodes: 28863`**, **`:relationships: 166261`** ; `:use-dump-file: data/recommendations-40.dump` ; `:target-db-version: 4.0`.
- Guide `documentation/recommendations.adoc` : « `Movie`, `Actor`, `Director`, `User`, `Genre` are the labels used in this example. » ; « `ACTED_IN`, `IN_GENRE`, `DIRECTED`, `RATED` are the relationships used in this example. » ; « `title`, `name`, `year`, `rating` are some of the properties used in this example. »
- **Origine des données** (même guide) : « Data sources: Open Movie Database [http://www.omdbapi.com/] ; MovieLens [https://grouplens.org/datasets/movielens/] ».
- Base de démonstration publique en lecture : « The database is also available on https://demo.neo4jlabs.com:7473 — Username "recommendations", password: "recommendations", database: "recommendations" » (README ; confirmé par https://neo4j.com/docs/getting-started/appendix/example-data/).
- Requête d'exemple du README :

```cypher
MATCH (m:Movie {title:$movie})<-[:RATED]-(u:User)-[:RATED]->(rec:Movie)
RETURN distinct rec.title AS recommendation LIMIT 20
```

- `graphql/schema.graphql` liste les propriétés exposées : `Movie` (budget, countries, imdbId, imdbRating, imdbVotes, languages, movieId, plot, poster, released, revenue, runtime, title, tmdbId, url, year), `Genre` (name), `User` (userId, name), `Actor` (bio, born, bornIn, imdbIb [sic], name, poster, tmdbId, url), `Director` (bio, bornIn, imdbIb [sic], name, poster, tmdbId, url).
- Le guide se termine par un exemple GDS sur ce graphe (« Calculating KNN with GDS » : projection `ratings` reproduite au §2.1, puis) :

```cypher
CALL gds.fastRP.mutate(
	'ratings',
    {
    	embeddingDimension: 4,
        randomSeed: 42,
        mutateProperty: 'embedding',
        relationshipWeightProperty: 'rating'
    }
)

CALL gds.knn.write(
	'ratings',
    {
    	topK: 2,
        nodeProperties: ['embedding'],
        randomSeed: 42,
        concurrency: 1,
        writeRelationshipType: 'SIMILAR',
        writeProperty: 'score'
    }
)
YIELD nodesCompared, relationshipsWritten, similarityDistribution
RETURN nodesCompared, relationshipsWritten, similarityDistribution.mean as meanSimilarity

MATCH (u1:User)-[r:SIMILAR]->(u2:User)
RETURN u1.name, u2.name, r.score
ORDER BY r.score DESC
LIMIT 10
```

  Plan du guide : filtrage par contenu (genres communs, « Weighted Content Algorithm »), indice de Jaccard, filtrage collaboratif sur les notes, similarité cosinus et de Pearson (en Cypher, puis avec `gds.similarity.cosine` / `gds.similarity.pearson`), kNN en Cypher, kNN avec GDS.

Le dépôt ne documente **pas** le détail des effectifs par label, ni les propriétés des relations, ni le label `Person` (seulement mentionné pour les embeddings).

### 8.2 Schéma observé (requêtes du 2026-12-03 sur la base de démo publique)

**(observé)** via l'API HTTP `https://demo.neo4jlabs.com:7473/db/recommendations/tx/commit` (serveur Neo4j 2026.05.0 Enterprise). La base de démo contient en plus les embeddings, 3 nœuds supplémentaires (`_Bloom_Perspective_`, `_Bloom_Scene_` et un nœud sans label) et 1 relation `_Bloom_HAS_SCENE_` (soit 28 866 nœuds et 166 262 relations au total) ; le dump `recommendations-5.26.dump` peut différer sur ces points → à re-vérifier après chargement `(non verifie)`.

| Label(s) | Effectif | Propriétés (type ; `*` = présente sur tous les nœuds) |
|---|---|---|
| `Movie` | 9 125 | `movieId`* String, `imdbId`* String, `title`* String, `tmdbId` String, `year` Long, `countries` StringArray, `languages` StringArray, `plot` String, `imdbRating` Double, `imdbVotes` Long, `released` String, `runtime` Long, `poster` String, `revenue` Long, `budget` Long, `url` String (+ `plotEmbedding`, `posterEmbedding` FloatArray sur la démo) |
| `User` | 671 | `userId`* String, `name`* String |
| `Genre` | 20 | `name`* String |
| `Person` (toujours avec `Actor` et/ou `Director`) | 19 047 | `name`* String, `tmdbId`* String, `url`* String, `imdbId` String, `poster` String, `born` Date, `died` Date, `bornIn` String, `bio` String |
| dont `Actor:Person` seul | 14 956 | |
| dont `Director:Person` seul | 3 604 | |
| dont `Actor:Director:Person` | 487 | (donc `Actor` = 15 443, `Director` = 4 091) |

| Type de relation | Source → cible | Effectif | Propriétés |
|---|---|---|---|
| `RATED` | `User` → `Movie` | 100 004 | `rating` Double (toujours présente ; 10 valeurs de 0.5 à 5.0 ; moyenne 3,54), `timestamp` Long (toujours présente ; secondes epoch) |
| `ACTED_IN` | `Actor` → `Movie` | 35 910 | `role` String (optionnelle) |
| `IN_GENRE` | `Movie` → `Genre` | 20 340 | aucune |
| `DIRECTED` | `Director` → `Movie` | 10 007 | `role` String (optionnelle) |

Totaux : 9 125 + 671 + 20 + 19 047 = **28 863** nœuds et 100 004 + 35 910 + 20 340 + 10 007 = **166 261** relations → **identiques aux valeurs du README**.

Autres observations utiles :
- Identifiants en **chaînes** : `userId` = `"1"`, `movieId` = `"2294"`, `imdbId` = `"0114709"`, `tmdbId` = `"862"` (convertir avec `toInteger()` pour une jointure avec les CSV MovieLens).
- `timestamp` : de 789652009 (`1995-01-09T11:46:49Z`) à 1476640644 (`2016-10-16T17:57:24Z`).
- Degré `RATED` des utilisateurs : min 20, médiane 71, moyenne 149,0, max 2 391. Degré des films : min 0, médiane 3, moyenne 10,96, max 341 ; **59 films sans aucune note** (9 066 films notés). Aucune paire (User, Movie) avec plusieurs relations `RATED`.
- Densité du biparti : 100 004 / (671 × 9 125) ≈ 1,63 %.
- Complétude des propriétés de `Movie` : `year` 9 096, `plot` 9 083, `imdbRating` 9 058, `tmdbId` 9 121 (sur 9 125).
- Genres : `(no genres listed)`, Action, Adventure, Animation, Children, Comedy, Crime, Documentary, Drama, Fantasy, Film-Noir, Horror, IMAX, Musical, Mystery, Romance, Sci-Fi, Thriller, War, Western.
- Contraintes d'unicité présentes : `User.userId`, `Movie.movieId`, `Movie.tmdbId`, `Person.tmdbId`, `Genre.name`. Index range : `Movie(title)`, `Movie(year)`, `Movie(imdbRating)`, `Movie(imdbId)`, `Movie(released)`, `Movie(tagline)`, `Person(name)`, `User(name)` ; index full-text `movieFulltext (title, plot)` et `personFulltext (name, bio)` ; index vectoriels (démo).
- Origine constatée dans les valeurs : `Movie.url` = `https://themoviedb.org/movie/862`, `poster` = `https://image.tmdb.org/t/p/…` → les métadonnées viennent de **TMDB** (plus `imdbId`, `imdbRating`, `imdbVotes`), alors que le guide cite « Open Movie Database ». Les effectifs 671 utilisateurs / 9 125 films / 100 004 notes et la plage de dates correspondent à une ancienne version de MovieLens « latest-small » ; identification exacte de la version `(non verifie)` (GroupLens indique : « We will not archive or make available previously released versions »).

### 8.3 Fichiers dump et version Neo4j visée

| Fichier (`data/…`) | Taille | Version cible | Source de l'information |
|---|---|---|---|
| `recommendations-35.dump` | 10 586 022 o | `>=3.5.0 <4.0.0` | `relate.project-install.json` |
| `recommendations-40.dump` | 10 364 613 o | `>=4.0.0 <4.3.0` | idem (et `:use-dump-file:` du README) |
| `recommendations-43.dump` | 10 119 964 o | `>=4.3.0 <5.0.0` | idem |
| `recommendations-50.dump` | 9 552 166 o | `>=5.0.0 <6.0.0` | idem |
| **`recommendations-5.26.dump`** | 9 721 403 o | « dumped from Neo4j 5.26.8, and has `aligned` as store format. It does *not* contain a vector index. » | `data/README.adoc` |
| `recommendations-5.26-block.dump` | 7 893 006 o | « dumped from Neo4j 5.26.8, and has `block` as store format » | idem — format `block` = Enterprise |
| `recommendations-embeddings-aligned-5.26.dump` | 62 787 669 o (Git LFS) | 5.26.8, `aligned`, avec embeddings | idem + pointeur LFS |
| `recommendations-embeddings-block-5.26.dump` | 64 380 717 o (Git LFS) | 5.26.8, `block`, avec embeddings | idem + pointeur LFS |

URLs directes **(observé, `HEAD` 200)** :
- `https://raw.githubusercontent.com/neo4j-graph-examples/recommendations/main/data/recommendations-5.26.dump`
- fichiers LFS : `https://media.githubusercontent.com/media/neo4j-graph-examples/recommendations/main/data/recommendations-embeddings-aligned-5.26.dump` (l'URL `raw.githubusercontent.com` ne renvoie que le pointeur de 133 octets).

Incohérences du dépôt :
- embeddings : le `README.adoc` annonce `Movie.plotEmbedding` (OpenAI `text-embedding-ada-002`, 1536), `Movie.posterEmbedding` (`sentence-transformers/clip-ViT-B-32`, 512) et `Person.bioEmbedding` (1536) ; `data/README.adoc` parle d'une propriété `embedding` sur `Movie` ;
- commande de chargement du README (`bin/neo4j-admin database load --from {use-dump-file} [--database "database"]`) : ces options n'existent pas dans la syntaxe 5.26 (§9.1).

### 8.4 Licence et attribution

- **Aucune licence n'est déclarée dans le dépôt** (**observé** : champ `license` de l'API GitHub = `null`, pas de fichier `LICENSE` à la racine) ; le guide ne contient aucune mention d'attribution autre que la liste « Data sources ».
- MovieLens : la page GroupLens précise « Before using these data sets, please review their README files for the usage licenses and other details » et « We typically do not permit public redistribution ». Le README de `ml-latest-small` (version actuelle, 2018) autorise l'usage « for any research purposes » sous conditions : ne pas laisser entendre un soutien de l'Université du Minnesota / GroupLens ; **citer** le jeu de données dans les publications ; redistribution possible « under these same license conditions » ; **pas d'usage commercial** sans autorisation. Citation demandée : « F. Maxwell Harper and Joseph A. Konstan. 2015. The MovieLens Datasets: History and Context. ACM Transactions on Interactive Intelligent Systems (TiiS) 5, 4: 19:1–19:19. » — DOI : https://doi.org/10.1145/2827872 (**observé** : redirige vers `https://dl.acm.org/doi/10.1145/2827872`). Sources : https://grouplens.org/datasets/movielens/ et https://files.grouplens.org/datasets/movielens/ml-latest-small-README.html (cette dernière page a été lue **sans validation du certificat TLS**, la chaîne de certificats du serveur n'étant pas vérifiable depuis le poste — texte à relire dans un navigateur).
- Conditions d'utilisation de TMDB / OMDb / IMDb pour les métadonnées et les affiches : `(non verifie)`.

---

## 9. Charger un dump dans Neo4j 5.26

### 9.1 `neo4j-admin database load` — syntaxe exacte

```
neo4j-admin database load [-h] [--expand-commands] [--info] [--verbose] [--overwrite-destination[=true|false]]
                          [--additional-config=<file>] [--from-path=<path> | --from-stdin] <database>
```

| Option | Description | Default |
|---|---|---|
| `--from-path=<path>` | Path to directory containing archive(s). | |
| `--from-stdin` | Read archive from standard input. | |
| `--overwrite-destination[=true\|false]` | If an existing database should be replaced. | `false` |
| `--info` | Print meta-data information about the archive file, instead of loading the contained database. | |
| `--additional-config=<file>` | Configuration file with additional configuration. | |
| `--expand-commands` | Allow command expansion in config value evaluation. | |
| `--verbose` | Enable verbose output. | |
| `-h, --help` | Show this help message and exit. | |

Règles documentées :
- `<database>` : « Name of the database to load. »
- `--from-path` désigne un **répertoire** ; « The command looks for a file called <database>.dump where `<database>` is the database specified in the command. » → renommer le fichier en `neo4j.dump` (ou utiliser `--from-stdin`).
- Si ni `--from-path` ni `--from-stdin` n'est donné, le répertoire `server.directories.dumps.root` est utilisé (défaut `data/dumps`).
- **Arrêt obligatoire** : « If you are replacing an existing database on a standalone server, you have to shut it down before running the command and use the `--overwrite-destination` option. » ; « For Community edition, the command can be run only on an offline Neo4j DBMS. » ; « It is not possible to replace a database that is mounted in a running Neo4j server. »
- « The command must be executed as the `neo4j` user to ensure the appropriate file permissions. »
- `--info` affiche « file count, byte count, and format of load file » sans charger (utile pour vérifier `aligned` / `block`).
- En Enterprise, une base nouvelle doit ensuite être créée avec `CREATE DATABASE` ; en Community la seule base utilisateur est la base par défaut (`neo4j`).

Exemples de la doc :

```bash
bin/neo4j-admin database load --from-path=/full-path/data/dumps neo4j --overwrite-destination=true
cat foo.dump | neo4j-admin database load --from-stdin mydatabase
```

Source : https://neo4j.com/docs/operations-manual/5/backup-restore/restore-dump/

**(exemple adapté)** pour le projet (serveur arrêté) :

```bash
# variante 1 : fichier renommé
cp recommendations-5.26.dump /chemin/dumps/neo4j.dump
bin/neo4j-admin database load --from-path=/chemin/dumps neo4j --overwrite-destination=true
# variante 2 : entrée standard
cat recommendations-5.26.dump | bin/neo4j-admin database load --from-stdin neo4j --overwrite-destination=true
```

`(non verifie)` par exécution : compatibilité effective du dump (produit par 5.26.8) avec 5.26.34, et message obtenu si l'on tente de charger le dump `block` en Community.

### 9.2 Équivalent avec l'image Docker officielle

Images **(observé sur Docker Hub le 2026-12-03)** : les tags `neo4j:5.26.34`, `neo4j:5.26.34-community`, `neo4j:5.26` et `neo4j:5.26-community` existent (même taille, 339 033 710 octets), ainsi que `neo4j/neo4j-admin:5.26.34`. La doc : « Community Edition tags have no suffix, for example `neo4j:5.26.34` » ; image de base par défaut `debian:trixie-slim` depuis 5.26.20. Source : https://neo4j.com/docs/operations-manual/5/docker/introduction/

**Charger dans un conteneur éphémère** (doc, « Because these commands are run on a stopped database, you have to launch a container for each operation (dump and load), with the `--rm` flag ») :

```bash
docker run --interactive --tty --rm \
    --volume=$HOME/neo4j/newdata:/data \
    --volume=$HOME/neo4j/backups:/backups \
    neo4j/neo4j-admin:5.26.34 \
neo4j-admin database load neo4j --from-path=/backups
```

puis démarrer le serveur sur le même volume :

```bash
docker run --interactive --tty --rm \
    --volume=$HOME/neo4j/newdata:/data \
    neo4j:5.26.34
```

Source : https://neo4j.com/docs/operations-manual/5/docker/dump-load/ — sur un conteneur en marche : `docker exec --interactive --tty <containerID/name> neo4j-admin <category> <command>` et `docker exec --interactive --tty <containerID/name> cypher-shell -u neo4j -p <password>` (https://neo4j.com/docs/operations-manual/5/docker/operations/).

### 9.3 Variables d'environnement et volumes

**Authentification** (https://neo4j.com/docs/operations-manual/5/docker/introduction/) :
- `--env NEO4J_AUTH=neo4j/your_password` fixe le mot de passe initial ; `--env NEO4J_AUTH=none` désactive l'authentification ; « there is currently no way to change the initial username from `neo4j` ».
- « The default minimum password length is 8 characters. » (`dbms.security.auth_minimum_password_length`).
- « Setting `NEO4J_AUTH` does not override the existing authentication. If you have mounted a /data volume containing an existing database, setting `NEO4J_AUTH` will have no effect ».
- Sans `NEO4J_AUTH` : identifiants `neo4j/neo4j`, à changer à la première connexion.

**Points de montage** (https://neo4j.com/docs/operations-manual/5/docker/mounting-volumes/) :

| Mount point | Permissions | Description |
|---|---|---|
| `/data` | read, write | The data store for the Neo4j database. |
| `/logs` | read, write | Output directory for Neo4j logs. |
| `/conf` | read | Pass configuration files to Neo4j on startup. |
| `/plugins` | read (write si `NEO4J_PLUGINS` télécharge) | Allows you to install plugins in containerized Neo4j. |
| `/licenses` | read | Provide licenses for Neo4j and any plugins. |
| `/import` | read | Make csv and other importable files available to neo4j-admin import. |
| `/ssl` | read | Provide SSL certificates. |
| `/metrics` | write | Enterprise Edition. |

- « The folders that you want to mount must exist before starting Docker, otherwise, Neo4j fails to start due to permissions errors. »
- L'utilisateur `neo4j` du conteneur a l'UID `7474` ; un dossier monté sans les droits nécessaires est automatiquement ré-attribué à `7474`. Option `--user="$(id -u):$(id -g)"` pour exécuter sous un autre utilisateur.

**Nommage des variables de configuration** (https://neo4j.com/docs/operations-manual/5/docker/ref-settings/) : préfixe `NEO4J_` ; « Underscores convert to double underscores: `_` is written as `__`. » ; « Periods convert to underscores: `.` is written as `_`. »

| Paramètre `neo4j.conf` | Variable Docker (table officielle) |
|---|---|
| `server.memory.heap.initial_size` | `NEO4J_server_memory_heap_initial__size` |
| `server.memory.heap.max_size` | `NEO4J_server_memory_heap_max__size` |
| `server.memory.pagecache.size` | `NEO4J_server_memory_pagecache_size` |
| `dbms.security.procedures.unrestricted` | `NEO4J_dbms_security_procedures_unrestricted` |
| `dbms.security.procedures.allowlist` | `NEO4J_dbms_security_procedures_allowlist` |
| `dbms.security.auth_enabled` | `NEO4J_dbms_security_auth__enabled` |
| `server.default_listen_address` | `NEO4J_server_default__listen__address` |
| `server.directories.import` | `NEO4J_server_directories_import` |

- **Mémoire par défaut de l'image très faible** : « the default memory assignments to Neo4j are very limited (`NEO4J_server_memory_pagecache_size=512M` and `NEO4J_server_memory_heap_max__size=512M`) » → à augmenter pour GDS (le tas contient les graphes projetés).
- Piège : l'exemple de la page https://neo4j.com/docs/operations-manual/5/docker/configuration/ écrit `--env NEO4J_dbms_memory_pagecache_size=4G` et `--env NEO4J_server_memory_heap_max_size=2G`, ce qui ne respecte pas la règle ni la table ; se fier à la table ci-dessus.
- Précédence : variables d'environnement > fichiers du volume `/conf` > configuration par défaut de l'image.
- `neo4j-admin server memory-recommendation --memory=16g --docker` imprime les variables recommandées (`NEO4J_server_memory_heap_initial__size='5g'`, …).

### 9.4 GDS dans Docker : plugin et procédures autorisées

Doc GDS 2.13 (https://neo4j.com/docs/graph-data-science/2.13/installation/installation-docker/) :

```bash
docker run -it --rm \
  --publish=7474:7474 --publish=7687:7687 \
  --user="$(id -u):$(id -g)" \
  --env NEO4J_AUTH=none \
  --env NEO4J_PLUGINS='["graph-data-science"]' \
  neo4j:latest
```

Doc Neo4j (https://neo4j.com/docs/operations-manual/5/docker/plugins/) :
- valeurs acceptées par `NEO4J_PLUGINS` : `apoc`, `apoc-extended`, `bloom`, `genai`, `graph-data-science`, `n10s` (`'["gds"]'` est refusé : « "gds" is not a known Neo4j plugin ») ;
- « This feature is intended to facilitate the use of the Neo4j plugins in development environments, but it is not recommended for production environments. »
- alternative sans téléchargement : monter un dossier contenant les jars sur `/plugins` (« Neo4j automatically loads any plugins found in the `/plugins` folder on startup. ») ;
- combiné à un volume `/plugins`, `NEO4J_PLUGINS` y dépose le jar (nommé `<plugin>.jar`), réutilisable ensuite sans la variable.

### 9.5 Ce que fait réellement `NEO4J_PLUGINS` (observé dans le code source)

**(observé)** dépôt `neo4j/docker-neo4j`, branche `master`, `docker-image-src/5/coredb/neo4j-plugins.json` :

```json
"graph-data-science": {
  "versions": "https://graphdatascience.ninja/versions.json",
  "location": "/var/lib/neo4j/products/neo4j-graph-data-science-*.jar",
  "properties": {
    "dbms.security.procedures.unrestricted": "gds.*"
  }
}
```

et `docker-entrypoint.sh` : si un jar correspond à `location`, il est copié dans les plugins ; sinon le script télécharge `versions.json`, sélectionne l'entrée dont `neo4j` correspond à la version du serveur (`neo4j --version`) et télécharge le `jar` indiqué ; il ajoute ensuite `dbms.security.procedures.unrestricted=gds.*` à `neo4j.conf`, **sauf** si cette clé est déjà définie par l'utilisateur (message « Skipping … You may need to add gds.* to the dbms.security.procedures.unrestricted setting »). `NEO4J_AUTH=none` écrit `dbms.security.auth_enabled=false`.

Conséquences (déduites, `(non verifie)` par exécution) :
- avec `neo4j:5.26.34`, GDS 2.13.15 est téléchargé au démarrage → le conteneur doit avoir accès à Internet (attention aux proxys) ;
- épingler le tag complet (`neo4j:5.26.34`) plutôt que `neo4j:5.26` : si l'image passe à un patch absent de `versions.json`, le script affiche « No compatible "graph-data-science" plugin found » et démarre sans GDS ;
- si l'on définit soi-même `NEO4J_dbms_security_procedures_unrestricted`, y inclure `gds.*`.

**Allow-listing** (https://neo4j.com/docs/operations-manual/5/security/securing-extensions/) :
- `dbms.security.procedures.unrestricted` : « For security reasons, procedures and functions that use internal APIs are disabled by default. » — GDS en a besoin (`gds.*`).
- `dbms.security.procedures.allowlist` : défaut `*` (« all libraries in the plugins directory will be loaded ») ; « If using this setting, no extensions other than those listed will be loaded. » → ne la définir que si nécessaire, et alors y mettre `gds.*`.

### 9.6 (exemple adapté) Séquence Docker complète pour le projet

Non exécutée (consigne : ne pas toucher aux conteneurs).

```bash
mkdir -p $HOME/neo4j/data $HOME/neo4j/dumps $HOME/neo4j/plugins
cp recommendations-5.26.dump $HOME/neo4j/dumps/neo4j.dump

# 1) chargement hors ligne
docker run --interactive --tty --rm \
    --volume=$HOME/neo4j/data:/data \
    --volume=$HOME/neo4j/dumps:/backups \
    neo4j/neo4j-admin:5.26.34 \
neo4j-admin database load neo4j --from-path=/backups --overwrite-destination=true

# 2) serveur + GDS
docker run --detach --name neo4j-reco \
    --publish=7474:7474 --publish=7687:7687 \
    --volume=$HOME/neo4j/data:/data \
    --volume=$HOME/neo4j/plugins:/plugins \
    --env NEO4J_AUTH=neo4j/your_password \
    --env NEO4J_PLUGINS='["graph-data-science"]' \
    --env NEO4J_server_memory_heap_initial__size=2G \
    --env NEO4J_server_memory_heap_max__size=4G \
    --env NEO4J_server_memory_pagecache_size=1G \
    neo4j:5.26.34
```

Sous **Windows PowerShell 5.1** `(non verifie)` : remplacer `\` par l'accent grave `` ` `` en fin de ligne, `$HOME/neo4j/…` par un chemin Windows entre guillemets, et protéger les guillemets internes du JSON, p. ex. `--env 'NEO4J_PLUGINS=[\"graph-data-science\"]'` (PowerShell 5.1 retire sinon les guillemets doubles passés à un exécutable natif). Les valeurs mémoire sont des suggestions du rédacteur, pas des valeurs documentées.

---

## 10. Neo4j 5.26 Community + GDS dans Google Colab (sans Docker ni systemd)

Aucune page officielle ne décrit Colab : la recette assemble des commandes **documentées pour une installation tarball Linux** ; tout ce qui est propre à Colab est marqué `(non verifie)`. **La recette n'a pas été exécutée.**

### 10.1 Éléments vérifiés

| Élément | Fait vérifié | Source |
|---|---|---|
| Java | OpenJDK 17 ou 21 ; la doc Debian donne `sudo apt install openjdk-21-jre` et, pour choisir la JVM par défaut, `update-java-alternatives --list` puis `sudo update-java-alternatives --jre --set <java21name>` (ex. `java-1.21.0-openjdk-amd64 2111 /usr/lib/jvm/java-1.21.0-openjdk-amd64`) | https://neo4j.com/docs/operations-manual/5/installation/linux/debian/ |
| Paquets Ubuntu 22.04 | `openjdk-21-jre-headless` et `openjdk-17-jre-headless` existent pour jammy **(observé)** | https://launchpad.net/ubuntu/jammy/+package/openjdk-21-jre-headless |
| Tarball | `tar zxf neo4j-enterprise-5.26.34-unix.tar.gz` dans la doc ; URL Community **(observé)** `https://dist.neo4j.org/neo4j-community-5.26.34-unix.tar.gz` | https://neo4j.com/docs/operations-manual/5/installation/linux/tarball/ |
| Contenu du tarball **(observé, lecture en flux)** | `bin/neo4j`, `bin/neo4j-admin`, `bin/cypher-shell`, `conf/neo4j.conf`, `plugins/` (seulement un `README.txt`), `labs/apoc-5.26.34-core.jar`, `products/neo4j-genai-plugin-5.26.34.jar`, `products/neo4j-fleet-management-plugin-1.3.0-v5.jar` — **pas de jar GDS** | tarball lui-même |
| Choix de la JVM | le script `bin/neo4j` utilise `$JAVA_HOME/bin/java` si `JAVA_HOME` est défini, sinon `which java` **(observé)** | tarball, `bin/neo4j` |
| Mot de passe initial | `neo4j-admin dbms set-initial-password <password>` — « intended to be used only once, before the first startup of the database » ; longueur minimale 8 | https://neo4j.com/docs/operations-manual/5/configuration/set-initial-password/ |
| Désactiver l'authentification | `dbms.security.auth_enabled` (booléen, défaut `true`) ; le `neo4j.conf` livré contient la ligne commentée `#dbms.security.auth_enabled=false` | https://neo4j.com/docs/operations-manual/5/configuration/configuration-settings/ + tarball |
| Installer GDS | copier le jar dans `plugins/`, ajouter `dbms.security.procedures.unrestricted=gds.*`, redémarrer | https://neo4j.com/docs/graph-data-science/2.13/installation/neo4j-server/ |
| Lignes de configuration | `server.memory.heap.initial_size`, `server.memory.heap.max_size`, `server.memory.pagecache.size`, `server.default_listen_address` (défaut `localhost`), `server.bolt.listen_address` (défaut `:7687`), `server.http.listen_address` (`:7474`) | https://neo4j.com/docs/operations-manual/5/configuration/configuration-settings/ ; https://neo4j.com/docs/operations-manual/5/configuration/ports/ |
| Format de `neo4j.conf` | `clé=valeur`, `#` = commentaire, pas de commentaire en fin de ligne ; « strict validation enabled by default. It prevents Neo4j from starting if the neo4j.conf file contains typos, incorrect information, or duplicates (except for `server.jvm.additional`) » | https://neo4j.com/docs/operations-manual/5/configuration/neo4j-conf/ |
| Démarrage | « To run Neo4j as a console application, use: `<NEO4J_HOME>/bin/neo4j console`. To run Neo4j in a background process, use: `<NEO4J_HOME>/bin/neo4j start`. » ; aussi `neo4j status`, `neo4j stop` | https://neo4j.com/docs/operations-manual/5/installation/linux/tarball/ ; https://neo4j.com/docs/operations-manual/5/tools/neo4j-admin/ |
| Utilisateur root | la doc recommande de créer un utilisateur `neo4j` (`groupadd neo4j`, `useradd -g neo4j neo4j -s /bin/bash`, `chown -R neo4j:adm …`) et d'exécuter `neo4j-admin` « as the `neo4j` user to ensure the appropriate file permissions ». **(observé)** : le script `bin/neo4j` du tarball ne contient **aucun** test sur l'utilisateur root. Comportement réel en root `(non verifie)` | tarball + pages ci-dessus |
| Attente de Bolt | `driver.verify_connectivity()` | https://neo4j.com/docs/python-manual/5/connect/ |

Dans le `neo4j.conf` par défaut **(observé)**, les seules clés actives sont `server.directories.import=import`, `server.bolt.enabled=true`, `server.http.enabled=true`, `server.https.enabled=false`, `db.tx_log.rotation.retention_policy=2 days 2G`, des `server.jvm.additional=…` et `server.windows_service_name=neo4j` ; les clés ajoutées ci-dessous y sont commentées (`#…`), il n'y a donc pas de doublon **à la première exécution**. Le fichier se termine par un saut de ligne.

### 10.2 Recette minimale

Cellule 1 — installation (shell) :

```bash
%%bash
set -e
NEO_VER=5.26.34
GDS_VER=2.13.15
export NEO4J_HOME=/content/neo4j-community-${NEO_VER}

# Java 21 (paquet vérifié pour Ubuntu 22.04 ; version d'Ubuntu de Colab : (non verifie))
apt-get update -qq
apt-get install -y -qq openjdk-21-jre-headless
update-java-alternatives --list                                   # documenté : "nom priorité chemin"
# JAVA_HOME = 3e colonne de la ligne Java 21 (bin/neo4j et bin/neo4j-admin utilisent $JAVA_HOME/bin/java) -- extraction (non verifie)
export JAVA_HOME=$(update-java-alternatives --list | awk '/1\.21\.0-openjdk/ {print $3; exit}')
"${JAVA_HOME}/bin/java" -version

# Neo4j Community (URL vérifiée par HEAD)
cd /content
wget -q https://dist.neo4j.org/neo4j-community-${NEO_VER}-unix.tar.gz
tar zxf neo4j-community-${NEO_VER}-unix.tar.gz

# GDS (URL vérifiée par HEAD ; couple 5.26.34 / 2.13.15 d'après versions.json)
wget -q -P ${NEO4J_HOME}/plugins https://graphdatascience.ninja/neo4j-graph-data-science-${GDS_VER}.jar

# neo4j.conf : ajout idempotent (un doublon bloque le démarrage)
CONF=${NEO4J_HOME}/conf/neo4j.conf
add() { grep -q "^$1=" "$CONF" || echo "$1=$2" >> "$CONF"; }
add dbms.security.procedures.unrestricted 'gds.*'
add server.memory.heap.initial_size 2g                            # valeurs : choix du rédacteur (non verifie)
add server.memory.heap.max_size 4g
add server.memory.pagecache.size 1g
# Variante sans authentification :  add dbms.security.auth_enabled false

# Mot de passe initial (>= 8 caractères), avant le premier démarrage
${NEO4J_HOME}/bin/neo4j-admin dbms set-initial-password 'MotDePasse-8car'

# Dump du projet : le fichier doit s'appeler <database>.dump ; serveur arrêté
mkdir -p /content/dumps
wget -q -O /content/dumps/neo4j.dump \
  https://raw.githubusercontent.com/neo4j-graph-examples/recommendations/main/data/recommendations-5.26.dump
${NEO4J_HOME}/bin/neo4j-admin database load neo4j --from-path=/content/dumps --overwrite-destination=true
```

Cellule 2 — démarrage (shell) :

```bash
%%bash
export NEO4J_HOME=/content/neo4j-community-5.26.34
# Même JVM que pour l'installation (chemin attendu d'après la doc Neo4j : /usr/lib/jvm/java-1.21.0-openjdk-amd64)
export JAVA_HOME=$(update-java-alternatives --list | awk '/1\.21\.0-openjdk/ {print $3; exit}')
${NEO4J_HOME}/bin/neo4j start
sleep 5
${NEO4J_HOME}/bin/neo4j status
```

Cellule 3 — pilotes Python et attente de Bolt :

```python
%pip install -q "neo4j~=5.28" "graphdatascience==1.22"   # ou graphdatascience==2.4 (API snake_case, cf. §11)

import time
from neo4j import GraphDatabase

URI = "neo4j://localhost:7687"
AUTH = ("neo4j", "MotDePasse-8car")       # auth=None si dbms.security.auth_enabled=false

driver = GraphDatabase.driver(URI, auth=AUTH)
for _ in range(60):                        # jusqu'à ~2 minutes
    try:
        driver.verify_connectivity()
        break
    except Exception:
        time.sleep(2)
else:
    raise RuntimeError("Neo4j ne répond pas sur Bolt ; consulter logs/neo4j.log et logs/debug.log")

records, summary, keys = driver.execute_query("RETURN gds.version() AS v", database_="neo4j")
print(records[0]["v"])                     # attendu : 2.13.15
print(driver.execute_query("MATCH (n) RETURN count(n) AS n", database_="neo4j").records[0]["n"])   # attendu : 28863 (non verifie)
```

### 10.3 Lignes non vérifiées par la documentation (à tester)

| Ligne / hypothèse | Statut |
|---|---|
| Colab = Ubuntu 22.04, utilisateur root, `apt-get` disponible sans `sudo` | `(non verifie)` |
| `apt-get install -y -qq openjdk-21-jre-headless` (la doc Neo4j cite `openjdk-21-jre` ; le paquet `-headless` existe pour jammy) | nom de paquet vérifié, exécution `(non verifie)` |
| `JAVA_HOME` extrait de `update-java-alternatives --list` (3ᵉ colonne de la ligne `java-1.21.0-openjdk-…`) | format de sortie et chemin `/usr/lib/jvm/java-1.21.0-openjdk-amd64` cités en exemple par la doc Neo4j ; présence de la commande et du chemin sur Colab `(non verifie)` — si l'extraction échoue, la cellule 1 s'arrête sur `java -version` (`set -e`) : définir alors `JAVA_HOME` à la main ; sans `JAVA_HOME`, c'est le `java` du `PATH` (version quelconque) qui serait utilisé |
| `neo4j start` exécuté en root, et survie du processus après la fin de la cellule | `(non verifie)` — repli : `subprocess.Popen([f"{NEO4J_HOME}/bin/neo4j", "console"])` depuis Python |
| Tailles mémoire `2g` / `4g` / `1g` | choix du rédacteur ; RAM de la VM Colab `(non verifie)` |
| Chargement de `recommendations-5.26.dump` (issu de 5.26.8) par 5.26.34 | `(non verifie)` |
| GDS 2.13.15 chargé sans erreur par Neo4j 5.26.34 Community avec Java 21 | couple issu de `versions.json` ; exécution `(non verifie)` |
| `neo4j://localhost:7687` (schéma des exemples du manuel) | schémas documentés par l'API 5.28 : `bolt://host[:port]` (pilote direct, `BoltDriver`) et `neo4j://host[:port]` (pilote avec routage, `Neo4jDriver`) ; les deux conviennent pour une instance unique, `bolt://localhost:7687` étant l'alternative si le routage pose problème |
| Version de Python de Colab compatible avec `graphdatascience` (1.22 : `>= 3.10, < 3.15` ; 2.4 : `>= 3.11, < 3.16`) | `(non verifie)` |
| Ré-exécution de la cellule 1 : `tar` écrase l'installation, `set-initial-password` et `database load` supposent un serveur **arrêté** | à faire seulement après `neo4j stop` |

---

## 11. API Python

### 11.1 Pilote officiel `neo4j` (série 5.28)

Installation et compatibilité (https://neo4j.com/docs/python-manual/5/install/) :

```
pip install neo4j~=5.28
```

> « The latest driver in the `5.28.x` series supports connection to Neo4j instances version 4.4.x, 5.x, 2025.x, and 2026.x. » — Python >= 3.7.

**(observé, PyPI)** : dernier 5.x = 5.28.8 ; la branche courante est 6.x (6.4.1, Python >= 3.10) ; `graphdatascience` accepte `neo4j>=5.26.0,<7.0`.

**Connexion** (https://neo4j.com/docs/python-manual/5/connect/ ; signature : https://neo4j.com/docs/api/python-driver/5.28/api.html) :

```python
from neo4j import GraphDatabase

# URI examples: "neo4j://localhost", "neo4j+s://xxx.databases.neo4j.io"
URI = "<database-uri>"
AUTH = ("<username>", "<password>")

with GraphDatabase.driver(URI, auth=AUTH) as driver:
    driver.verify_connectivity()
```

- Signature : `classmethod driver(uri, *, auth=None, **config)` ; `auth` peut être un tuple `("neo4j", "password")` (authentification « basic » implicite).
- Schémas d'URI documentés : `bolt://host[:port]`, `bolt+ssc://`, `bolt+s://` (connexion directe, `BoltDriver`) ; `neo4j://host[:port][?routing_context]`, `neo4j+ssc://`, `neo4j+s://` (routage, `Neo4jDriver`).
- « Creating a `Driver` instance only provides information on how to access the database, but does not actually establish a connection. » ; « `Driver` objects are immutable, thread-safe, and expensive to create, so your application should create only one instance ».
- Fermer : `driver.close()` (ou bloc `with`).

**`execute_query`** (https://neo4j.com/docs/python-manual/5/query-simple/) — signature de l'API 5.28 :

```
execute_query(query, parameters_=None, routing_=neo4j.RoutingControl.WRITE, database_=None,
              impersonated_user_=None, bookmark_manager_=self.execute_query_bookmark_manager,
              auth_=None, result_transformer_=Result.to_eager_result, **kwargs)
```

```python
records, summary, keys = driver.execute_query("""
    MATCH (p:Person)-[:KNOWS]->(:Person)
    RETURN p.name AS name
    """,
    database_="<database-name>",
)
for record in records:
    print(record.data())  # obtain record as dict

driver.execute_query(
    "MERGE (:Person {name: $name})",
    name="Alice", age=42,                 # paramètres Cypher en arguments nommés…
    database_="<database-name>",
)
driver.execute_query(
    "MERGE (:Person {name: $name})",
    parameters_={"name": "Alice", "age": 42},   # …ou dans un dictionnaire
    database_="<database-name>",
)
```

- Résultat par défaut : `EagerResult(records, summary, keys)`.
- Les paramètres de configuration portent un suffixe `_` : `database_` (« It is recommended to always specify the database explicitly »), `routing_="r"` (lecture), `parameters_`, `result_transformer_`.
- « None of your keyword query parameters may end with a single underscore. »
- Ne jamais concaténer de valeurs dans la requête : utiliser des paramètres (`$name`).

**Résultat en DataFrame pandas** (https://neo4j.com/docs/python-manual/5/transformers/) :

```python
import neo4j

pandas_df = driver.execute_query(
    "UNWIND range(1, 10) AS n RETURN n, n+1 AS m",
    database_="<database-name>",
    result_transformer_=neo4j.Result.to_df
)
```

`Result.to_df(expand=False, parse_dates=False)` ; pour passer des arguments : `result_transformer_=lambda res: res.to_df(True)`. « This method is only available if the `pandas` library is installed. » Autre transformateur fourni : `neo4j.Result.graph`.

**Sessions et transactions** (https://neo4j.com/docs/python-manual/5/transactions/ et …/query-advanced/) :

```python
def match_person_nodes(tx, name_filter):
    result = tx.run("""
        MATCH (p:Person) WHERE p.name STARTS WITH $filter
        RETURN p.name AS name ORDER BY name
        """, filter=name_filter)
    return list(result)  # return a list of Record objects

with driver.session(database="<database-name>") as session:
    people = session.execute_read(match_person_nodes, "Al")

# transaction explicite
with driver.session(database="<database-name>") as session:
    with session.begin_transaction() as tx:
        tx.run("<QUERY 1>")
        tx.commit()

# transaction implicite (auto-commit) : obligatoire pour CALL { … } IN TRANSACTIONS
with driver.session(database="<database-name>") as session:
    result = session.run("""
        LOAD CSV FROM 'https://data.neo4j.com/bands/artists.csv' AS line
        CALL {
            WITH line
            MERGE (:Artist {name: line[1], age: toInteger(line[2])})
        } IN TRANSACTIONS OF 2 ROWS
    """)
    print(result.consume().counters)
```

- Méthodes : `Driver.session(**config)`, `Session.execute_read(transaction_function, *args, **kwargs)`, `Session.execute_write(...)`, `Session.run(query, parameters=None, **kwargs)`, `Session.begin_transaction()`, `Transaction.run()`, `Transaction.commit()`, `Transaction.rollback()`.
- Méthodes de `Result` : `value(key=0, default=None)`, `fetch(n)`, `single(strict=False)`, `data(*keys)`, `to_df(expand, parse_dates)`, `graph()`, `consume()`.
- « Transaction functions should never return the `Result` object directly. » ; « Sessions are not thread safe ».
- « The methods `.execute_read()` and `.execute_write()` have replaced `.read_transaction()` and `.write_transaction()`, which are deprecated in version 5.x and will be removed in version 6.0. » — l'exemple `code/python/example.py` du dépôt recommendations utilise encore `session.read_transaction` et `pip3 install neo4j-driver`.

### 11.2 Client `graphdatascience`

Installation : `pip install graphdatascience` (dernière version) ou `pip install graphdatascience==1.22`.

Compatibilité (https://neo4j.com/docs/graph-data-science-client/current/installation/ et https://neo4j.com/docs/graph-data-science-client/1.22/installation/) :

| Client | GDS | Python | Pilote `neo4j` |
|---|---|---|---|
| `2.4` (courant) | `>= 2.13, < 2.28, < 2026.11` | `>= 3.11, < 3.16` | `>= 5.26.0, < 7.0.0` |
| `2.0` | `>= 2.13, < 2.28, < 2026.9` | `>= 3.10, < 3.15` | `>= 5.26.0, < 7.0.0` |
| `1.22` (dernière 1.x) | `>= 2.6, < 2.28, < 2026.6` | `>= 3.10, < 3.15` | `>= 4.4.12, < 7.0.0` |

GDS 2.13 est donc la version **minimale** supportée par la série 2.x du client, et les deux séries conviennent pour le projet.

> « Version 2.0 of the GDS Python Client makes the V2 API the default and only API of the client. » — https://neo4j.com/docs/graph-data-science-client/current/migration-from-1x/

Principes de l'API 2.x : noms d'algorithmes et de paramètres en snake_case ; plus de préfixes `gds.alpha` / `gds.beta` ; les modes `stats`, `mutate`, `write`, `train` renvoient des objets typés (attributs snake_case, p. ex. `result.write_millis`) au lieu d'une `Series` pandas ; `stream` renvoie toujours un `DataFrame`.

Composition de la syntaxe 1.x (doc 1.22) :

```
result = gds[.<tier>].<algorithm>.<execution-mode>[.<estimate>](
  G: Graph,
  **configuration: dict[str, any]
)
```

Correspondance vérifiée (colonne 1.22 : https://neo4j.com/docs/graph-data-science-client/1.22/ ; colonne 2.4 : https://neo4j.com/docs/graph-data-science-client/current/) :

| Action | Client 1.22 (camelCase) | Client 2.4 (snake_case) |
|---|---|---|
| Connexion | `gds = GraphDataScience(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD), database="neo4j")` | identique |
| Depuis un pilote existant | `GraphDataScience.from_neo4j_driver(...)` | le constructeur accepte directement un pilote : `__init__(endpoint: str \| Driver \| QueryRunner, auth: tuple[str, str] \| None = None, aura_ds: bool \| None = None, database: str \| None = None, arrow: str \| bool = True, bookmarks=None, show_progress: bool = True, arrow_client_options=None)` |
| Version / licence | `gds.server_version()`, `gds.is_licensed()` | `gds.server_version()`, `gds.is_licensed()` ; `gds.verify_connectivity()` est documenté pour les sessions Aura (disponibilité avec le plugin `(non verifie)`) |
| Changer de base | `gds.set_database("my-db")` | `gds.set_database("other-db")` |
| Requête Cypher | `gds.run_cypher(query, params, database)` → `DataFrame` | `run_cypher(query: str, params: dict[str, Any] \| None = None, database: str \| None = None, mode: QueryMode \| Literal['READ', 'WRITE'] = QueryMode.WRITE, auto_commit: bool = False) → DataFrame` ; toujours ré-essayée, sauf `auto_commit=True` (obligatoire pour `CALL { … } IN TRANSACTIONS`) |
| Projection native | `G, result = gds.graph.project("offices", ["City"], "FLY_TO", readConcurrency=4)` | `G, result = gds.graph.project.native("offices", ["City"], "FLY_TO", read_concurrency=4)` |
| Projection Cypher | `G, result = gds.graph.cypher.project("""… RETURN gds.graph.project($graph_name, n, m, {…})""", database="neo4j", graph_name="offices")` | `G, result = gds.graph.project.cypher(query="""… RETURN gds.graph.project('offices-cypher', source, target, {…})""")` |
| Graphe déjà projeté | `G = gds.graph.get("offices")` | identique |
| Depuis des DataFrames | `G = gds.graph.construct("my-graph", nodes, relationships)` | identique |
| Catalogue | `gds.graph.list()`, `gds.graph.exists("offices")`, `gds.graph.drop(G)` (= `G.drop()`) | identique |
| FastRP | `gds.fastRP.write(G, featureProperties=["community"], embeddingDimension=256, propertyRatio=0.3, relationshipWeightProperty="cost", writeProperty="embedding")` ; `gds.fastRP.stream(G, embeddingDimension=…)` (règle de composition) | `gds.fast_rp.write(G, feature_properties=["community"], embedding_dimension=256, property_ratio=0.3, relationship_weight_property="cost", write_property="embedding")` ; signature de référence : `stream(G: Graph, embedding_dimension: int, iteration_weights: list[float] = [0.0, 1.0, 1.0], normalization_strength: float = 0.0, node_self_influence: float = 0.0, property_ratio: float = 0.0, feature_properties: list[str] \| None = None, relationship_types: list[str] = ['*'], node_labels: list[str] = ['*'], …, relationship_weight_property: str \| None = None, random_seed: int \| None = None, result_as_vector: bool = False) → DataFrame` ; `mutate(G, mutate_property, embedding_dimension, …)` ; `write(G, write_property, embedding_dimension, …)` |
| PageRank | `gds.pageRank.stream(G, dampingFactor=0.5)` ; `gds.pageRank.mutate(G, tolerance=0.5, mutateProperty="rank")` | `gds.page_rank.stream(G, damping_factor=0.5)` ; `gds.page_rank.mutate(G, tolerance=0.5, mutate_property="rank")` |
| Louvain / degré | `gds.louvain.mutate(G, maxIterations=5, mutateProperty="community")` ; `gds.degree.mutate(G, mutateProperty="degree")` | `gds.louvain.mutate(G, max_iterations=5, mutate_property="community")` ; `gds.degree_centrality.mutate(G, mutate_property="degree")` |
| Dijkstra | `gds.shortestPath.dijkstra.stream(G, …)` | `gds.shortest_path.dijkstra.stream(G, source_node=source_id, target_nodes=target_id, relationship_weight_property="cost")` |
| Lire des propriétés | `gds.graph.nodeProperty.stream(G, node_property="degree")` ; `gds.graph.nodeProperties.stream(G, node_properties=["population"], db_node_properties=["name"])` | `gds.graph.node_property.stream(G, node_property="population")` ; `gds.graph.node_properties.stream(G, node_properties=["population"], db_node_properties=["name"])` |
| Topologie | `gds.beta.graph.relationships.stream(G).by_rel_type()` | `gds.graph.relationships.stream(G).by_rel_type()` |
| Identifiant de nœud | `gds.find_node_id(["City"], {"name": "Boston"})` | `gds.util.find_node_id(["City"], {"name": "Boston"})` |
| LP topologique | `gds.alpha.linkprediction.adamicAdar(node1, node2)` | `gds.topological_link_prediction.adamic_adar(node1, node2)` |
| Pipeline LP : création | `pipe, _ = gds.beta.pipeline.linkPrediction.create("lp-pipe")` ou `pipe = gds.lp_pipe("my-pipe")` | `pipe, _ = gds.pipeline.link_prediction.create("lp-pipe")` |
| Pipeline LP : méthodes | `addNodeProperty`, `addFeature`, `configureSplit`, `addLogisticRegression`, `addRandomForest`, `addMLP`, `configureAutoTuning`, `train`, `train_estimate`, `feature_steps`, `node_property_steps`, `split_config`, `parameter_space`, `auto_tuning_config`, `drop` | `add_node_property`, `add_feature`, `configure_split`, `add_logistic_regression`, `add_random_forest`, `add_mlp`, `configure_auto_tuning`, `train`, `train_estimate`, `details`, `name`, `exists`, `drop` |
| Modèle LP | `predict_stream(G, **config)`, `predict_mutate(G, **config)`, `metrics()`, `best_parameters()`, `link_features()`, `node_property_steps()` | `predict_stream(G, *, relationship_types=None, sample_rate=1.0, source_node_label=None, target_node_label=None, threshold=None, top_k=None, top_n=None, …) → DataFrame` ; `predict_mutate(G, mutate_relationship_type, *, mutate_property='probability', …)` ; `predict_estimate` ; `metrics`, `best_parameters`, `node_property_steps` |
| Modèle : catalogue | `gds.model.get("nom")`, `gds.model.drop(model)` | `gds.pipeline.link_prediction.get_model("nom") → LinkPredictionModel` ; `gds.pipeline.link_prediction.get("pipe")` ; `gds.model.list()`, `gds.model.exists("nom")`, `gds.model.drop("nom")` ; sur l'objet : `model.drop()`, `model.details()` |
| Fermer | `gds.close()` | `gds.close()` |

Objet `Graph` (les deux séries) : `G.name()`, `G.node_count()`, `G.relationship_count()`, `G.node_labels()`, `G.relationship_types()`, `G.node_properties()`, `G.relationship_properties()`, `G.density()`, `G.memory_usage()`, `G.exists()`, `G.drop()`. En 1.22 `G.node_properties("City")` renvoie une liste ; en 2.4 on écrit `G.node_properties()["City"]`. Un graphe peut servir de gestionnaire de contexte (`with gds.graph.project(...)[0] as G_tmp:`), il est alors supprimé en sortie de bloc.

`gds.graph.construct(graph_name, nodes, relationships, concurrency=4, undirected_relationship_types=None)` — colonnes attendues : nœuds `nodeId`, `labels`, puis propriétés ; relations `sourceNodeId`, `targetNodeId`, `relationshipType`, puis propriétés. Sans serveur Arrow (édition Community) la construction passe par Bolt : « performance can be impacted for large graphs. It is possible that socket connection with the database times out. » Sources : https://neo4j.com/docs/graph-data-science-client/1.22/graph-object/ et https://neo4j.com/docs/graph-data-science-client/current/load-from-pandas/

**Pipeline LP — exemple officiel, client 1.22** (https://neo4j.com/docs/graph-data-science-client/1.22/pipelines/) :

```python
G, project_result = gds.graph.project("person_graph", "Person", {"KNOWS": {"orientation":"UNDIRECTED"}})

pipe, _ = gds.beta.pipeline.linkPrediction.create("lp-pipe")

# Add FastRP as a property step producing "embedding" node properties
pipe.addNodeProperty("fastRP", embeddingDimension=128, mutateProperty="embedding", randomSeed=1337)

# Combine our "embedding" node properties with Hadamard to create link features for training
pipe.addFeature("hadamard", nodeProperties=["embedding"])

# Specify the fractions we want for our dataset split
pipe.configureSplit(trainFraction=0.2, testFraction=0.2, validationFolds=2)

# Add a random forest model with tuning over `maxDepth`
pipe.addRandomForest(maxDepth=(2, 20))

# Train the pipeline and produce a model named "friend-recommender"
friend_recommender, train_result = pipe.train(
    G,
    modelName="friend-recommender",
    targetRelationshipType="KNOWS",
    randomSeed=42
)
assert train_result["trainMillis"] >= 0

metrics = friend_recommender.metrics()
assert "AUCPR" in metrics

mutate_result = friend_recommender.predict_mutate(G, topN=5, mutateRelationshipType="PRED_REL")
assert mutate_result["relationshipsWritten"] == 5 * 2  # Undirected relationships
```

**Même exemple, client 2.4** (https://neo4j.com/docs/graph-data-science-client/current/pipelines/) :

```python
G, project_result = gds.graph.project.cypher(
    query="""
    MATCH (p:Person)-[r:KNOWS]->(q:Person)
    RETURN gds.graph.project(
        'person_graph',
        p,
        q,
        {
            sourceNodeLabels: labels(p),
            targetNodeLabels: labels(q),
            relationshipType: type(r)
        },
        { undirectedRelationshipTypes: ["KNOWS"] }
    )
    """
)

pipe, _ = gds.pipeline.link_prediction.create("lp-pipe")
pipe.add_node_property("fastRP", embedding_dimension=128, mutate_property="embedding", random_seed=1337)
pipe.add_feature("hadamard", node_properties=["embedding"])
steps = pipe.details().feature_steps
pipe.configure_split(train_fraction=0.2, test_fraction=0.2, validation_folds=2)
pipe.add_random_forest(max_depth=(2, 20))

friend_recommender, train_result = pipe.train(
    G,
    model_name="friend-recommender",
    target_relationship_type="KNOWS",
    random_seed=42
)
assert train_result.train_millis >= 0

metrics = friend_recommender.metrics()
mutate_result = friend_recommender.predict_mutate(G, "PRED_REL", top_n=5)
```

Signatures 2.4 relevées dans la référence d'API (https://neo4j.com/docs/graph-data-science-client/current/api/ — pages `plugin/graphdatascience/`, `endpoints/node_embedding_endpoints/`, `endpoints/pipeline_endpoints/`, `endpoints/model_endpoints/`) :

```
gds.pipeline.link_prediction.create(pipeline_name: str) → tuple[LinkPredictionPipeline, LinkPredictionPipelineInfoResult]
pipe.add_node_property(task_name: str, **config: Any)
pipe.add_feature(feature_type: str, *, node_properties: list[str])
pipe.configure_split(*, negative_relationship_type: str | None = None, negative_sampling_ratio: float = 1.0,
                     test_fraction: float = 0.1, train_fraction: float = 0.1, validation_folds: int = 3)
pipe.add_logistic_regression(*, batch_size=100, class_weights=None, focus_weight=0.0, learning_rate=0.001,
                             max_epochs=100, min_epochs=1, patience=1, penalty=0.0, tolerance=0.001)
pipe.train(G: Graph, *, model_name: str, metrics: list[str] = ['AUCPR'], negative_class_weight: float = 1.0,
           source_node_label: str = '*', target_node_label: str = '*', target_relationship_type: str,
           store_model_to_disk: bool = False, random_seed=None, …) → tuple[LinkPredictionModel, LinkPredictionPipelineTrainResult]
```

Les plages d'hyperparamètres s'écrivent en tuple Python : « `(x, y)` is the same as `{range: [x, y]}` ».

Autres points :
- Limitation : « The GDS Python client is not compatible with Python's `multiprocessing` or any operations that rely on forking. » (https://neo4j.com/docs/graph-data-science-client/current/known-limitations/)
- Client 1.x : les méthodes sont résolues dynamiquement (`__getattr__`), donc pas d'auto-complétion (`dir(gds)` ne les liste pas).
- Jeux intégrés au client (page « Datasets ») : Cora, Karate club, IMDB, LastFM, OGB — pas de MovieLens.

---

## 12. PyTorch Geometric — API d'explicabilité

Documentation utilisée : `https://pytorch-geometric.readthedocs.io/en/stable/…` (version affichée : `2.8.0.post1`).

### 12.1 Version et installation

- « PyG is available for Python 3.10 to Python 3.14. »
- « From PyG 2.3 onwards, you can install and use PyG without any external library required except for PyTorch. For this, simply run: `pip install torch_geometric` »
- Bibliothèques optionnelles (`pyg-lib`, `torch-scatter`, `torch-sparse`) : `pip install pyg_lib torch_scatter torch_sparse -f https://data.pyg.org/whl/torch-${TORCH}+${CUDA}.html` ; « For a basic usage of PyG, these dependencies are fully optional. »
- « Conda packages are no longer available since PyTorch `>2.5.0`. Please use `pip` instead. »
- « We do not recommend installation as a root user on your system Python. »

Source : https://pytorch-geometric.readthedocs.io/en/stable/install/installation.html

**Commande utilisée dans les notebooks Colab officiels** (cellule d'installation recopiée du notebook « Introduction: Hands-on Graph Neural Networks », lié depuis https://pytorch-geometric.readthedocs.io/en/stable/get_started/colabs.html) :

```python
# Install required packages.
import os
import torch
os.environ['TORCH'] = torch.__version__
print(torch.__version__)

!pip install -q torch-scatter -f https://data.pyg.org/whl/torch-${TORCH}.html
!pip install -q torch-sparse -f https://data.pyg.org/whl/torch-${TORCH}.html
!pip install -q git+https://github.com/pyg-team/pytorch_geometric.git
```

Le notebook officiel « Link Prediction on MovieLens » (https://colab.research.google.com/drive/1xpzn1Nvai1ygd_P5Yambc_oe4VBPK_ZT) ajoute `!pip install pyg-lib -f https://data.pyg.org/whl/nightly/torch-${TORCH}.html` ; le notebook « Explaining GNN Model Predictions using Captum » ajoute `!pip install -q captum`. Ces cellules installent la version de développement (branche `master`) ; pour un projet reproductible, `pip install torch_geometric==2.8.1` (commande de la doc, version PyPI) est préférable. Disponibilité de roues `torch-scatter` / `torch-sparse` pour la version de PyTorch de Colab : `(non verifie)`.

Avertissements de la doc : « PyG (2.3 and beyond) provides the `torch_geometric.explain` package » ; « The explanation APIs discussed here may change in the future » ; la page du module affiche encore « This module is in active development and may not be stable. Access requires installing PyG from master. »

### 12.2 `torch_geometric.explain.Explainer`

```
class Explainer(model: Module, algorithm: ExplainerAlgorithm,
                explanation_type: Union[ExplanationType, str],
                model_config: Union[ModelConfig, Dict[str, Any]],
                node_mask_type: Optional[Union[MaskType, str]] = None,
                edge_mask_type: Optional[Union[MaskType, str]] = None,
                threshold_config: Optional[ThresholdConfig] = None)
```

| Argument | Valeurs documentées |
|---|---|
| `model` | « The model to explain. » |
| `algorithm` | une instance d'`ExplainerAlgorithm` (§12.4) |
| `explanation_type` | `"model"` : « Explains the model prediction. » ; `"phenomenon"` : « Explains the phenomenon that the model is trying to predict. » — « the explanation algorithm will either compute their losses with respect to the model output (`"model"`) or the target output (`"phenomenon"`) » |
| `node_mask_type` | `None` (aucun masque) ; `"object"` (« Will mask each node. ») ; `"common_attributes"` (« Will mask each feature. ») ; `"attributes"` (« Will mask each feature across all nodes. ») |
| `edge_mask_type` | mêmes valeurs possibles que `node_mask_type` (défaut `None`) |
| `model_config` | `ModelConfig` ou dictionnaire (ci-dessous) |
| `threshold_config` | `ThresholdConfig(threshold_type, value)` : `"hard"` (valeurs sous `value` mises à 0, les autres à 1), `"topk"` (on garde les `value` plus grandes valeurs, les autres à 0), `"topk_hard"` (idem, valeurs gardées mises à 1) |

```
class ModelConfig(mode: Union[ModelMode, str], task_level: Union[ModelTaskLevel, str],
                  return_type: Optional[Union[ModelReturnType, str]] = None)
```

- `mode` : `"binary_classification"`, `"multiclass_classification"`, `"regression"` ;
- `task_level` : `"node"`, **`"edge"`** (« An edge-level prediction model »), `"graph"` ;
- `return_type` : `"raw"`, `"probs"`, `"log_probs"`.

Appel :

```
__call__(x: Union[Tensor, Dict[str, Tensor]],
         edge_index: Union[Tensor, Dict[Tuple[str, str, str], Tensor]],
         *, target: Optional[Tensor] = None,
         index: Optional[Union[int, Tensor]] = None, **kwargs) → Union[Explanation, HeteroExplanation]
```

- `target` : « If the explanation type is `"phenomenon"`, the target has to be provided. If the explanation type is `"model"`, the target should be set to `None` and will get automatically inferred. For classification tasks, the target needs to contain the class labels. »
- `index` : « The indices in the first-dimension of the model output to explain. Can be a single index or a tensor of indices. If set to `None`, all model outputs will be explained. »
- `**kwargs` : « additional arguments to pass to the GNN » (c'est par là que passe `edge_label_index`).
- Note : « If you get an error message like "Trying to backward through the graph a second time", make sure that the target you provided was computed with `torch.no_grad()`. »
- Autres méthodes : `get_prediction(*args, **kwargs)`, `get_masked_prediction(x, edge_index, node_mask=None, edge_mask=None, **kwargs)`, `get_target(prediction)` (en classification : étiquette de classe prédite).

Source : https://pytorch-geometric.readthedocs.io/en/stable/modules/explain.html

### 12.3 Objet `Explanation`

`Explanation` hérite de `Data` ; `node_mask` de forme `[num_nodes, 1]`, `[1, num_features]` ou `[num_nodes, num_features]` ; `edge_mask` de forme `[num_edges]`. Méthodes : `validate(raise_on_error=True)`, `get_explanation_subgraph()` (« all nodes and edges with zero attribution are masked out »), `get_complement_subgraph()`, `visualize_feature_importance(path=None, feat_labels=None, top_k=None)`, `visualize_graph(path=None, backend=None, node_labels=None)` (backends `"graphviz"`, `"networkx"`). Version hétérogène : `HeteroExplanation` (`node_mask_dict`, `edge_mask_dict`).

### 12.4 Algorithmes disponibles

Liste de la page du module : `ExplainerAlgorithm` (classe abstraite), `DummyExplainer`, `GNNExplainer`, `CaptumExplainer`, `PGExplainer`, `AttentionExplainer`, `GraphMaskExplainer`.

| Algorithme | Signature (doc) | Restrictions — **(observé)** méthode `supports()` du code source, branche `master` |
|---|---|---|
| `GNNExplainer` | `GNNExplainer(epochs: int = 100, lr: float = 0.01, **kwargs)` | aucune (`return True`) ; exemple officiel de prédiction de liens |
| `PGExplainer` | `PGExplainer(epochs: int, lr: float = 0.003, **kwargs)` | « only supports phenomenon explanations » ; **« only supports node-level or graph-level explanations »** → `task_level='edge'` refusé ; `node_mask_type` doit être `None` ; doit être entraîné via `explainer.algorithm.train(epoch, model, x, edge_index, target=target, index=index)` |
| `CaptumExplainer` | `CaptumExplainer(attribution_method: Union[str, Any], **kwargs)` | `node_mask_type` ∈ {`None`, `'attributes'`} ; en classification binaire `return_type` doit être `'probs'` ; méthodes : `IntegratedGradients`, `Saliency`, `InputXGradient`, `Deconvolution`, `ShapleyValueSampling`, `GuidedBackprop` ; nécessite `captum` |
| `AttentionExplainer` | `AttentionExplainer(reduce: str = 'max')` | « only supports model explanations » ; `node_mask_type` doit être `None` ; modèle à attention (`GATConv`, `GATv2Conv`, `TransformerConv`) |
| `GraphMaskExplainer` | `GraphMaskExplainer(num_layers: int, epochs: int = 100, lr: float = 0.01, penalty_scaling: int = 5, lambda_optimizer_lr: int = 0.01, init_lambda: int = 0.55, allowance: int = 0.03, allow_multiple_explanations: bool = False, log: bool = True, **kwargs)` | aucune (`return True`) |
| `DummyExplainer` | « A dummy explainer that returns random explanations (useful for testing purposes). » | aucune — utile comme ligne de base aléatoire |

Sources : pages `https://pytorch-geometric.readthedocs.io/en/stable/generated/torch_geometric.explain.algorithm.<Nom>.html` ; code : `https://github.com/pyg-team/pytorch_geometric/tree/master/torch_geometric/explain/algorithm`. Note sur `GNNExplainer` : le coefficient `edge_size` régularise la taille de l'explication ; « Consider adjusting the `edge_size` coefficient according to the average node degree in the dataset ». Que la version 2.8.1 publiée ait exactement les mêmes `supports()` que `master` : `(non verifie)`.

### 12.5 Expliquer une prédiction de lien (exemple officiel)

Extrait de `examples/explain/gnn_explainer_link_pred.py` (https://github.com/pyg-team/pytorch_geometric/blob/master/examples/explain/gnn_explainer_link_pred.py) :

```python
from torch_geometric.explain import Explainer, GNNExplainer, ModelConfig

class GCN(torch.nn.Module):
    ...
    def decode(self, z, edge_label_index):
        src, dst = edge_label_index
        return (z[src] * z[dst]).sum(dim=-1)

    def forward(self, x, edge_index, edge_label_index):
        z = model.encode(x, edge_index)
        return model.decode(z, edge_label_index).view(-1)

model_config = ModelConfig(
    mode='binary_classification',
    task_level='edge',
    return_type='raw',
)

# Explain model output for a single edge:
edge_label_index = val_data.edge_label_index[:, 0]

explainer = Explainer(
    model=model,
    explanation_type='model',
    algorithm=GNNExplainer(epochs=200),
    node_mask_type='attributes',
    edge_mask_type='object',
    model_config=model_config,
)
explanation = explainer(
    x=train_data.x,
    edge_index=train_data.edge_index,
    edge_label_index=edge_label_index,
)
print(f'Generated model explanations in {explanation.available_explanations}')

# Explain a selected target (phenomenon) for a single edge:
edge_label_index = val_data.edge_label_index[:, 0]
target = val_data.edge_label[0].unsqueeze(dim=0).long()

explainer = Explainer(
    model=model,
    explanation_type='phenomenon',
    algorithm=GNNExplainer(epochs=200),
    node_mask_type='attributes',
    edge_mask_type='object',
    model_config=model_config,
)
explanation = explainer(
    x=train_data.x,
    edge_index=train_data.edge_index,
    target=target,
    edge_label_index=edge_label_index,
)
```

À retenir :
- le modèle doit accepter `forward(x, edge_index, edge_label_index)` et renvoyer **un score par arête demandée** ; `edge_label_index` est transmis par `**kwargs` ;
- l'exemple explique **une** arête en ne passant qu'une colonne de `edge_label_index` (pas d'`index`) ; d'après la doc, `index` sélectionne des positions dans la première dimension de la sortie, ce qui permettrait de passer plusieurs arêtes puis `index=i` — combinaison `(non verifie)` par exécution ;
- avec `return_type='raw'` (logits), `CaptumExplainer` est refusé en classification binaire : faire renvoyer des probabilités (`sigmoid`) et déclarer `return_type='probs'` ;
- le graphe passé (`train_data.edge_index`) est le graphe de **message passing** ; l'arête à expliquer ne doit pas y figurer si l'on veut éviter une explication triviale (remarque du rédacteur) ;
- graphes hétérogènes (`HeteroData`, p. ex. User–Movie) : `Explainer` accepte `x_dict` / `edge_index_dict` et renvoie une `HeteroExplanation` ; exemple documenté avec `CaptumExplainer('IntegratedGradients')` pour la classification de nœuds ; explication de liens hétérogènes : pas d'exemple officiel trouvé `(non verifie)`.

Exemple de base de la doc (classification de nœuds) pour la forme générale :

```python
explainer = Explainer(
    model=model,
    algorithm=GNNExplainer(epochs=200),
    explanation_type='model',
    node_mask_type='attributes',
    edge_mask_type='object',
    model_config=dict(
        mode='multiclass_classification',
        task_level='node',
        return_type='log_probs',  # Model returns log probabilities.
    ),
)
explanation = explainer(data.x, data.edge_index, index=10)
print(explanation.edge_mask)
print(explanation.node_mask)
explanation.visualize_feature_importance(top_k=10)
explanation.visualize_graph()
```

Source : https://pytorch-geometric.readthedocs.io/en/stable/tutorial/explain.html

### 12.6 Métriques — `torch_geometric.explain.metric`

Export du module : `groundtruth_metrics`, `fidelity`, `characterization_score`, `fidelity_curve_auc`, `unfaithfulness` (importables aussi depuis `torch_geometric.explain`, p. ex. `from torch_geometric.explain import unfaithfulness`). Les formules ci-dessous sont le LaTeX des pages de doc.

**`fidelity(explainer: Explainer, explanation: Explanation) → Tuple[float, float]`**

> « Fidelity evaluates the contribution of the produced explanatory subgraph to the initial prediction, either by giving only the subgraph to the model (fidelity-) or by removing it from the entire graph (fidelity+). »

Explications de type « phenomenon » :

```latex
\textrm{fid}_{+} = \frac{1}{N} \sum_{i = 1}^N \| \mathbb{1}(\hat{y}_i = y_i) - \mathbb{1}( \hat{y}_i^{G_{C \setminus S}} = y_i) \|
\textrm{fid}_{-} = \frac{1}{N} \sum_{i = 1}^N \| \mathbb{1}(\hat{y}_i = y_i) - \mathbb{1}( \hat{y}_i^{G_S} = y_i) \|
```

Explications de type « model » :

```latex
\textrm{fid}_{+} = 1 - \frac{1}{N} \sum_{i = 1}^N \mathbb{1}( \hat{y}_i^{G_{C \setminus S}} = \hat{y}_i)
\textrm{fid}_{-} = 1 - \frac{1}{N} \sum_{i = 1}^N \mathbb{1}( \hat{y}_i^{G_S} = \hat{y}_i)
```

(`G_S` : sous-graphe explicatif ; `G_{C \setminus S}` : graphe privé de l'explication.) **(observé dans le code)** : la fonction renvoie `(pos_fidelity, neg_fidelity)`, soit `(fid+, fid-)` ; elle compare des **étiquettes de classe** prédites (pas des probabilités) et réutilise `explanation.index` ainsi que les arguments du modèle mémorisés (`edge_label_index`).

**`characterization_score(pos_fidelity: Tensor, neg_fidelity: Tensor, pos_weight: float = 0.5, neg_weight: float = 0.5) → Tensor`**

```latex
\textrm{charact} = \frac{w_{+} + w_{-}}{\frac{w_{+}}{\textrm{fid}_{+}} + \frac{w_{-}}{1 - \textrm{fid}_{-}}}
```

**`fidelity_curve_auc(pos_fidelity: Tensor, neg_fidelity: Tensor, x: Tensor) → Tensor`** — aire sous la courbe de

```latex
f(x) = \frac{\textrm{fid}_{+}}{1 - \textrm{fid}_{-}}
```

`x` : « Tensor containing the points on the x-axis. Needs to be sorted in ascending order. »

**`unfaithfulness(explainer: Explainer, explanation: Explanation, top_k: Optional[int] = None) → float`**

```latex
\textrm{GEF}(y, \hat{y}) = 1 - \exp(- \textrm{KL}(y || \hat{y}))
```

« where y refers to the prediction probability vector obtained from the original graph, and ŷ refers to the prediction probability vector obtained from the masked subgraph. » ; `top_k` : ne garde que les k attributs de nœuds les plus importants.

**`groundtruth_metrics(pred_mask: Tensor, target_mask: Tensor, metrics: Optional[Union[str, List[str]]] = None, threshold: float = 0.5) → Union[float, Tuple[float, ...]]`** — métriques : `"accuracy"`, `"recall"`, `"precision"`, `"f1_score"`, `"auroc"` (toutes par défaut) ; `threshold` : seuillage dur des deux masques.

Sources : `https://pytorch-geometric.readthedocs.io/en/stable/generated/torch_geometric.explain.metric.<nom>.html` (fidelity, characterization_score, fidelity_curve_auc, unfaithfulness, groundtruth_metrics).

Application de ces métriques à une tâche `task_level='edge'` : non illustrée dans la doc `(non verifie)`.

---

## 13. Projets open source à citer

URLs, licences et dates **(observé)** via l'API GitHub le 2026-12-03 ; résumés d'après les README.

### 13.1 Exemples officiels Neo4j / GDS

| Projet | URL | Licence | Résumé |
|---|---|---|---|
| Bibliothèque GDS (OpenGDS) | https://github.com/neo4j/graph-data-science | GPL-3.0 (« OpenGDS is licensed under the GNU Public License version 3.0 ») | Code source des algorithmes et des pipelines ML ; la doc 2.13 contient l'exemple de référence du pipeline de prédiction de liens (graphe Person/KNOWS/City, §4). |
| Client Python GDS + notebooks | https://github.com/neo4j/graph-data-science-client (dossier `examples/`) | Apache-2.0 | Notebooks officiels, rendus aussi dans `https://neo4j.com/docs/graph-data-science-client/current/tutorials/<nom>/`. **Aucun notebook dédié au pipeline de prédiction de liens** dans `examples/` (ni sur `main`, ni au tag `1.22`) ; l'exemple LP officiel du client est la page « Machine learning pipelines ». |
| ↳ `fastrp-and-knn.ipynb` | …/tutorials/fastrp-and-knn/ | Apache-2.0 | « Product recommendations with kNN based on FastRP embeddings » : embeddings FastRP puis kNN entre clients, recommandation par requête Cypher. Le plus proche du projet. |
| ↳ `kge-predict-transe-pyg-train.ipynb` | …/tutorials/kge-predict-transe-pyg-train/ | Apache-2.0 | « Knowledge graph embeddings: Training in PyG, prediction with GDS » : import de FB15k-237 dans GDS, entraînement de TransE avec PyG, prédiction dans GDS. |
| ↳ `import-sample-export-gnn.ipynb` | …/tutorials/import-sample-export-gnn/ | Apache-2.0 | « PyG integration: Sample and export » : import de CORA, échantillonnage, export vers PyG. |
| ↳ `load-data-via-graph-construction.ipynb` | …/tutorials/load-data-via-graph-construction/ | Apache-2.0 | « Graph construct: Import from Pandas » (`gds.graph.construct`). |
| ↳ autres | `ml-pipelines-node-classification`, `node-regression-with-subgraph-and-graph-sample`, `similarity-algorithms`, `community-detection`, `centrality-algorithms`, `heterogeneous-node-classification-with-hashgnn` | Apache-2.0 | Pipelines de classification/régression de nœuds, similarité (Jaccard, Overlap, kNN), communautés, centralités. |
| Jeu de données Recommendations | https://github.com/neo4j-graph-examples/recommendations | aucune licence déclarée | Dumps + guide Browser : filtrage par contenu (Jaccard), filtrage collaboratif (cosinus, Pearson, kNN en Cypher) puis **FastRP + `gds.knn.write` sur le graphe `ratings`** ; cf. §8. |
| Image Docker | https://github.com/neo4j/docker-neo4j | Apache-2.0 | Sources de l'image officielle (entrypoint, `neo4j-plugins.json`). |

### 13.2 Explicabilité des GNN

| Projet | URL | Licence | Dernier push | Résumé |
|---|---|---|---|---|
| PyTorch Geometric (`torch_geometric.explain`) | https://github.com/pyg-team/pytorch_geometric | MIT | 2026-11 | Interface `Explainer`, 6 algorithmes, métriques (§12) ; exemple `examples/explain/gnn_explainer_link_pred.py`. |
| DIG — Dive into Graphs | https://github.com/divelab/DIG (branche `dig-stable`) ; PyPI `dive-into-graphs` 1.1.0 (2023-04) | GPL-3.0 | 2024-07 | « A library for graph deep learning research » ; module `dig.xgraph` pour l'explicabilité (exemples DeepLIFT, GNN-LRP, …) ; article JMLR. Peu actif ; compatibilité avec PyG 2.8 `(non verifie)`. |
| GraphXAI | https://github.com/mims-harvard/GraphXAI | MIT | 2024-05 | « library for evaluating GNN explainers » : jeux de données avec explications de référence, générateur `ShapeGGen`, explainers, métriques ; article Scientific Data. Installation par `pip install -e .` (pas de paquet PyPI `graphxai`). |
| GraphFramEx | https://github.com/GraphFramEx/graphframex | aucune licence déclarée | 2024-04 | Cadre d'évaluation systématique des explainers ; introduit le « characterization score » repris par PyG ; « We scope ourselves to node and graph classification tasks » (pas de prédiction de liens). |
| GNNX-Bench | https://github.com/idea-iitd/gnn-x-bench | GPL-3.0 | 2024-04 | Code de « GNNX-BENCH: Unravelling the Utility of Perturbation-based GNN Explainers through In-depth Benchmarking » (ICLR) ; testé avec PyTorch 1.11 / PyG 2.1. |
| PaGE-Link | https://github.com/amazon-science/page-link-path-based-gnn-explanation | MIT-0 | 2024-06 | Code de l'article WWW 2023 « PaGE-Link: Path-based Graph Neural Network Explanation for Heterogeneous Link Prediction » ; explications sous forme de **chemins** pour un RGCN (DGL 0.9.1, PyTorch 1.12.1) ; fournit aussi des lignes de base `gnnexplainer-link` et `pgexplainer-link`. Le plus pertinent pour « expliquer un lien User–Movie ». |
| Kelpie | https://github.com/AndRossi/Kelpie | MIT | 2025-01 | « post-hoc local explainability tool specifically tailored for embedding-based models that perform Link Prediction (LP) on Knowledge Graphs » ; explications « necessary » et « sufficient » par ensembles de faits d'entraînement ; modèles ComplEx, ConvE, TransE. |

### 13.3 Neo4j + recommandation explicable

Recherche GitHub du 2026-12-03 (« neo4j explainable recommendation », « neo4j explainable recommender », etc.) : **aucun projet établi** ; uniquement de petits dépôts personnels (0 à 2 étoiles). Exemples vérifiés :

| Projet | URL | Licence | Résumé |
|---|---|---|---|
| movie-recommendation-graph | https://github.com/gaurav-3232/movie-recommendation-graph | MIT | « explainable movie recommendation system » : filtrage collaboratif sur graphe Neo4j (`User`, `Movie`, `RATED`, `FRIEND_OF`) + statistiques Spark SQL ; explications lisibles. 0 étoile. |
| graph-recommendation-api | https://github.com/mrkarezina/graph-recommendation-api | MIT | API de recommandation de contenus « explainable » à partir d'un graphe de connaissances Neo4j (2021). 0 étoile. |
| Guide Browser du jeu Recommendations | https://github.com/neo4j-graph-examples/recommendations/blob/main/documentation/recommendations.adoc | aucune licence déclarée | Pas « explicable » au sens XAI, mais les recommandations y sont justifiées par des motifs Cypher (genres communs, acteurs/réalisateurs communs, utilisateurs similaires). |

Les requêtes « neo4j link prediction explanation » et « neo4j movielens link prediction gds » ne renvoient aucun dépôt. Existence d'un projet de référence combinant GDS et explications de type XAI : `(non verifie)` — le projet comble donc un manque.

---

## Annexe A — Récapitulatif des points non vérifiés

1. Comportement à l'exécution de **toute** la chaîne (rien n'a été installé ni lancé) : chargement du dump, démarrage de Neo4j 5.26.34 avec GDS 2.13.15, exemples « adaptés ».
2. Compatibilité d'un patch GDS 2.13.x avec un patch Neo4j 5.26.x **autre** que celui de `versions.json`.
3. Contenu du Neo4j Deployment Center (https://neo4j.com/deployment-center/#gds-tab).
4. Contrainte Java propre à GDS 2.13 (la doc GDS n'en dit rien).
5. Recette Colab (§10.3) : OS et version de Python de Colab, `neo4j start` en root et persistance du processus, chemin de la JVM, tailles mémoire.
6. Différences entre le dump `recommendations-5.26.dump` et la base de démo interrogée (embeddings, index, nœuds Bloom) ; chargement du dump `block` en Community.
7. Version exacte de MovieLens à l'origine du jeu ; conditions d'utilisation TMDB / OMDb / IMDb ; texte de licence MovieLens lu sans validation TLS.
8. Absence d'un moyen (non documenté) de noter une liste de paires avec `predict` ; paramètres des variantes `filtered` de kNN / Node Similarity.
9. Base du logarithme de la formule d'Adamic-Adar ; formules décodées depuis des images (FastRP : texte alternatif ; fonctions topologiques : glyphes SVG).
10. Client `graphdatascience` 2.4 : disponibilité de `gds.verify_connectivity()` hors sessions Aura ; `gds.server_version()` figure dans le guide de démarrage mais pas dans la page de référence de la classe.
11. PyG : identité des `supports()` entre `master` et 2.8.1 ; usage de `index` avec plusieurs arêtes ; explication de liens sur `HeteroData` ; métriques appliquées à `task_level='edge'` ; roues `torch-scatter`/`torch-sparse` sur Colab.
12. Syntaxe des commandes Docker sous Windows PowerShell 5.1 ; affichage de `PROFILE` en Community.
13. Compatibilité de DIG, GraphXAI, GNNX-Bench, PaGE-Link avec les versions actuelles de PyTorch / PyG / DGL.

## Annexe B — Pages consultées (toutes le 2026-12-03)

**GDS 2.13** (`https://neo4j.com/docs/graph-data-science/2.13/` +) : `installation/`, `installation/supported-neo4j-versions/`, `installation/neo4j-server/`, `installation/System-requirements/`, `installation/installation-docker/`, `installation/installation-enterprise-edition/`, `introduction/`, `common-usage/running-algos/`, `management-ops/`, `management-ops/graph-creation/graph-project/`, `…/graph-project-cypher-projection/`, `…/graph-filter/`, `management-ops/graph-drop/`, `management-ops/graph-list/`, `management-ops/graph-reads/graph-stream-nodes/`, `…/graph-stream-relationships/`, `management-ops/graph-write-to-neo4j/write-back-to-nodes/`, `…/write-back-relationships/`, `management-ops/graph-update/dropping-parts/`, `…/to-undirected/`, `management-ops/utility-functions/`, `machine-learning/node-embeddings/fastrp/`, `machine-learning/linkprediction-pipelines/{link-prediction,config,training,predict,theory}/`, `machine-learning/pre-processing/split-relationships/`, `model-catalog/{,list,drop,store}/`, `pipeline-catalog/{pipeline-catalog,list,drop}/`, `algorithms/linkprediction/`, `alpha-algorithms/{adamic-adar,common-neighbors,preferential-attachment,resource-allocation,total-neighbors,same-community}/`, `algorithms/{page-rank,node-similarity,knn,yens,dijkstra-source-target,dijkstra-single-source,all-pairs-shortest-path,louvain,degree-centrality,local-clustering-coefficient,triangle-count,similarity-functions}/`, `operations-reference/{algorithm-references,machine-learning-references}/` ; et la page `current` (2026.10) `installation/supported-neo4j-versions/`.

**Neo4j Operations Manual 5** (`https://neo4j.com/docs/operations-manual/5/` +) : `introduction/`, `installation/requirements/`, `installation/linux/tarball/`, `installation/linux/debian/`, `configuration/neo4j-conf/`, `configuration/configuration-settings/`, `configuration/set-initial-password/`, `configuration/ports/`, `configuration/plugins/`, `configuration/file-locations/`, `tools/neo4j-admin/`, `backup-restore/restore-dump/`, `database-internals/store-formats/`, `security/securing-extensions/`, `docker/{,introduction,configuration,plugins,mounting-volumes,ref-settings,operations,dump-load}/`.

**Cypher Manual 5** (`https://neo4j.com/docs/cypher-manual/5/` +) : `constraints/{,syntax,create-constraints}/`, `indexes/{,syntax}/`, `indexes/performance-indexes/{,create-indexes}/`, `subqueries/{count,call-subquery,subqueries-in-transactions}/`, `patterns/{,variable-length-paths,shortest-paths,unique-relationship-paths}/`, `patterns/reference/{variable-length-paths,shortest-paths}/`, `functions/aggregating/`, `planning-and-tuning/{,execution-plans}/`.

**Python** : `https://neo4j.com/docs/python-manual/5/{,install,connect,query-simple,transactions,transformers,query-advanced}/`, `https://neo4j.com/docs/api/python-driver/5.28/api.html`, `https://neo4j.com/docs/graph-data-science-client/current/{,installation,getting-started,graph-object,algorithms,pipelines,model-object,cypher-mapping,migration-from-1x,load-from-pandas,read-graph,transactions,known-limitations,common-datasets}/` et `…/tutorials/{fastrp-and-knn,kge-predict-transe-pyg-train,import-sample-export-gnn,load-data-via-graph-construction,similarity-algorithms}/`, `https://neo4j.com/docs/graph-data-science-client/1.22/{installation,getting-started,graph-object,algorithms,pipelines,model-object}/`.

**PyG** : `https://pytorch-geometric.readthedocs.io/en/stable/{modules/explain.html,tutorial/explain.html,install/installation.html,get_started/colabs.html}`, pages `generated/torch_geometric.explain.algorithm.{GNNExplainer,PGExplainer,CaptumExplainer,AttentionExplainer,GraphMaskExplainer}.html` et `generated/torch_geometric.explain.metric.{fidelity,characterization_score,fidelity_curve_auc,unfaithfulness,groundtruth_metrics}.html` ; code `torch_geometric/explain/` et `examples/explain/gnn_explainer_link_pred.py` (branche `master`) ; notebooks Colab officiels (cellules d'installation).

**Autres** : `https://graphdatascience.ninja/versions.json` ; API et pages GitHub des dépôts cités ; `https://github.com/neo4j/docker-neo4j` (`docker-image-src/5/coredb/`) ; `https://dist.neo4j.org/` (tarball 5.26.34, lu en flux) ; Docker Hub (API des tags) ; `https://pypi.org/pypi/<paquet>/json` ; `https://neo4j.com/docs/getting-started/appendix/example-data/` ; `https://data.neo4j.com/rec-embed/README.html` ; `https://grouplens.org/datasets/movielens/` ; `https://launchpad.net/ubuntu/jammy/+package/openjdk-21-jre-headless` ; base de démonstration `demo.neo4jlabs.com` (requêtes en lecture).
