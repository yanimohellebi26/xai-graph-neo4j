/* Le modèle transparent, recalculé dans le navigateur (src/xaigraph/predictors.py, PathPredictor).

   logit = biais + somme sur les chemins de coef[famille] / (deg(film aimé) · deg(lien) · deg(utilisateur))

   Un chemin i va de l'utilisateur au film aimé a[i], puis au lien x[i], puis au film recommandé : trois
   arêtes. Retirer une arête coupe tous les chemins qui y passent et baisse les degrés de ses deux bouts,
   donc allège la pénalité des chemins restants. C'est pourquoi le score se recalcule en entier. */

/** Arêtes utilisées par les chemins retenus : un drapeau par film aimé, par chemin et par lien. */
export function aretes(cas, chemins) {
  const s = { a: new Uint8Array(cas.aimes.length), m: new Uint8Array(cas.a.length), x: new Uint8Array(cas.liens.length), n: 0 };
  const pose = (t, i) => { if (!t[i]) { t[i] = 1; s.n++; } };
  for (const i of chemins) { pose(s.a, cas.a[i]); pose(s.m, i); pose(s.x, cas.x[i]); }
  return s;
}

/** Score après intervention. mode : 'complet', 'retirer' (tout sauf l'explication), 'garder' (elle seule). */
export function evaluer(modele, cas, chemins, mode) {
  const s = aretes(cas, mode === 'complet' ? [] : chemins);
  const la = mode === 'garder' ? (t, i) => t[i] === 1 : (t, i) => t[i] === 0;
  const da = cas.aimes.map((v) => v[0]), dx = cas.liens.map((v) => v[0]);
  let du = cas.deg_u;
  da.forEach((_, i) => { if (!la(s.a, i)) { da[i]--; du--; } });
  dx.forEach((_, i) => { if (!la(s.x, i)) dx[i]--; });
  for (let i = 0; i < cas.a.length; i++) if (!la(s.m, i)) { da[cas.a[i]]--; dx[cas.x[i]]--; }
  const vivant = new Uint8Array(cas.a.length);
  let somme = 0, restants = 0;
  for (let i = 0; i < cas.a.length; i++) {
    const a = cas.a[i], x = cas.x[i];
    if (!la(s.a, a) || !la(s.m, i) || !la(s.x, x)) continue;
    vivant[i] = 1; restants++;
    somme += modele.coef[+cas.t[i]] / (Math.max(da[a], 1) * Math.max(dx[x], 1));
  }
  return { logit: modele.biais + somme / Math.max(du, 1), vivant, restants, aretes: s.n, s };
}

/** Chemins couverts par des unités : numéros de chemins, de films aimés (faisceaux) ou de familles. */
export function couverts(cas, unite, choix) {
  if (unite === 'chemins') return [...choix];
  const cle = unite === 'faisceaux' ? (i) => cas.a[i] : (i) => +cas.t[i];
  return cas.a.map((_, i) => i).filter((i) => choix.has(cle(i)));
}

/** Les unités dans l'ordre où l'étude les ajoute, de la plus liée au film à la moins liée. */
export const ordre = (cas, unite) => unite === 'familles' ? cas.familles
  : Array.from({ length: unite === 'chemins' ? cas.a.length : cas.aimes.length }, (_, i) => i);

const MESURE = { chemins: 'chemins_topk', faisceaux: 'faisceaux', familles: 'meta_chemins' };

/** Mesures enregistrées par l'étude pour ce choix, ou null si elle ne l'a pas évalué. */
export function enregistre(cas, unite, choix) {
  const o = ordre(cas, unite), k = choix.size;
  // l'étude a aussi noté « 20 chemins » quand il y en a moins : la liste est alors prise en entier
  const cle = Object.keys(cas.mesures[MESURE[unite]]).find((c) => Math.min(+c, o.length) === k);
  return cle && o.slice(0, k).every((u) => choix.has(u)) ? cas.mesures[MESURE[unite]][cle] : null;
}

export const proba = (z) => 1 / (1 + Math.exp(-z));
