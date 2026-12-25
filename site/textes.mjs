/* Tous les textes écrits par les scripts, en français et en anglais. Le reste est dans index.html et
   en/index.html. tests/test_anglais.py vérifie que les deux langues donnent les mêmes nombres. */

/** « 1 613 », « 0,94 », « 99 % [97 ; 100] » écrits à l'anglaise. */
export const enAnglais = (s) => s.replace(/(\d) (?=\d{3}(?!\d))/g, '$1\u0001').replace(/(\d),(\d)/g, '$1.$2')
  .replace(/\u0001/g, ',').replace(/ %/g, '%').replace(/ ; /g, ', ');

const th = (n) => n % 1 || (n % 100 > 10 && n % 100 < 14) ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] ?? 'th';

export const textes = {
  fr: {
    locale: 'fr-FR', pourcent: '\u00a0%', deuxPoints: ' : ', nombres: (s) => s,
    ouvrir: 'Tout ouvrir', refermer: 'Tout refermer',
    populaires: ['films', 'populaires'],
    retenu: { em: 'retenu : « transparent »', bk: 'retenu : « boîte noire »' },
    modeles: [
      { t: 'Statistique', d: 'Aucune lecture des chemins : tirer au hasard, ou recommander les films les plus aimés (popularité). Les références de base.', pic: 'stat' },
      { t: 'Heuristiques de graphe', d: 'Compter les chemins u → film aimé → intermédiaire → m, en pénalisant plus ou moins les hubs (comptage, Adamic-Adar, racine, marche aléatoire). Rien n\'est appris.', pic: 'heur' },
      { t: 'Machine learning transparent', d: 'Les mêmes chemins, triés en 5 familles (collaboratif, genre, acteur, réalisateur, mixte), pondérées par une régression logistique. Chaque chemin a une contribution exacte : c\'est la vérité terrain. Calculable en Cypher.', pic: 'ml', tag: 'em' },
      { t: 'Boîte noire à plongements', d: 'FastRP (comme dans Neo4j GDS) donne un vecteur à chaque nœud en propageant des vecteurs aléatoires ; une régression logistique lit le produit utilisateur × film. Aucune décomposition simple en chemins.', pic: 'bb', tag: 'bk' }],
    auc: [['Statistique', 'Hasard', 'Popularité'], ['Heuristiques de graphe', 'Comptage', 'Adamic-Adar', 'Racine', 'Marche aléatoire'],
      ['ML transparent (chemins appris)', 'Adamic-Adar', 'Racine', 'Marche aléatoire'], ['Boîte noire FastRP', 'LIKES seules', 'Hétérogène']],
    mini: { vous: 'Vous', real: 'réal.' },
    unites: [
      { t: 'Voisin', ex: '« Vous avez aimé F1. »', edges: '1 arête', v: 'Lisible, mais ne forme aucun chemin complet.' },
      { t: 'Chemin', ex: '« Vous avez aimé F1, du même réalisateur. »', edges: '3 arêtes', v: 'Concret, mais noyé s\'il en existe des centaines.' },
      { t: 'Faisceau', ex: '« Vous avez aimé F1, que 2 chemins relient à ce film. »', edges: 'des dizaines à centaines d\'arêtes', v: 'Une phrase, beaucoup d\'arêtes : le bon compromis.' },
      { t: 'Méta-chemin', ex: '« 137 utilisateurs ayant aimé 59 de vos films ont aussi aimé celui-ci. »', edges: '≈ 1 000+ arêtes', v: 'Toujours fidèle, mais ne sélectionne rien.' }],
    ns: ['3 chemins au hasard', '3 meilleurs chemins', '3 voisins', '3 faisceaux', '1 méta-chemin'],
    necessite: 'nécessité', suffisance: 'suffisance',
    temoins: ['Modèle transparent', 'Boîte noire FastRP', '3 faisceaux choisis', '3 faisceaux au hasard', 'Chemins au hasard, même taille'],
    loi: ['nombre effectif de chemins N_eff', '0,94 : 3 chemins = l\'explication', '0,03 : presque rien'],
    structure: [
      { t: 'Densité ↑', e: 'Nécessité de 3 chemins : 0,38 → 0,05. Il faut agréger.' },
      { t: 'Pas de communautés', e: 'Les modèles retombent au niveau de la popularité (AUC 0,73) ; 3 chemins ne restaurent plus rien pour la boîte noire.' },
      { t: 'Bruit ajouté', e: 'Suffisance des meilleurs chemins en baisse (0,80 → 0,43) ; sur MovieLens, les faux liens envahissent les explications.' },
      { t: 'Degrés inégaux', e: 'Quelques chemins par des objets rares concentrent le poids (suffisance 0,58 → 1,03), mais les hubs créent des remplaçants (nécessité 0,30 → 0,10).' },
      { t: 'Graphe plus grand', e: 'Les faisceaux se diluent : nécessité 0,88 → 0,52 (transparent) de 200 à 1 600 utilisateurs.' },
      { t: 'Moins dense (MovieLens au quart)', e: 'Plus explicable (0,18 → 0,53), moins prévisible (AUC 0,866 → 0,785).' }],
    regles: ['3 chemins', '7 chemins', '3 voisins', '3 faisceaux', '1 méta-chemin', 'Guidée par la structure', 'Hybride', 'Guidée par le modèle', 'Oracle'],
    consensus: [
      { t: 'La redondance décide de tout', d: 'Plus N<sub>eff</sub> est grand, moins quelques chemins expliquent la prédiction.', ev: ['MovieLens : 0,94 → 0,03', 'Synthétique : loi en N<sub>eff</sub><sup>−0,40</sup>', 'MovieLens au quart : 0,18 → 0,53'] },
      { t: 'Pour la boîte noire, structure ≈ hasard', d: 'Classer les chemins par un poids anti-hubs ne fait pas mieux qu\'un tirage aléatoire.', ev: ['MovieLens : 0,03 vs 0,03', 'Fidélité robuste : indiscernables', 'Synthétique : hasard ≥ top-3 dans 17/19 configs', '5 graines : 0,02–0,03 vs 0,01–0,03'] },
      { t: 'Changer d\'unité plutôt que de taille', d: 'Trois faisceaux gardés seuls maintiennent la décision bien plus souvent que des chemins au hasard de même taille. Leur bascule, elle, tient surtout à leur nombre d\'arêtes.', ev: ['Maintien : 89 % / 70 %', 'Hasard, même taille : 12 % / 15 %', 'MovieLens : bascule 99 % / 97 %', '5 graines : 94 à 99 %', 'Synthétique : faisceaux retenus 89–90 %'] },
      { t: 'La suffisance seule ment', d: 'Un score « suffisant » peut venir d\'un graphe artificiellement vidé, ou d\'un faux lien.', ev: ['Fidélité robuste : 0,05 vs 0,075', 'Bruit : 61 % à 95 % d\'explications contaminées'] },
      { t: 'La structure dit où chercher, le modèle quand s\'arrêter', d: 'Sans le modèle, la règle se réfugie dans le résumé ; avec lui, elle trouve des explications 4 fois plus petites.', ev: ['Hybride : 364 / 240 arêtes', '1 méta-chemin : 1 613 / 1 014', 'Appels : 5 / 6 contre 13 / 16', 'Neo4j (transparent) : 20/20, même choix'] },
      { t: 'Les conclusions ne dépendent pas du tirage', d: 'Réappris avec 5 graines, les modèles changent un peu (la boîte noire recommande d\'autres films) mais les constats restent.', ev: ['AUC transparent 0,865–0,867', 'AUC boîte noire 0,841–0,853', 'Recos communes : 93 %+ / 22–44 %'] }],

    explorateur: {
      familles: ['Autres utilisateurs', 'Genres', 'Acteurs', 'Réalisateurs', 'Acteur d\'un film, réalisateur de l\'autre'],
      mots: { chemins: ['chemin', 'chemins'], faisceaux: ['faisceau', 'faisceaux'], familles: ['famille', 'familles'], aretes: ['arête', 'arêtes'],
        utilisateurs: ['utilisateur', 'utilisateurs'], genres: ['genre', 'genres'], personnes: ['personne', 'personnes'], autres: ['autre chemin', 'autres chemins'] },
      pluriel: (n) => n > 1,
      rang: (r, s) => r === 1 ? '1er' : s + 'e',
      filmAime: (n) => `Film aimé n° ${n}`,
      liens: [() => 'un autre utilisateur a aimé les deux', (x) => `même genre, ${x}`, (x) => `${x} joue dans les deux`,
        (x) => `${x} a réalisé les deux`, (x) => `${x} est aux deux génériques`],
      colonnes: ['films aimés', 'ce qu\'ils partagent avec le film'], film: 'Film', nonMesure: 'non mesuré', devine: 'aimera ?',
      qui: (u) => `Recommandé à l'utilisateur ${u}`,
      dansLeGraphe: (n) => `${n} dans le graphe`,
      equivalent: (n, e) => `${n}, l'équivalent de ${e} de même poids`,
      curseur: (f, u, n) => `${f}, utilisateur ${u}, ${n}`,
      reperes: (q, p) => `Repères : ${q} sans aucun chemin, ${p} avec tout le graphe.`,
      graphe: (u, f, n, r) => `Graphe de l'utilisateur ${u} vers ${f} : ${n}, dont ${r} en place.`,
      grapheVide: (u, f) => `L'utilisateur ${u} et ${f}, qu'aucune arête ne relie directement.`,
      vide: 'Aucune explication choisie. Prenez un élément de la liste, ou un nombre.',
      complet: (a) => `En rose, l'explication : ${a}. Retirez-la, ou ne gardez qu'elle, pour voir si elle tient.`,
      sansRang: 'L\'étude n\'a pas mesuré le rang pour ce choix : il faudrait noter tous les films.',
      suite: {
        retirer: ['Le film reste dans le top 10 : l\'explication n\'était pas nécessaire.', 'Le film sort du top 10 : l\'explication était nécessaire.'],
        garder: ['Le film reste dans le top 10 : l\'explication suffit.', 'Le film sort du top 10 : l\'explication ne suffit pas.'] },
      unCoupe: 'un chemin est coupé', coupes: (p, n) => `${p} chemins sur ${n} sont coupés`,
      retire: (a, c, e) => `${a} en moins : ${c} et ${e} de l'effet des chemins disparaît.`,
      garde: (r, n, e, plus) => `Il reste ${r} sur ${n}, avec ${e} de l'effet des chemins${plus ? ' : seuls, ils passent par des nœuds moins connectés et pèsent davantage' : ''}.`,
      et: (n) => `et ${n}`,
      erreur: 'Les prédictions n\'ont pas pu être chargées. Rechargez la page pour réessayer ; les résultats de l\'étude restent lisibles plus bas.',
      visite: {
        texte: [
          (v) => `Le modèle place ${v.film} au ${v.rang} rang des films à recommander à l'utilisateur ${v.utilisateur}, avec un score de ${v.score}. Aucune arête ne les relie directement : c'est ce lien que le modèle devine.`,
          (v) => `${v.chemins} mènent pourtant de l'un à l'autre. Chacun passe par un film que l'utilisateur a aimé, puis par un point commun avec ${v.film} : un genre, ou quelqu'un qui a aimé les deux. En rose, les trois chemins de plus grand poids.`,
          (v) => `Sans ces trois chemins, le score passe de ${v.score} à ${v.apres}. Le film descend au ${v.rangApres} rang et reste dans le top 10 : ${v.restants} portent encore la recommandation.`,
          (v) => `Un faisceau réunit tous les chemins qui passent par un même film aimé. Sans ceux de ${v.films[0]}, ${v.films[1]} et ${v.films[2]}, le score tombe à ${v.apres} et le film au ${v.rangApres} rang. Gardés seuls, ces trois faisceaux le maintiennent au ${v.rangSeul}.`],
        suite: ['Voir les chemins', 'Retirer ces trois chemins', 'Retirer plutôt trois faisceaux', 'Explorer les quinze prédictions'],
      },
    },
  },

  en: {
    locale: 'en-US', pourcent: '%', deuxPoints: ': ', nombres: enAnglais,
    ouvrir: 'Open all', refermer: 'Close all',
    populaires: ['popular', 'films'],
    retenu: { em: 'kept: "transparent"', bk: 'kept: "black box"' },
    modeles: [
      { t: 'Statistics', d: 'Reads no paths: draw at random, or recommend the most liked films (popularity). The baselines.', pic: 'stat' },
      { t: 'Graph heuristics', d: 'Count the paths u → liked film → intermediate node → m, with a lighter or heavier penalty on hubs (count, Adamic-Adar, square root, random walk). Nothing is learned.', pic: 'heur' },
      { t: 'Transparent machine learning', d: 'The same paths, sorted into 5 families (collaborative, genre, actor, director, mixed) and weighted by a logistic regression. Each path has an exact contribution, which gives the ground truth. Can be computed in Cypher.', pic: 'ml', tag: 'em' },
      { t: 'Embedding black box', d: 'FastRP (as in Neo4j GDS) gives each node a vector by propagating random vectors; a logistic regression reads the user × film product. It has no simple breakdown into paths.', pic: 'bb', tag: 'bk' }],
    auc: [['Statistics', 'Random', 'Popularity'], ['Graph heuristics', 'Count', 'Adamic-Adar', 'Square root', 'Random walk'],
      ['Transparent ML (learned paths)', 'Adamic-Adar', 'Square root', 'Random walk'], ['FastRP black box', 'LIKES only', 'Heterogeneous']],
    mini: { vous: 'You', real: 'dir.' },
    unites: [
      { t: 'Neighbour', ex: '"You liked F1."', edges: '1 edge', v: 'Easy to read, but forms no complete path.' },
      { t: 'Path', ex: '"You liked F1, by the same director."', edges: '3 edges', v: 'Concrete, but lost in the crowd when there are hundreds.' },
      { t: 'Bundle', ex: '"You liked F1, which 2 paths connect to this film."', edges: 'tens to hundreds of edges', v: 'One sentence, many edges: the right compromise.' },
      { t: 'Meta-path', ex: '"137 users who liked 59 of your films also liked this one."', edges: '≈ 1,000+ edges', v: 'Always faithful, but selects nothing.' }],
    ns: ['3 random paths', '3 best paths', '3 neighbours', '3 bundles', '1 meta-path'],
    necessite: 'necessity', suffisance: 'sufficiency',
    temoins: ['Transparent model', 'FastRP black box', '3 chosen bundles', '3 random bundles', 'Random paths, same size'],
    loi: ['effective number of paths N_eff', '0.94: 3 paths = the explanation', '0.03: almost nothing'],
    structure: [
      { t: 'Density ↑', e: 'Necessity of 3 paths: 0.38 → 0.05. Paths have to be grouped.' },
      { t: 'No communities', e: 'The models fall back to the level of popularity (AUC 0.73); 3 paths no longer restore anything for the black box.' },
      { t: 'Added noise', e: 'Sufficiency of the best paths drops (0.80 → 0.43); on MovieLens, fake links flood the explanations.' },
      { t: 'Uneven degrees', e: 'A few paths through rare items hold most of the weight (sufficiency 0.58 → 1.03), but hubs create substitutes (necessity 0.30 → 0.10).' },
      { t: 'Larger graph', e: 'Bundles get diluted: necessity 0.88 → 0.52 (transparent) from 200 to 1,600 users.' },
      { t: 'Sparser (a quarter of MovieLens)', e: 'Easier to explain (0.18 → 0.53), harder to predict (AUC 0.866 → 0.785).' }],
    regles: ['3 paths', '7 paths', '3 neighbours', '3 bundles', '1 meta-path', 'Structure-guided', 'Hybrid', 'Model-guided', 'Oracle'],
    consensus: [
      { t: 'Redundancy decides everything', d: 'The larger N<sub>eff</sub> is, the less a few paths explain the prediction.', ev: ['MovieLens: 0.94 → 0.03', 'Synthetic: power law N<sub>eff</sub><sup>−0.40</sup>', 'A quarter of MovieLens: 0.18 → 0.53'] },
      { t: 'For the black box, structure ≈ chance', d: 'Ranking paths by an anti-hub weight does no better than a random draw.', ev: ['MovieLens: 0.03 vs 0.03', 'Robust fidelity: indistinguishable', 'Synthetic: random ≥ top-3 in 17/19 configs', '5 seeds: 0.02–0.03 vs 0.01–0.03'] },
      { t: 'Change the unit, not the size', d: 'Three bundles kept alone hold the decision far more often than random paths of the same size. Their power to flip it comes mostly from their number of edges.', ev: ['Held: 89% / 70%', 'Random, same size: 12% / 15%', 'MovieLens: flipped 99% / 97%', '5 seeds: 94 to 99%', 'Synthetic: bundles chosen 89–90%'] },
      { t: 'Sufficiency alone misleads', d: 'A "sufficient" score can come from an artificially emptied graph, or from a fake link.', ev: ['Robust fidelity: 0.05 vs 0.075', 'Noise: 61% to 95% of explanations contaminated'] },
      { t: 'Structure says where to look, the model when to stop', d: 'Without the model, the rule falls back on the summary; with it, the rule finds explanations 4 times smaller.', ev: ['Hybrid: 364 / 240 edges', '1 meta-path: 1,613 / 1,014', 'Calls: 5 / 6 against 13 / 16', 'Neo4j (transparent): 20/20, same choice'] },
      { t: 'The conclusions do not depend on the seed', d: 'Retrained with 5 seeds, the models change a little (the black box recommends other films) but the findings hold.', ev: ['Transparent AUC 0.865–0.867', 'Black box AUC 0.841–0.853', 'Shared recommendations: 93%+ / 22–44%'] }],

    explorateur: {
      familles: ['Other users', 'Genres', 'Actors', 'Directors', 'Actor in one film, director of the other'],
      mots: { chemins: ['path', 'paths'], faisceaux: ['bundle', 'bundles'], familles: ['family', 'families'], aretes: ['edge', 'edges'],
        utilisateurs: ['user', 'users'], genres: ['genre', 'genres'], personnes: ['person', 'people'], autres: ['other path', 'other paths'] },
      pluriel: (n) => n !== 1,
      rang: (r, s) => s + th(r),
      filmAime: (n) => `Liked film no. ${n}`,
      liens: [() => 'another user liked both', (x) => `same genre, ${x}`, (x) => `${x} acts in both`,
        (x) => `${x} directed both`, (x) => `${x} is credited on both`],
      colonnes: ['liked films', 'what they share with the film'], film: 'Film', nonMesure: 'not measured', devine: 'will like?',
      qui: (u) => `Recommended to user ${u}`,
      dansLeGraphe: (n) => `${n} in the graph`,
      equivalent: (n, e) => `${n}, equivalent to ${e} of equal weight`,
      curseur: (f, u, n) => `${f}, user ${u}, ${n}`,
      reperes: (q, p) => `Markers: ${q} with no path at all, ${p} with the whole graph.`,
      graphe: (u, f, n, r) => `Graph from user ${u} to ${f}: ${n}, ${r} still in place.`,
      grapheVide: (u, f) => `User ${u} and ${f}, with no edge directly between them.`,
      vide: 'No explanation selected. Pick an item from the list, or a number.',
      complet: (a) => `In pink, the explanation: ${a}. Remove it, or keep nothing else, to see whether it holds.`,
      sansRang: 'The study did not measure the rank for this choice: that would mean scoring every film.',
      suite: {
        retirer: ['The film stays in the top 10: the explanation was not necessary.', 'The film leaves the top 10: the explanation was necessary.'],
        garder: ['The film stays in the top 10: the explanation is sufficient.', 'The film leaves the top 10: the explanation is not sufficient.'] },
      unCoupe: 'one path is cut', coupes: (p, n) => `${p} of ${n} paths are cut`,
      retire: (a, c, e) => `${a} removed: ${c} and ${e} of the paths' effect disappears.`,
      garde: (r, n, e, plus) => `${r} left out of ${n}, with ${e} of the paths' effect${plus ? ': on their own, they go through less connected nodes and weigh more' : ''}.`,
      et: (n) => `and ${n}`,
      erreur: 'The predictions could not be loaded. Reload the page to try again; the results of the study can still be read below.',
      visite: {
        texte: [
          (v) => `The model ranks ${v.film} ${v.rang} among the films to recommend to user ${v.utilisateur}, with a score of ${v.score}. No edge connects them directly: this is the link the model guesses.`,
          (v) => `Still, ${v.chemins} lead from one to the other. Each goes through a film the user liked, then through something it shares with ${v.film}: a genre, or someone who liked both. In pink, the three paths with the most weight.`,
          (v) => `Without these three paths, the score goes from ${v.score} to ${v.apres}. The film drops to ${v.rangApres} place and stays in the top 10: ${v.restants} still carry the recommendation.`,
          (v) => `A bundle gathers all the paths that go through the same liked film. Without those of ${v.films[0]}, ${v.films[1]} and ${v.films[2]}, the score falls to ${v.apres} and the film to ${v.rangApres} place. Kept alone, these three bundles hold it at ${v.rangSeul}.`],
        suite: ['Show the paths', 'Remove these three paths', 'Remove three bundles instead', 'Explore all fifteen predictions'],
      },
    },
  },
};

export const langue = globalThis.document?.documentElement.lang === 'en' ? 'en' : 'fr';
export const T = textes[langue];
