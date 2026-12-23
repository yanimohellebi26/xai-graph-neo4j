/* L'explorateur : choisir une vraie prédiction, prendre une explication, la retirer ou ne garder qu'elle. */
import { aretes, couverts, enregistre, evaluer, ordre, proba } from './calcul.mjs';

const $ = (s) => document.querySelector(s);
const nb = (x, d = 0) => x.toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d }).replace(/\u202f/g, '\u00a0');
const pc = (x) => nb(x * 100, 1) + '\u00a0%';
const pl = (n, mot) => `${nb(n)}\u00a0${mot}${n > 1 ? 's' : ''}`;
const typo = (s) => s.replace(/ ([:;?!»%])/g, '\u00a0$1').replace(/« /g, '«\u00a0');
const esc = (s) => s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
// les rangs de l'étude comptent les ex aequo pour moitié : 4 851,5 est un rang moyen
const rang = (r) => r === 1 ? '1er' : nb(r, r % 1 ? 1 : 0) + 'e';

const FAMILLES = ['Autres utilisateurs', 'Genres', 'Acteurs', 'Réalisateurs', 'Acteur d\'un film, réalisateur de l\'autre'];
const COMBIEN = { chemins: [1, 2, 3, 5, 7, 20], faisceaux: [1, 2, 3, 5, 7], familles: [1, 2, 3] };
const MOT = { chemins: 'chemin', faisceaux: 'faisceau', familles: 'famille' };
const LISTE = 7;

let modele, cas, unite = 'chemins', choix = new Set(), mode = 'complet', res;

const film = (a) => cas.aimes[a][1] ?? `Film aimé n° ${a + 1}`;
function nomChemin(i) {
  const x = cas.liens[cas.x[i]][2];
  return `${film(cas.a[i])} : ` + ['un autre utilisateur a aimé les deux', `même genre, ${x}`, `${x} joue dans les deux`,
    `${x} a réalisé les deux`, `${x} est aux deux génériques`][+cas.t[i]];
}
const compte = (u) => unite === 'faisceaux' ? cas.a.filter((a) => a === u).length : [...cas.t].filter((t) => +t === u).length;
const nom = (u) => unite === 'chemins' ? nomChemin(u) : unite === 'faisceaux' ? film(u) : FAMILLES[u];

/* ---------- Dessin ---------- */
const toile = $('#exGraphe'), ctx = toile.getContext('2d');
const calme = matchMedia('(prefers-reduced-motion: reduce)');
let geo, avant = null, apres = null, t0 = 0, survol = -1, boucle = 0;

function couleurs() {
  const s = document.createElement('i');
  toile.parentNode.append(s);
  const lis = (v) => { s.style.color = `var(--${v})`; return getComputedStyle(s).color; };
  const c = { fond: lis('bg'), encre: lis('ink'), gris: lis('mute'), vert: lis('em'), rose: lis('hot') };
  s.remove();
  return c;
}

function geometrie() {
  const W = toile.clientWidth, H = toile.clientHeight, r = devicePixelRatio || 1;
  if (!W || !cas) return;
  toile.width = W * r; toile.height = H * r;
  ctx.setTransform(r, 0, 0, r, 0, 0);
  const large = W >= 520, haut = large ? 40 : 14, bas = 14, h = H - haut - bas, cy = haut + h / 2;
  const na = cas.aimes.length, nx = cas.liens.length;
  // les sept films les plus liés, ceux de la liste, gardent la place de leur nom
  const pas = Math.min(h / na, 62), tete = Math.min(na, LISTE), large1 = na > tete && pas < 22;
  const reste = large1 ? (h - tete * 22) / (na - tete) : pas, debut = large1 ? haut : cy - (pas * na) / 2;
  const ya = cas.aimes.map((_, i) => large1 ? (i < tete ? debut + 11 + i * 22 : debut + tete * 22 + reste * (i - tete + .5)) : debut + pas * (i + .5));
  const px = Math.min(h / nx, 48);
  geo = { W, H, large, cy, ya, ra: Math.min(6, Math.max(1.2, reste * .42)), rx: Math.min(5.5, Math.max(1.3, px * .42)),
    yx: cas.liens.map((_, i) => cy - (px * nx) / 2 + px * (i + .5)), ux: large ? 40 : 24, ax: W * .37, lx: W * .69, mx: W - (large ? 44 : 26), haut };
}

/* État d'une arête : 0 présente, 1 dans l'explication, 2 retirée, 3 plus reliée à rien. */
function etats() {
  const s = aretes(cas, couverts(cas, unite, choix)), v = res.vivant;
  const va = new Uint8Array(cas.aimes.length), vx = new Uint8Array(cas.liens.length);
  v.forEach((o, i) => { if (o) va[cas.a[i]] = vx[cas.x[i]] = 1; });
  const e = (prise, vive) => prise ? (mode === 'retirer' ? 2 : 1) : vive ? 0 : 3;
  return { a: va.map((o, i) => e(s.a[i], o)), m: v.map((o, i) => e(s.m[i], o)), x: vx.map((o, i) => e(s.x[i], o)), va, vx };
}

function trace(c, e, alpha) {
  const { ux, ax, lx, mx, cy, ya, yx } = geo, n = cas.a.length, fin = Math.min(.55, Math.max(.09, 5 / Math.sqrt(n)));
  const ligne = (x1, y1, x2, y2, etat, w) => {
    ctx.strokeStyle = etat === 1 || etat === 2 ? c.rose : c.gris;
    ctx.globalAlpha = alpha * [w > 1 ? .5 : fin, n > 300 && w === 1 && e.beaucoup ? .5 : .95, .28, n > 300 ? .025 : .07][etat];
    ctx.lineWidth = etat === 1 ? (e.beaucoup ? w : Math.max(w, 2.6)) : w;
    ctx.setLineDash(etat === 2 ? [3, 5] : []);
    ctx.lineDashOffset = (y1 * 7 + y2 * 3) % 8;   // tirets décalés, sinon ils s'alignent en moiré
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.bezierCurveTo((x1 + x2) / 2, y1, (x1 + x2) / 2, y2, x2, y2); ctx.stroke();
  };
  for (const etat of [3, 0, 2, 1]) {
    for (let i = 0; i < n; i++) if (e.m[i] === etat) ligne(ax, ya[cas.a[i]], lx, yx[cas.x[i]], etat, 1);
    ya.forEach((y, i) => { if (e.a[i] === etat) ligne(ux, cy, ax, y, etat, ya.length > 60 ? 1 : 1.3); });
    yx.forEach((y, i) => { if (e.x[i] === etat) ligne(lx, y, mx, cy, etat, yx.length > 60 ? 1 : 1.3); });
  }
  ctx.setLineDash([]); ctx.lineDashOffset = 0;
}

function texte(c, s, x, y, align, gras, couleur) {
  ctx.font = `${gras ? 700 : 500} 13px "Schibsted Grotesk", system-ui, sans-serif`;
  ctx.textAlign = align; ctx.textBaseline = 'middle';
  ctx.lineWidth = 5; ctx.lineJoin = 'round'; ctx.strokeStyle = c.fond; ctx.strokeText(s, x, y);
  ctx.fillStyle = couleur ?? c.encre; ctx.fillText(s, x, y);
}
function coupe(s, max) {
  if (ctx.measureText(s).width <= max) return s;
  while (s.length > 3 && ctx.measureText(s + '…').width > max) s = s.slice(0, -1);
  return s.trimEnd() + '…';
}

function dessine(t) {
  if (!geo || !apres) return;
  const c = couleurs(), { W, H, ux, ax, lx, mx, cy, ya, yx, ra, rx, large, haut } = geo;
  ctx.clearRect(0, 0, W, H);
  if (avant && t < 1) trace(c, avant, 1 - t);
  trace(c, apres, avant ? t : 1);
  ctx.globalAlpha = 1;
  yx.forEach((y, i) => {
    ctx.beginPath(); ctx.arc(lx, y, rx, 0, 7);
    ctx.globalAlpha = apres.vx[i] ? 1 : .3;
    ctx.fillStyle = apres.x[i] === 1 ? c.rose : rx < 3 ? c.gris : c.fond; ctx.fill();
    if (rx >= 3) { ctx.strokeStyle = apres.x[i] === 1 ? c.rose : c.gris; ctx.lineWidth = 2; ctx.stroke(); }
  });
  ya.forEach((y, i) => {
    const pris = apres.a[i] === 1 || apres.a[i] === 2;
    ctx.globalAlpha = apres.va[i] || pris ? 1 : .25;
    ctx.fillStyle = pris || i === survol ? c.rose : c.encre;
    ctx.beginPath(); ctx.roundRect(ax - ra * 1.5, y - ra, ra * 3, ra * 2, ra * .4); ctx.fill();
  });
  ctx.globalAlpha = 1;
  if (large) {
    texte(c, 'films aimés', ax, 12, 'center', false, c.gris);
    texte(c, 'ce qu\'ils partagent avec le film', lx, 12, 'center', false, c.gris);
    const place = ax - ux - 46;
    ya.forEach((y, i) => { if (i < LISTE || i === survol) { const p = apres.a[i] === 1 || apres.a[i] === 2 || i === survol; texte(c, coupe(film(i), place), ax - 16, y, 'right', p, p ? c.rose : c.encre); } });
    // un libellé par groupe de liens, écarté du précédent s'il le touche
    const noms = [[0, 'utilisateur'], [2, 'genre'], [3, 'personne']];
    let min = haut;
    for (const [type, mot] of noms) {
      const g = yx.filter((_, i) => cas.liens[i][1] === type);
      if (!g.length) continue;
      const y = Math.max(min + 9, (g[0] + g.at(-1)) / 2);
      texte(c, pl(g.length, mot), lx + 14, y, 'left', false); min = y + 9;
    }
  }
  const rg = rangCourant(), dedans = rg === null || rg <= 10;
  ctx.fillStyle = c.vert; ctx.beginPath(); ctx.arc(ux, cy, large ? 24 : 19, 0, 7); ctx.fill();
  const lw = large ? 58 : 42;
  ctx.beginPath(); ctx.roundRect(mx - lw / 2, cy - 18, lw, 36, 7);
  ctx.fillStyle = dedans ? c.encre : c.fond; ctx.fill();
  if (!dedans) { ctx.strokeStyle = c.encre; ctx.lineWidth = 2; ctx.setLineDash([4, 4]); ctx.stroke(); ctx.setLineDash([]); }
  ctx.font = '800 14px "Schibsted Grotesk", system-ui, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillStyle = '#04140d'; ctx.fillText(cas.utilisateur, ux, cy + 1);
  ctx.fillStyle = dedans ? c.fond : c.encre; ctx.fillText('Film', mx, cy + 1);
}

function anime() {
  cancelAnimationFrame(boucle);
  if (!avant || calme.matches) { avant = null; dessine(1); return; }
  t0 = performance.now();
  const pas = (t) => { const k = Math.min(1, (t - t0) / 420); dessine(1 - (1 - k) ** 3); if (k < 1) boucle = requestAnimationFrame(pas); else avant = null; };
  boucle = requestAnimationFrame(pas);
}

/* ---------- Lecture ---------- */
function rangCourant() {
  if (mode === 'complet' || !choix.size) return cas.rang;
  const m = enregistre(cas, unite, choix);
  return m ? m[mode === 'retirer' ? 1 : 3] : null;
}

function phrase(rg) {
  const n = cas.a.length, perdus = n - res.restants;
  const effet = cas.logit - cas.logit_sans, garde = (res.logit - cas.logit_sans) / effet;
  if (!choix.size) return 'Aucune explication choisie. Prenez un élément de la liste, ou un nombre.';
  if (mode === 'complet') return `En rose, l'explication : ${pl(res.taille, 'arête')}. Retirez-la, ou ne gardez qu'elle, pour voir si elle tient.`;
  const suite = rg === null ? 'L\'étude n\'a pas mesuré le rang pour ce choix : il faudrait noter tous les films.'
    : mode === 'retirer'
      ? (rg > 10 ? 'Le film sort du top 10 : l\'explication était nécessaire.' : 'Le film reste dans le top 10 : l\'explication n\'était pas nécessaire.')
      : (rg > 10 ? 'Le film sort du top 10 : l\'explication ne suffit pas.' : 'Le film reste dans le top 10 : l\'explication suffit.');
  const coupes = perdus === 1 ? 'un chemin est coupé' : `${nb(perdus)} chemins sur ${nb(n)} sont coupés`;
  return mode === 'retirer'
    ? `${pl(res.aretes, 'arête')} en moins : ${coupes} et ${nb((1 - garde) * 100)} % de l'effet des chemins disparaît. ${suite}`
    : `Il reste ${pl(res.restants, 'chemin')} sur ${nb(n)}, avec ${nb(garde * 100)} % de l'effet des chemins${garde > 1.005 ? ' : seuls, ils passent par des nœuds moins connectés et pèsent davantage' : ''}. ${suite}`;
}

function liste() {
  const o = ordre(cas, unite), vus = o.slice(0, LISTE), autres = [...choix].filter((u) => !vus.includes(u));
  const lignes = [...vus, ...(unite === 'faisceaux' ? autres : [])];
  $('#exListe').innerHTML = lignes.map((u) => `<li><button type="button" data-u="${u}" aria-pressed="${choix.has(u)}"><span>${esc(typo(nom(u)))}</span>${unite === 'chemins' ? '' : `<small>${pl(compte(u), 'chemin')}</small>`}</button></li>`).join('')
    + (unite === 'chemins' && autres.length ? `<li class="small mute">et ${pl(autres.length, 'autre')} chemins</li>` : '');
}

function montre() {
  const chemins = couverts(cas, unite, choix);
  res = evaluer(modele, cas, chemins, choix.size ? mode : 'complet');
  res.taille = aretes(cas, chemins).n;
  const p = proba(res.logit), rg = rangCourant();
  $('#exScore').textContent = pc(p);
  $('#exJauge').style.width = p * 100 + '%';
  $('#exRang').textContent = rg === null ? 'non mesuré' : rang(rg);
  $('#exRang').classList.toggle('dehors', rg !== null && rg > 10);
  $('#exPhrase').textContent = typo(phrase(rg));
  document.querySelectorAll('[data-unite]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.unite === unite));
  document.querySelectorAll('[data-mode]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.mode === mode));
  const o = ordre(cas, unite), k = o.slice(0, choix.size).every((u) => choix.has(u)) ? choix.size : -1;
  document.querySelectorAll('#exCombien [data-k]').forEach((b) => b.setAttribute('aria-pressed', +b.dataset.k === k));
  document.querySelectorAll('#exListe [data-u]').forEach((b) => b.setAttribute('aria-pressed', choix.has(+b.dataset.u)));
  avant = apres;
  apres = etats();
  apres.beaucoup = chemins.length > 24;
  toile.setAttribute('aria-label', typo(`Graphe de l'utilisateur ${cas.utilisateur} vers ${cas.film} : ${pl(cas.a.length, 'chemin')}, dont ${nb(res.restants)} en place.`));
  anime();
}

function boutons() {
  const max = ordre(cas, unite).length;
  $('#exCombien').innerHTML = COMBIEN[unite].filter((k) => k <= max).map((k) => `<button type="button" data-k="${k}" aria-label="${pl(k, MOT[unite]).replace('faisceaus', 'faisceaux')}">${k}</button>`).join('');
}
const prend = (k) => { choix = new Set(ordre(cas, unite).slice(0, k)); };

function changeUnite(u) {
  const k = Math.min(choix.size || 1, u === 'familles' ? 1 : 3);
  unite = u; prend(k); boutons(); liste(); montre();
}

function changeCas(i) {
  cas = modele.cas[i];
  mode = 'complet'; prend(unite === 'familles' ? 1 : 3);
  $('#exFilm').textContent = cas.film;
  $('#exQui').textContent = `Recommandé à l'utilisateur ${cas.utilisateur}`;
  $('#exChemins').textContent = typo(cas.a.length < 5 ? `${pl(cas.a.length, 'chemin')} dans le graphe` : `${pl(cas.a.length, 'chemin')}, l'équivalent de ${nb(cas.n_eff, cas.n_eff < 30 ? 1 : 0)} de même poids`);
  $('#exCas').setAttribute('aria-valuetext', `${cas.film}, utilisateur ${cas.utilisateur}, ${pl(cas.a.length, 'chemin')}`);
  const p = proba(cas.logit), q = proba(cas.logit_sans);
  $('#exPlein').style.left = p * 100 + '%'; $('#exVide').style.left = q * 100 + '%';
  $('#exReperes').textContent = typo(`Repères : ${pc(q)} sans aucun chemin, ${pc(p)} avec tout le graphe.`);
  apres = null; survol = -1;
  geometrie(); boutons(); liste(); montre();
}

/* ---------- Branchements ---------- */
function branche() {
  $('#exCas').max = modele.cas.length - 1;
  $('#exCas').addEventListener('input', (e) => changeCas(+e.target.value));
  document.querySelectorAll('[data-unite]').forEach((b) => b.addEventListener('click', () => changeUnite(b.dataset.unite)));
  document.querySelectorAll('[data-mode]').forEach((b) => b.addEventListener('click', () => { mode = b.dataset.mode; montre(); }));
  $('#exCombien').addEventListener('click', (e) => { const b = e.target.closest('[data-k]'); if (b) { prend(+b.dataset.k); liste(); montre(); } });
  $('#exListe').addEventListener('click', (e) => {
    const b = e.target.closest('[data-u]'); if (!b) return;
    const u = +b.dataset.u;
    choix.has(u) ? choix.delete(u) : choix.add(u);
    montre();
  });
  const proche = (e) => {
    const r = toile.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    if (x < geo.ax - (geo.large ? 130 : 20) || x > geo.ax + 20) return -1;
    let i = -1, d = 14;
    geo.ya.forEach((v, j) => { if (Math.abs(v - y) < d) { d = Math.abs(v - y); i = j; } });
    return i;
  };
  toile.addEventListener('pointermove', (e) => { const i = proche(e); if (i !== survol) { survol = i; toile.style.cursor = i < 0 ? '' : 'pointer'; if (!avant) dessine(1); } });
  toile.addEventListener('pointerleave', () => { if (survol >= 0) { survol = -1; if (!avant) dessine(1); } });
  toile.addEventListener('click', (e) => {
    const i = proche(e); if (i < 0) return;
    if (unite !== 'faisceaux') { unite = 'faisceaux'; choix = new Set([i]); boutons(); }
    else choix.has(i) ? choix.delete(i) : choix.add(i);
    liste(); montre();
  });
  new ResizeObserver(() => { geometrie(); if (!avant) dessine(1); }).observe(toile);
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => dessine(1));
  document.fonts?.ready.then(() => dessine(1));
}

try {
  const r = await fetch('explorateur.json');
  if (!r.ok) throw new Error(r.status);
  modele = await r.json();
  branche();
  changeCas(+$('#exCas').value);
  $('#explorateur').dataset.etat = 'pret';
} catch (e) {
  $('#explorateur').dataset.etat = 'erreur';
  $('#exAttente').textContent = 'Les prédictions n\'ont pas pu être chargées. Rechargez la page pour réessayer ; les résultats de l\'étude restent lisibles plus bas.';
  console.warn(e);
}
