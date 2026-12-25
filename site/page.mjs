/* Les figures et les tableaux de la page, en français (/) et en anglais (/en/). */
import { langue, T } from './textes.mjs';

const $=s=>document.querySelector(s);
const fr=(x,d=2)=>x.toLocaleString(T.locale,{minimumFractionDigits:d,maximumFractionDigits:d});
const NS='http://www.w3.org/2000/svg';

let seed=7;const rnd=()=>(seed=seed*16807%2147483647)/2147483647;
/* ---------- Model families ---------- */
const fams=T.modeles;
const famPic={
 stat:`<rect x="20" y="70" width="22" height="30" fill="var(--mute)"/><rect x="50" y="40" width="22" height="60" fill="var(--mute)"/><rect x="80" y="20" width="22" height="80" fill="var(--hot)"/><rect x="110" y="55" width="22" height="45" fill="var(--mute)"/><text x="150" y="40" font-size="12" fill="currentColor">${T.populaires[0]}</text><text x="150" y="56" font-size="12" fill="currentColor">${T.populaires[1]}</text>`,
 heur:`<circle cx="22" cy="60" r="11" fill="var(--em)"/><rect x="70" y="20" width="18" height="12" rx="3" fill="var(--ink)"/><rect x="70" y="88" width="18" height="12" rx="3" fill="var(--ink)"/><circle cx="135" cy="26" r="6" fill="none" stroke="var(--mute)" stroke-width="2"/><circle cx="135" cy="94" r="6" fill="none" stroke="var(--mute)" stroke-width="2"/><rect x="180" y="52" width="22" height="16" rx="4" fill="var(--hot)"/><path d="M33 56 L70 26 M33 64 L70 94 M88 26 L129 26 M88 94 L129 94 M88 26 L129 94 M141 26 L180 58 M141 94 L180 62" stroke="currentColor" stroke-width="1.6" fill="none"/>`,
 ml:`<circle cx="22" cy="60" r="11" fill="var(--em)"/><rect x="180" y="52" width="22" height="16" rx="4" fill="var(--hot)"/><path d="M33 60 C80 10 130 10 180 58" stroke="var(--em)" stroke-width="6" fill="none"/><path d="M33 60 C80 60 130 60 180 60" stroke="var(--em)" stroke-width="3" fill="none"/><path d="M33 62 C80 110 130 110 180 64" stroke="var(--em)" stroke-width="1.5" fill="none"/><text x="104" y="12" font-size="12" text-anchor="middle" fill="currentColor">β collab.</text><text x="104" y="116" font-size="12" text-anchor="middle" fill="currentColor">β genre</text>`,
 bb:`<circle cx="22" cy="60" r="11" fill="var(--em)"/><rect x="180" y="52" width="22" height="16" rx="4" fill="var(--hot)"/><rect x="66" y="22" width="84" height="76" rx="10" fill="var(--ink)"/><g fill="var(--bg)">${[0,1,2,3].map(i=>[0,1,2,3].map(j=>`<rect x="${76+i*17}" y="${32+j*15}" width="11" height="9" rx="2" opacity="${.3+((i*7+j*3)%5)/7}"/>`).join('')).join('')}</g><path d="M33 60 L66 60 M150 60 L180 60" stroke="currentColor" stroke-width="2"/>`};
$('#fam').innerHTML=fams.map(f=>`<div class="box"><svg class="dia" viewBox="0 0 220 120" role="img" aria-label="${f.t}" style="margin-bottom:10px">${famPic[f.pic]}</svg><h3>${f.t}</h3>${f.tag?`<span class="tag ${f.tag}">${T.retenu[f.tag]}</span>`:''}<p style="margin:0">${f.d}</p></div>`).join('');

const auc=[[.499,.779],[.785,.803,.823,.851],[.835,.854,[.866,'em']],[[.841,'bk'],.848]]
 .map((r,i)=>[T.auc[i][0],r.map((v,j)=>[T.auc[i][j+1],...[v].flat()])]);
$('#aucRows').innerHTML=auc.map(([g,r])=>`<div class="grp">${g}</div>`+r.map(([l,v,c])=>`<span class="lab">${l}</span><div class="bar"><i class="${c||'gr'}" style="width:${(v-.4)/.6*100}%;${c?'':'opacity:.45'}"></i></div><span class="num">${fr(v,3)}</span>`).join('')).join('');

/* ---------- Mini graph used for units ---------- */
const N={U:[40,120,'u',T.mini.vous],F1:[150,45,'f','F1'],F2:[150,120,'f','F2'],F3:[150,195,'f','F3'],V1:[270,40,'v','user'],D:[270,95,'p',T.mini.real],V2:[270,150,'v','user'],G:[270,205,'g','genre'],M:[380,120,'m','Film']};
const E=[['U','F1'],['U','F2'],['U','F3'],['F1','V1'],['F1','D'],['F2','V1'],['F2','V2'],['F3','G'],['F3','V2'],['V1','M'],['D','M'],['V2','M'],['G','M']];
const key=(a,b)=>a+'-'+b;
function mini(hiE,hiN){
 let s='';
 for(const [a,b] of E){const [x1,y1]=N[a],[x2,y2]=N[b];const h=hiE.has(key(a,b));
  s+=`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${h?'var(--hot)':'var(--mute)'}" stroke-width="${h?4:1.6}"/>`}
 for(const [k,[x,y,t,l]] of Object.entries(N)){const h=hiN.has(k);
  if(t=='u')s+=`<circle cx="${x}" cy="${y}" r="20" fill="var(--em)"/><text x="${x}" y="${y+5}" text-anchor="middle" fill="#fff" font-weight="800" style="stroke:none">${l}</text>`;
  else if(t=='m')s+=`<rect x="${x-26}" y="${y-16}" width="52" height="32" rx="7" fill="var(--ink)"/><text x="${x}" y="${y+5}" text-anchor="middle" fill="var(--bg)" font-weight="800" style="stroke:none">${l}</text>`;
  else if(t=='f')s+=`<rect x="${x-17}" y="${y-12}" width="34" height="24" rx="5" fill="${h?'var(--hot)':'var(--ink)'}"/><text x="${x}" y="${y+5}" text-anchor="middle" fill="${h?'#fff':'var(--bg)'}" font-weight="700" style="stroke:none">${l}</text>`;
  else s+=`<circle cx="${x}" cy="${y}" r="9" fill="${t=='g'?'var(--pk)':'var(--bg)'}" stroke="${h?'var(--hot)':'var(--mute)'}" stroke-width="2.5"/><text x="${x+14}" y="${y+5}" fill="currentColor" font-size="13">${l}</text>`}
 return s}
const S=a=>new Set(a);
const fais1=S(['U-F1','F1-V1','F1-D','V1-M','D-M']);
const units=[[S(['U-F1']),S(['F1'])],[S(['U-F1','F1-D','D-M']),S(['F1'])],[fais1,S(['F1'])],
 [S(['U-F1','U-F2','U-F3','F1-V1','F2-V1','F2-V2','F3-V2','V1-M','V2-M']),S([])]].map(([e,n],i)=>({e,n,...T.unites[i]}));
$('#units').innerHTML=units.map((u,i)=>`<figure class="box"><svg class="dia" viewBox="0 0 420 240" role="img" aria-label="${u.t}${T.deuxPoints}${u.ex}">${mini(u.e,u.n)}</svg><h3 style="margin-top:8px">${i+1}. ${u.t}</h3><p style="margin:0 0 6px"><i>${u.ex}</i></p><span class="tag">${u.edges}</span><p class="small mute" style="margin:0">${u.v}</p></figure>`).join('');

/* ---------- Two real examples ---------- */
function example(svg,nPaths,anchorPaths,simple){
 seed=simple?5:9;
 const ux=34,mx=366,cy=120,nF=simple?3:14,nX=simple?5:18;
 const F=[...Array(nF)].map((_,i)=>[150,nF==1?cy:24+192*i/(nF-1)]);
 const X=[...Array(nX)].map((_,i)=>[260,nX==1?cy:20+200*i/(nX-1)]);
 const path=(f,x,st,w,o)=>`<path d="M${ux} ${cy} Q${(ux+f[0])/2} ${f[1]} ${f[0]} ${f[1]} T${x[0]} ${x[1]} Q${(x[0]+mx)/2} ${x[1]} ${mx} ${cy}" fill="none" stroke="${st}" stroke-width="${w}" stroke-opacity="${o}"/>`;
 let g='';
 for(let k=0;k<nPaths;k++)g+=path(F[Math.floor(rnd()*nF)],X[Math.floor(rnd()*nX)],'var(--mute)',1,simple?.6:.18);
 if(!simple){const a=F[4];for(let k=0;k<anchorPaths;k++)g+=path(a,X[Math.floor(rnd()*nX)],'var(--em)',1.4,.5)}
 g+=path(F[0],X[1],'var(--hot)',3.5,1)+path(F[simple?0:1],X[simple?2:3],'var(--hot)',3.5,1)+path(F[simple?1:2],X[simple?3:5],'var(--hot)',3.5,1);
 F.forEach(f=>g+=`<rect x="${f[0]-8}" y="${f[1]-5}" width="16" height="10" rx="2" fill="var(--ink)"/>`);
 X.forEach(x=>g+=`<circle cx="${x[0]}" cy="${x[1]}" r="4" fill="var(--bg)" stroke="var(--mute)" stroke-width="1.6"/>`);
 g+=`<circle cx="${ux}" cy="${cy}" r="16" fill="var(--em)"/><rect x="${mx-20}" y="${cy-13}" width="40" height="26" rx="6" fill="var(--hot)"/>`;
 if(!simple)g+=`<text x="150" y="${F[4][1]-10}" text-anchor="middle" font-size="12" fill="var(--emd)" font-weight="700">Fight Club</text>`;
 else g+=`<text x="150" y="${F[0][1]-12}" text-anchor="middle" font-size="12" fill="currentColor" font-weight="700">Music and Lyrics</text>`;
 svg.innerHTML=g}
example($('#exSimple'),9,0,true);example($('#exRed'),260,40,false);

/* ---------- Necessity / sufficiency rows ---------- */
const ns=[[T.ns[0],[.05,.08],[.03,.28]],[T.ns[1],[.18,.98],[.03,.29]],[T.ns[2],[.23,0],[.04,.13]],[T.ns[3],[.79,1.63],[.28,.81]],[T.ns[4],[.98,1.16],[.99,1.03]]];
const cap=1.2,w=v=>Math.max(0,Math.min(v,cap))/cap*100;
$('#nsRows').innerHTML=ns.map(([l,t,b])=>`<div class="grp" style="color:var(--ink);font-size:15px">${l}</div>`+
 [[T.necessite,0],[T.suffisance,1]].map(([m,i])=>`<span class="lab small">${m}</span><div style="display:grid;gap:3px"><div class="bar" style="height:12px"><i style="width:${w(t[i])}%"></i></div><div class="bar" style="height:12px"><i class="bk" style="width:${w(b[i])}%"></i></div></div><span class="num small">${fr(t[i])}<br><span style="font-weight:500">${fr(b[i])}</span></span>`).join('')).join('');

/* ---------- Bundles against chance ---------- */
const ctrl=[[T.temoins[0]],[T.temoins[2],'312','99 % [97 ; 100]','89 % [84 ; 93]','88 % [83 ; 93]','26 % [20 ; 33]',1],[T.temoins[3],'148','57 % [53 ; 62]','46 % [41 ; 51]','37 % [32 ; 42]','7 % [4 ; 10]'],[T.temoins[4],'312','91 % [88 ; 93]','12 % [8 ; 16]','12 % [8 ; 16]','10 % [7 ; 14]'],
 [T.temoins[1]],[T.temoins[2],'163','97 % [94 ; 99]','70 % [64 ; 75]','69 % [63 ; 74]','3 % [1 ; 5]',1],[T.temoins[3],'99','69 % [65 ; 73]','32 % [28 ; 37]','30 % [25 ; 34]','2 % [0 ; 3]'],[T.temoins[4],'163','88 % [85 ; 91]','15 % [11 ; 20]','15 % [10 ; 20]','3 % [1 ; 6]']];
$('#ctrlTab').innerHTML=ctrl.map(r=>r.length==1?`<tr><th colspan="6">${r[0]}</th></tr>`:`<tr class="${r[6]?'win':''}"><td>${r[0]}</td>${r.slice(1,6).map(c=>`<td class="n">${T.nombres(c)}</td>`).join('')}</tr>`).join('');

/* ---------- Redundancy law chart ---------- */
const law={mlT:[[15,.94],[55,.21],[175,.08],[550,.04],[1800,.03]],mlB:[[15,.12],[55,.03],[175,.03],[550,.01],[1800,0.004]],
 syT:[[11,.38],[23,.27],[70,.15],[319,.09],[1511,.05]],syB:[[11,.32],[23,.14],[70,.03],[319,.01],[1511,.01]]};
const ls=$('#lawSvg');
function drawLaw(){
 const W=ls.clientWidth,H=ls.clientHeight;if(!W||!H)return;
 const m={l:46,r:16,t:16,b:44},x0=Math.log10(8),x1=Math.log10(2500);
 const X=v=>m.l+(Math.log10(v)-x0)/(x1-x0)*(W-m.l-m.r),Y=v=>m.t+(1-v)*(H-m.t-m.b);
 let g='';
 [0,.25,.5,.75,1].forEach(v=>g+=`<line x1="${m.l}" x2="${W-m.r}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="${m.l-8}" y="${Y(v)+4}" text-anchor="end" font-size="13" fill="var(--mute)">${fr(v,v%.5?2:1)}</text>`);
 (W<520?[10,100,1000]:[10,30,100,300,1000]).forEach(v=>g+=`<text x="${X(v)}" y="${H-m.b+20}" text-anchor="middle" font-size="13" fill="var(--mute)">${v.toLocaleString(T.locale)}</text>`);
 g+=`<text x="${(W+m.l)/2}" y="${H-6}" text-anchor="middle" font-size="13" fill="currentColor">${T.loi[0]}</text>`;
 const line=(d,c,dash)=>`<polyline points="${d.map(([a,b])=>X(a)+','+Y(b)).join(' ')}" fill="none" stroke="${c}" stroke-width="${dash?2:3}" ${dash?'stroke-dasharray="6 5"':''}/>`+d.map(([a,b])=>`<circle cx="${X(a)}" cy="${Y(b)}" r="${dash?3.5:5}" fill="${dash?'var(--bg)':c}" stroke="${c}" stroke-width="2"/>`).join('');
 g+=line(law.syT,'var(--em)',1)+line(law.syB,'var(--ink)',1)+line(law.mlT,'var(--em)')+line(law.mlB,'var(--ink)');
 g+=`<text x="${X(15)+10}" y="${Y(.94)+4}" font-size="13" font-weight="700" fill="var(--emd)">${T.loi[1]}</text>`;
 g+=`<text x="${X(1800)}" y="${Y(.2)}" text-anchor="end" font-size="13" font-weight="700" fill="currentColor">${T.loi[2]}</text>`;
 ls.innerHTML=g}
const roLaw=new ResizeObserver(drawLaw);roLaw.observe(ls);

/* ---------- Structure cards ---------- */
const st=['dense','mix','noise','hub','size','sparse'].map((p,i)=>({p,...T.structure[i]}));
function stPic(p){seed=p.length*97;let g='';const pts=(n)=>[...Array(n)].map(()=>[10+rnd()*180,10+rnd()*70]);
 const draw=(P,E,c='var(--mute)')=>E.map(([a,b])=>`<line x1="${P[a][0]}" y1="${P[a][1]}" x2="${P[b][0]}" y2="${P[b][1]}" stroke="${c}" stroke-width="1.2"/>`).join('')+P.map(([x,y])=>`<circle cx="${x}" cy="${y}" r="3.5" fill="var(--ink)"/>`).join('');
 const randE=(n,k)=>[...Array(k)].map(()=>[Math.floor(rnd()*n),Math.floor(rnd()*n)]);
 if(p=='dense'){const P=pts(16);g=draw(P,randE(16,60))}
 else if(p=='sparse'){const P=pts(16);g=draw(P,randE(16,12))}
 else if(p=='mix'){const P=pts(18);g=draw(P,randE(18,26))}
 else if(p=='noise'){const P=pts(16);g=draw(P,randE(16,18))+draw(P,randE(16,10),'var(--hot)')}
 else if(p=='hub'){const P=pts(16);P[0]=[100,45];g=draw(P,[...Array(15)].map((_,i)=>[0,i+1]).concat(randE(16,6)))}
 else {const P=pts(34);g=draw(P,randE(34,42))}
 return g}
$('#struct').innerHTML=st.map(s=>`<div class="box"><svg class="dia" viewBox="0 0 200 90" role="img" aria-label="${s.t}" style="margin-bottom:8px">${stPic(s.p)}</svg><h3>${s.t}</h3><p style="margin:0">${s.e}</p></div>`).join('');

/* ---------- Rules ---------- */
const rules=[[T.regles[0],14.3,0,'3,0 / 3,0','8 / 8','0'],[T.regles[1],15.8,.5,'7,0 / 7,0','18 / 18','0'],[T.regles[2],0,0,'3,0 / 3,0','3 / 3','0'],[T.regles[3],88.2,68.7,'3,0 / 3,0','312 / 163','0'],[T.regles[4],98.2,100,'1,0 / 1,0','1 613 / 1 014','0'],
 [T.regles[5],99.2,100,'1,7 / 1,4','1 590 / 1 013','0'],[T.regles[6],100,100,'1,7 / 2,5','364 / 240','5 / 6',1],[T.regles[7],100,100,'1,8 / 2,5','362 / 239','13 / 16'],[T.regles[8],100,100,'1,0 / 1,0','1 034 / 753','—']];
$('#ruleRows').innerHTML=rules.map(([l,t,b,,,,h])=>`<span class="lab" style="${h?'font-weight:800':''}">${l}</span><div style="display:grid;gap:3px"><div class="bar" style="height:12px"><i style="width:${t}%"></i></div><div class="bar" style="height:12px"><i class="bk" style="width:${b}%"></i></div></div><span class="num small">${fr(t,1)}${T.pourcent}<br><span style="font-weight:500">${fr(b,1)}${T.pourcent}</span></span>`).join('');
$('#ruleTab').innerHTML=rules.map(([l,,,u,a,c,h])=>`<tr class="${h?'win':''}"><td>${l}</td><td class="n">${T.nombres(u)}</td><td class="n">${T.nombres(a)}</td><td class="n">${c}</td></tr>`).join('');
document.querySelectorAll('.stack').forEach(t=>{const hd=[...t.rows[0].cells].map(c=>c.textContent);[...t.tBodies[0].rows].forEach(r=>[...r.cells].forEach((c,i)=>c.dataset.l=hd[i]))});

/* ---------- Consensus ---------- */
const cons=T.consensus;
$('#cons').innerHTML=cons.map((c,i)=>`<div class="box"><h3><span style="color:var(--em);font-size:28px">✓</span>${c.t}</h3><p>${c.d}</p><div class="ev">${c.ev.map(e=>`<span>${e}</span>`).join('')}</div></div>`).join('');

/* timeline dots */
seed=3;let d='';for(let i=0;i<30;i++){const x=20+i*18;d+=`<circle cx="${x}" cy="60" r="6" fill="${x<408?'var(--em)':'var(--hot)'}" ${x<408?'':'fill-opacity=".35" stroke="var(--hot)" stroke-width="2"'}/>`}
$('#dots').innerHTML=d;

/* espaces insécables, en français : aucune ponctuation seule en début de ligne, aucun millier coupé */
if(langue==='fr'){const mots=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
while(mots.nextNode()){const n=mots.currentNode;if(/SCRIPT|STYLE/.test(n.parentNode.tagName))continue;
 const v=n.data.replace(/ (?=[:;?!»%])/g,'\u00a0').replace(/« /g,'«\u00a0').replace(/(\d) (?=\d{3}(?!\d))/g,'$1\u00a0');if(v!==n.data)n.data=v}}

/* une ancre ouvre le chapitre visé */
const chaps=[...document.querySelectorAll('.chap')],tout=$('#toutOuvrir');
const ouvre=h=>{const c=h.length>1&&document.getElementById(h.slice(1));if(c&&c.matches('.chap')){c.open=true;c.scrollIntoView()}};
document.addEventListener('click',e=>{const a=e.target.closest('a[href^="#"]');if(a)ouvre(a.hash)});
addEventListener('hashchange',()=>ouvre(location.hash));ouvre(location.hash);
tout.addEventListener('click',()=>{const o=chaps.some(c=>!c.open);chaps.forEach(c=>c.open=o)});
chaps.forEach(c=>c.addEventListener('toggle',()=>tout.textContent=chaps.every(c=>c.open)?T.refermer:T.ouvrir));

/* changer de langue garde la section où l'on est */
$('.langue').addEventListener('click',e=>{e.currentTarget.hash=location.hash});
