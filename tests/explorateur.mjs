// Rejoue dans Node le calcul de la page (site/calcul.mjs) et écrit les écarts avec Python, en JSON.
// Lancé par tests/test_explorateur.py.
import { readFileSync } from 'node:fs';
import { couverts, enregistre, evaluer, ordre } from '../site/calcul.mjs';

const lire = (f) => JSON.parse(readFileSync(new URL(f, import.meta.url), 'utf8'));
const modele = lire('../site/explorateur.json');
const ecart = { complet: 0, enregistres: 0, libres: 0 }, nombre = { complet: 0, enregistres: 0, libres: 0 };
const note = (type, calcule, attendu) => {
  ecart[type] = Math.max(ecart[type], Math.abs(calcule - attendu));
  nombre[type]++;
};

for (const cas of modele.cas) {
  note('complet', evaluer(modele, cas, [], 'complet').logit, cas.logit);
  note('complet', evaluer(modele, cas, cas.a.map((_, i) => i), 'retirer').logit, cas.logit_sans);
  for (const [unite, table] of [['chemins', 'chemins_topk'], ['faisceaux', 'faisceaux'], ['familles', 'meta_chemins']]) {
    for (const k of Object.keys(cas.mesures[table])) {
      const choix = new Set(ordre(cas, unite).slice(0, +k)), m = enregistre(cas, unite, choix);
      const chemins = couverts(cas, unite, choix);
      note('enregistres', evaluer(modele, cas, chemins, 'retirer').logit, m[0]);
      note('enregistres', evaluer(modele, cas, chemins, 'garder').logit, m[2]);
    }
  }
}
for (const l of lire('./donnees/explorateur_libres.json')) {
  note('libres', evaluer(modele, modele.cas[l.cas], l.chemins, l.mode).logit, l.logit);
}
console.log(JSON.stringify({ ecart, nombre }));
