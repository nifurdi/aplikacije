import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const APP_VERSION = '1.0.5';
const KEY = 'limfjorden-state-v1';

// Automatska provjera nove verzije pri svakom pokretanju (version.json se uvijek čita s mreže)
async function checkForUpdate() {
  try {
    const r = await fetch('version.json?t=' + Date.now(), { cache: 'no-store' });
    const j = await r.json();
    const k = 'reload-' + j.verzija;
    if (j.verzija && j.verzija !== APP_VERSION && !sessionStorage.getItem(k)) {
      sessionStorage.setItem(k, '1');   // zaštita od beskonačnog osvježavanja
      location.reload();
    }
  } catch (e) { /* offline: ostaje zadnja spremljena verzija */ }
}
checkForUpdate();

document.getElementById('ver').textContent = APP_VERSION;
document.getElementById('ver2').textContent = APP_VERSION;

// ---------- DIJELOVI (stranice 10–13 uputa) ----------
const PARTS = [
  { n: 1, dim: '1980×564×16', box: '5/5', qty: 1 },
  { n: 2, dim: '1980×564×16', box: '5/5', qty: 1 },
  { n: 3, dim: '1876×544×16', box: '3/5', qty: 1 },
  { n: 4, dim: '681×544×16', box: '1/5', qty: 1 },
  { n: 5, dim: '1876×544×16', box: '3/5', qty: 1 },
  { n: 6, dim: '681×544×16', box: '1/5', qty: 1 },
  { n: 7, dim: '1800×581×16', box: '2/5', qty: 1 },
  { n: 8, dim: '578×544×16', box: '3/5', qty: 1 },
  { n: 9, dim: '546×68×32', box: '1/5', qty: 2 },
  { n: 10, dim: '578×498×16', box: '2/5 i 3/5', qty: 5, note: 'Na kutiji 2/5 piše ×3, a na crtežu ima 5 polica. Provjeri broj.' },
  { n: 11, dim: '1766×561×16', box: '2/5', qty: 1 },
  { n: 12, dim: '1876×70×16', box: '5/5', qty: 1 },
  { n: 13, dim: '1218×582×16', box: '4/5', qty: 1 },
  { n: 14, dim: '1890×582×16', box: '4/5', qty: 2 },
  { n: 15, dim: '582×205×16', box: '4/5', qty: 3 },
  { n: 16, dim: '500×156×16', box: '1/5', qty: 3 },
  { n: 17, dim: '500×156×16', box: '1/5', qty: 3 },
  { n: 18, dim: '489×154×16', box: '3/5', qty: 3 },
  { n: 19, dim: '498×498×2,5', box: '1/5', qty: 3 },
  { n: 20, dim: '1876×70×16', box: '5/5', qty: 1 },
  { n: 21, dim: '546×70×16', box: '1/5', qty: 1 },
  { n: 22, dim: '1766×88×16', box: '2/5', qty: 1 },
  { n: 23, dim: '1900×594×2,5', box: '5/5', qty: 3 },
  { n: 24, dim: '572×20×15', box: '3/5', qty: 2 },
  { n: 25, dim: '1178×44×16', box: '2/5', qty: 1 },
];
const BOXES = ['1/5', '2/5', '3/5', '4/5', '5/5'];

// ---------- PRIBOR (stranica 8/46) ----------
const HW = {
  A: { name: 'klin 22 mm', ref: 6 },
  B: { name: 'vijak 3,5×16', ref: 30 },
  C: { name: 'vijak 7×50', ref: 16 },
  D: { name: 'vijak 6,3×13', ref: 24 },
  E: { name: 'kutnik 75×32', ref: 2 },
  F: { name: 'vijak 4×30', ref: 5 },
  G: { name: 'klin 8×35', ref: 84 },
  H: { name: 'spojnica Ø15×13', ref: 36 },
  J: { name: 'tiplica 43 mm', ref: 36 },
  K: { name: 'imbus 4 mm', ref: 1 },
  L: { name: 'držač Ø5×10', ref: 16 },
  M: { name: 'vijak 3×20', ref: 18 },
  N: { name: 'čavlić 1,2×25', ref: 55 },
  Q: { name: 'šarnir 104×62×23', ref: 11 },
  R: { name: 'pločica 22×9×2', ref: 12 },
  S: { name: 'držač 33×19×19', ref: 4 },
  T: { name: 'kutnik 40×20×20', ref: 1 },
  CL: { name: 'vodilica 500 mm (L)', ref: 3 },
  CR: { name: 'vodilica 500 mm (R)', ref: 3 },
  DL: { name: 'vodilica 500 mm (DL)', ref: 3 },
  DR: { name: 'vodilica 500 mm (DR)', ref: 3 },
};

// ---------- KORACI (stranice 14–45 uputa; m = broj stranice u uputi) ----------
// v: varijanta ('shelf' = A/B/C, 'door' = L/R)
const STEPS = [
  { n: 1, m: 14, hw: { G: 8 }, parts: [8], t: 'Ukucaj 8 klinova G u ploču 8.' },
  { n: 2, m: 14, hw: { G: 7 }, parts: [3], t: 'Ukucaj 7 klinova G u ploču 3.' },
  { n: 3, m: 15, hw: { C: 2, K: 1 }, parts: [3, 8], t: 'Spoji ploče 3 i 8 vijcima C. Na uputi piše J za imbus; vjerojatno je K.' },
  { n: 4, m: 15, hw: { G: 7 }, parts: [5], t: 'Ukucaj 7 klinova G u ploču 5.' },
  { n: 5, m: 16, hw: { C: 2, K: 1 }, parts: [5], t: 'Spoji ploču 5 s već složenim dijelom vijcima C.' },
  { n: 6, m: 16, hw: { D: 12, CR: 3, G: 6, J: 2 }, parts: [4], t: 'Na ploču 4 pričvrsti vodilice CR (3 kom.), D vijcima i tiplicama J.' },
  { n: 7, m: 17, hw: { D: 12, CL: 3, G: 6, J: 2 }, parts: [6], t: 'Na ploču 6 pričvrsti vodilice CL (3 kom.), D vijcima i tiplicama J.' },
  { n: 8, m: 17, hw: { G: 4 }, parts: [9], t: 'Ukucaj 4 klina G u letve 9 (2 kom.).' },
  { n: 9, m: 18, hw: { H: 4 }, parts: [9, 6, 4], t: 'Spoji letve 9 s pločama 6 i 4 spojnicama H.' },
  { n: 10, m: 18, hw: {}, parts: [6, 4], t: 'Nastavak prethodnog koraka. Bez novog pribora.' },
  { n: 11, m: 19, hw: { J: 2 }, parts: [21], t: 'Na ploču 21 pričvrsti 2 tiplice J.' },
  { n: 12, m: 19, hw: { H: 2 }, parts: [21], t: 'Ploču 21 umetni u sklop i učvrsti spojnicama H.' },
  { n: 13, m: 20, hw: { G: 8, J: 6 }, parts: [12, 20], t: 'Na ploče 12 i 20 pričvrsti klinove G i tiplice J.' },
  { n: 14, m: 20, hw: { H: 6 }, parts: [12, 20], t: 'Ploče 12 i 20 učvrsti spojnicama H.' },
  { n: 15, m: 21, hw: { A: 2, G: 10 }, parts: [22, 11], t: 'Ploču 22 spoji s pločom 11 klinovima G; na ploču 22 stavi 2 klina A.' },
  { n: 16, m: 21, hw: { C: 2, K: 1 }, parts: [11, 22], t: 'Spoji ploče 11 i 22 vijcima C.' },
  { n: 17, m: 22, hw: { C: 4, K: 1 }, parts: [11], t: 'Učvrsti ploču 11 s ostatkom sklopa vijcima C (4 kom.).' },
  { n: 18, m: 22, hw: { J: 2 }, parts: [1], t: 'Na ploču 1 pričvrsti 2 tiplice J.' },
  { n: 19, m: 23, hw: { A: 2, G: 2 }, parts: [1], t: 'Na ploču 1 stavi 2 klina A i 2 klina G.' },
  { n: 20, m: 23, hw: { H: 2 }, parts: [1], t: 'Ploču 1 učvrsti spojnicama H.' },
  { n: 21, m: 24, hw: { A: 2, G: 2, J: 2 }, parts: [2], t: 'Na ploču 2 stavi 2 klina A, 2 klina G i 2 tiplice J.' },
  { n: 22, m: 24, hw: { H: 2 }, parts: [2], t: 'Ploču 2 učvrsti spojnicama H.' },
  { n: 23, m: 25, hw: { J: 8 }, parts: [7], t: 'Na gornju ploču 7 pričvrsti 8 tiplica J.' },
  { n: 24, m: 25, hw: { E: 2, B: 4 }, parts: [7], t: 'Na ploču 7 pričvrsti kutnike E s vijcima B (4 kom.).' },
  { n: 25, m: 26, hw: { H: 8 }, parts: [7], t: 'Ploču 7 spoji s bočnim dijelovima spojnicama H (8 kom.).' },
  { n: 26, m: 27, hw: {}, parts: [23], t: 'Umetni leđa 23 u sklop. Pazi na smjer.' },
  { n: 27, m: 28, hw: { N: 55, R: 12, T: 1 }, parts: [23], t: 'Pričvrsti leđa 23 čavlićima N, pločicama R i kutnikom T. Koristi libelu i metar.' },
  { n: 28, m: 29, hw: {}, parts: [1, 2], warn: 'Obavezno pričvrsti ormar za zid. Ormar je visok 2001 mm.', t: 'Pričvrsti kutnike E na zid i na ormar. Vijci prema slici 28 (oznaka "?").' },
  { n: 29, m: 30, hw: {}, parts: [], t: 'Odaberi varijantu polica A, B ili C (crtež 29). Odaberi gore u postavkama.' },
  { n: 30, m: 31, v: { shelf: 'A' }, hw: { B: 4, S: 4, L: 16 }, parts: [10, 21], t: 'Varijanta A: police 10 i letva 21. Pričvrsti držače S i L i vijke B.' },
  { n: 31, m: 32, v: { shelf: 'B' }, hw: { B: 4, S: 4, L: 16 }, parts: [10, 21], t: 'Varijanta B: police 10 i letva 21. Pričvrsti držače S i L i vijke B.' },
  { n: 32, m: 33, v: { shelf: 'C' }, hw: { B: 4, S: 4, L: 16 }, parts: [10, 21], t: 'Varijanta C: police 10 i letva 21. Pričvrsti držače S i L i vijke B.' },
  { n: 33, m: 34, hw: { J: 12 }, parts: [15], t: 'Na ladice 15 (3 kom.) pričvrsti tiplice J.' },
  { n: 34, m: 34, hw: { G: 12 }, parts: [17, 16], t: 'Spoji bočne stranice ladica 17 i 16 klinovima G (3 kom. svakog).' },
  { n: 35, m: 35, hw: { H: 12 }, parts: [16, 17], t: 'Ladicu složi spojnicama H (12 kom.).' },
  { n: 36, m: 35, hw: {}, parts: [19], t: 'Izmjeri 498 mm i pričvrsti dno 19 (3 kom.). Bez pribora.' },
  { n: 37, m: 36, hw: { G: 12 }, parts: [18], t: 'Na prednje dijelove 18 (3 kom.) stavi klinove G.' },
  { n: 38, m: 36, hw: { C: 6, K: 1 }, parts: [18], t: 'Složi okvire vijcima C (6 kom.) i imbusom K.' },
  { n: 39, m: 37, hw: { M: 18, DL: 3, DR: 3 }, parts: [15], t: 'Na ladice 15 montiraj vodilice DL i DR (450 mm) vijcima M. Ne koristi B.' },
  { n: 40, m: 37, hw: {}, parts: [15], t: 'Umetni ladice u sklop i provjeri klizanje.' },
  { n: 41, m: 38, hw: { B: 6, Q: 3 }, parts: [13], t: 'Na vrata 13 pričvrsti šarnire Q (3 kom.) vijcima B.' },
  { n: 42, m: 38, hw: { B: 16, Q: 8 }, parts: [14], t: 'Na vrata 14 (2 kom.) pričvrsti šarnire Q (8 kom.) vijcima B.' },
  { n: 43, m: 39, hw: {}, parts: [14], t: 'Postavi vrata 14 na sklop i podesi šarnire.' },
  { n: 44, m: 40, hw: {}, parts: [], t: 'Provjeri pravac otvaranja: lijevo ili desno (crtež 44).' },
  { n: 45, m: 41, v: { door: 'L' }, hw: { F: 5 }, parts: [25], t: 'Lijeva varijanta: pričvrsti letvu 25 vijcima F (5 kom.).' },
  { n: 46, m: 42, v: { door: 'L' }, hw: {}, parts: [13], t: 'Lijeva varijanta: podesi vrata 13 prema crtežu.' },
  { n: 47, m: 43, v: { door: 'R' }, hw: { F: 5 }, parts: [25], t: 'Desna varijanta: pričvrsti letvu 25 vijcima F (5 kom.).' },
  { n: 48, m: 44, v: { door: 'R' }, hw: {}, parts: [13], t: 'Desna varijanta: podesi vrata 13 prema crtežu.' },
  { n: 49, m: 45, hw: {}, parts: [], t: 'Završno podešavanje šarnira. Provjeri nosivost: police do 10 kg, ladice do 5 kg, gornja ploča do 40 kg.' },
];

// ---------- STANJE ----------
// ---------- PROJEKTI (više spremljenih ormara; svaki ima svoje stanje) ----------
const PKEY = 'montnik-projekti-v1';
const TAB_KEY = 'montnik-tab';
const blank = () => ({ done: {}, parts: {}, shelf: 'A', door: 'L', pos: 0 });
let P = null;
try { P = JSON.parse(localStorage.getItem(PKEY) || 'null'); } catch (e) { P = null; }
if (!P || !P.list || !P.list[P.cur]) {
  // prijelaz s verzije 1.0.x: stari napredak postaje prvi projekt
  let old = {};
  try { old = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) {}
  P = { cur: 'p1', list: { p1: { name: 'Moj ormar', data: Object.assign(blank(), old) } } };
}
let state = Object.assign(blank(), P.list[P.cur].data);
const save = () => {
  P.list[P.cur].data = { done: state.done, parts: state.parts, shelf: state.shelf, door: state.door, pos: state.pos };
  try { localStorage.setItem(PKEY, JSON.stringify(P)); } catch (e) {}
};

const active = s => !s.v || Object.entries(s.v).every(([k, val]) => state[k] === val);
const activeSteps = () => STEPS.filter(active);

// ---------- KORACI UI ----------
const $ = id => document.getElementById(id);
function renderSteps() {
  const list = activeSteps();
  if (state.pos >= list.length) state.pos = list.length - 1;
  if (state.pos < 0) state.pos = 0;
  const s = list[state.pos];
  if (!s) return;
  $('stepTitle').textContent = `Korak ${s.n}`;
  $('stepPos').textContent = `${state.pos + 1} / ${list.length}`;
  const doneCount = list.filter(x => state.done[x.n]).length;
  $('prog').style.width = (doneCount / list.length * 100) + '%';
  $('progTxt').textContent = `Gotovo ${doneCount} od ${list.length} koraka`;
  const partTiles = s.parts.map(p => {
    const pt = PARTS.find(x => x.n === p);
    return `<div class="tile"><b>${p}</b><small>${pt ? pt.dim + ' mm' : ''}</small><small>kutija ${pt ? pt.box : '?'}</small></div>`;
  }).join('');
  const hwTiles = Object.entries(s.hw).map(([k, q]) => `<div class="tile hw"><b>${q}×</b><span>${k}</span><small>${HW[k].name}</small></div>`).join('');
  $('stepCard').innerHTML = `
    <p class="big">${s.t}</p>
    ${s.warn ? `<div class="warn">⚠️ ${s.warn}</div>` : ''}
    ${partTiles ? `<div class="lbl">Dijelovi za ovaj korak</div><div class="tiles">${partTiles}</div>` : ''}
    ${hwTiles ? `<div class="lbl">Pribor</div><div class="tiles">${hwTiles}</div>` : '<div class="muted" style="margin-top:8px">Bez novog pribora</div>'}
    <div class="muted" style="margin-top:10px">Stranica u uputi: ${s.m}/46</div>`;
  $('toggleDone').textContent = state.done[s.n] ? 'Vrati nedovršeno' : 'Označi gotovo';
  $('toggleDone').className = 'btn ' + (state.done[s.n] ? 'ok' : 'pri');
  $('prev').disabled = state.pos === 0;
  $('next').disabled = state.pos >= list.length - 1;
  highlight3D(s);
  render2D(s);
  if (pdfDoc) showPdfPage(s.m);
}

function go(d) {
  const len = activeSteps().length;
  const np = Math.min(len - 1, Math.max(0, state.pos + d));
  if (np === state.pos) return;
  state.pos = np; save(); renderSteps();
}
$('prev').onclick = () => go(-1);
$('next').onclick = () => go(1);

// prstom lijevo/desno (ignorira se dodir ide na 3D prikaz)
function attachSwipe(el) {
  let x0 = null, y0 = null, t0 = 0;
  el.addEventListener('touchstart', e => {
    if (e.target.closest('#three') || e.touches.length !== 1) { x0 = null; return; }
    x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; t0 = Date.now();
  }, { passive: true });
  el.addEventListener('touchend', e => {
    if (x0 === null) return;
    const t = e.changedTouches[0];
    const dx = t.clientX - x0, dy = t.clientY - y0;
    x0 = null;
    if (Date.now() - t0 < 800 && Math.abs(dx) > 60 && Math.abs(dx) > Math.abs(dy) * 1.5) {
      if (dx < 0) go(1); else go(-1);
    }
  }, { passive: true });
}
attachSwipe($('tab-steps'));
attachSwipe($('tab-pdf'));

// Boje dijelova (jasno razlikovane) i nazivi za legendu
const COLORS = {
  top: '#5b7c99', base: '#6b4f3a', sideL: '#c8a27a', sideR: '#c8a27a', mid: '#9aa5b1',
  frames: '#7fa36b', shelves: '#e6d28a', drawers: '#8fb8de', doorsLR: '#f2eee6', doorM: '#c9a7d6', back: '#d9d4c7',
};
const HOT = '#ff6b00';
const LEG = {
  top: 'Gornja ploča', base: 'Donja ploča', sideL: 'Bočna lijeva', sideR: 'Bočna desna', mid: 'Pregrade',
  frames: 'Letve i okviri', shelves: 'Police', drawers: 'Ladice', doorsLR: 'Vrata lijevo/desno', doorM: 'Srednja vrata', back: 'Leđa',
};

// 2D prikaz ormara sprijeda + točkice za poziciju u koracima
const SVG_BODY = {
  top: [[0, 1985, 1800, 16]],
  base: [[0, 0, 1800, 16]],
  sideL: [[0, 16, 16, 1969]],
  sideR: [[1784, 16, 16, 1969]],
  mid: [[572, 16, 16, 1969], [1212, 16, 16, 1969]],
  frames: [[16, 1915, 1768, 70], [16, 1200, 1768, 44]],
  shelves: [300, 600, 900, 1200, 1500].map(y => [1222, y, 562, 16]),
  drawers: [100, 250, 400].map(y => [596, y, 608, 144]),
  doorsLR: [[4, 20, 574, 1976], [1222, 20, 574, 1976]],
  doorM: [[585, 782, 630, 1218]],
  back: [],
};
function render2D(s) {
  const cur = new Set(s.parts.map(p => PART_COMP[p]).filter(Boolean));
  let out = '<rect x="0" y="0" width="1800" height="2030" fill="#f3f0ea"/>';
  Object.entries(SVG_BODY).forEach(([key, rects]) => {
    if (firstUse[key] === undefined || firstUse[key] > s.n) return; // još nije na redu
    const hot = cur.has(key);
    const fill = hot ? HOT : COLORS[key];
    const op = key.startsWith('doors') || key === 'doorM' ? ' fill-opacity="0.85"' : '';
    const stroke = hot ? '#7a2e00' : '#4b3b2a';
    const labels = s.parts.filter(p => PART_COMP[p] === key); // brojevi dijelova koji se rade u ovom koraku
    rects.forEach(([x, y, w, h]) => {
      const sy = 2010 - (y + h); // pretvorba iz koordinata odozdo u SVG
      out += `<rect x="${x}" y="${sy}" width="${w}" height="${h}" fill="${fill}" stroke="${stroke}" stroke-width="${hot ? 8 : 3}"${op}/>`;
      if (hot && labels.length) {
        out += `<text x="${x + w / 2}" y="${sy + h / 2 + 40}" text-anchor="middle" font-size="110" font-weight="700" fill="#111" stroke="#fff" stroke-width="12" paint-order="stroke">${labels.join(', ')}</text>`;
      }
    });
  });
  // oznaka ako korak nema dijelova (npr. samo upute)
  if (!s.parts.length) out += '<text x="900" y="1000" text-anchor="middle" font-size="90" fill="#6b7280">Bez dijelova u ovom koraku</text>';
  $('svg2d').innerHTML = out;

  const list = activeSteps();
  const idx = list.indexOf(s);
  $('dots').innerHTML = list.map((x, i) => `<button class="${i === idx ? 'cur' : (state.done[x.n] ? 'done' : '')}" data-i="${i}" aria-label="Korak ${x.n}"></button>`).join('');
  $('dots').querySelectorAll('button').forEach(b => b.onclick = () => { state.pos = +b.dataset.i; save(); renderSteps(); });
  const prep = s.parts.map(p => {
    const pt = PARTS.find(x => x.n === p);
    return pt ? `dio ${p} (kutija ${pt.box})` : `dio ${p}`;
  });
  $('posTxt').textContent = `Korak ${s.n} · pozicija ${idx + 1} od ${list.length}` + (prep.length ? ` · pripremi: ${prep.join(', ')}` : ' · bez dijelova za pripremu');
}
$('toggleDone').onclick = () => {
  const s = activeSteps()[state.pos];
  state.done[s.n] = !state.done[s.n];
  save(); renderSteps();
};
$('resetAll').onclick = () => {
  if (!confirm('Obrisati sav napredak (koraci i dijelovi)?')) return;
  state.done = {}; state.parts = {}; state.pos = 0; save(); renderAll();
};
$('selShelf').value = state.shelf;
$('selDoor').value = state.door;
$('selShelf').onchange = e => { state.shelf = e.target.value; state.pos = 0; save(); renderAll(); };
$('selDoor').onchange = e => { state.door = e.target.value; state.pos = 0; save(); renderAll(); };

// ---------- PROJEKTI UI ----------
function loadProject(id) {
  P.cur = id;
  state = Object.assign(blank(), P.list[id].data);
  save(); renderAll();
}
function renderProjects() {
  $('selProj').innerHTML = Object.entries(P.list).map(([id, p]) => `<option value="${id}" ${id === P.cur ? 'selected' : ''}>${p.name}</option>`).join('');
}
$('selProj').onchange = e => loadProject(e.target.value);
$('newProj').onclick = () => {
  const name = prompt('Naziv novog projekta (npr. Ormar u dnevnoj sobi):');
  if (!name || !name.trim()) return;
  const id = 'p' + Date.now();
  P.list[id] = { name: name.trim(), data: blank() };
  loadProject(id);
};
$('renProj').onclick = () => {
  const name = prompt('Novi naziv projekta:', P.list[P.cur].name);
  if (!name || !name.trim()) return;
  P.list[P.cur].name = name.trim(); save(); renderProjects();
};
$('delProj').onclick = () => {
  if (Object.keys(P.list).length === 1) {
    if (!confirm('Obrisati napredak u ovom (jedinom) projektu?')) return;
    state = blank(); save(); renderAll(); return;
  }
  if (!confirm('Obrisati projekt "' + P.list[P.cur].name + '"?')) return;
  delete P.list[P.cur];
  loadProject(Object.keys(P.list)[0]);
};

// ---------- DIJELOVI UI ----------
function renderParts() {
  $('partsList').innerHTML = BOXES.map(b => {
    const items = PARTS.filter(p => p.box.startsWith(b) || p.box.includes(b)).map(p => `
      <label class="cb ${state.parts[p.n] ? 'done' : ''}">
        <input type="checkbox" data-part="${p.n}" ${state.parts[p.n] ? 'checked' : ''}>
        <span><b>Dio ${p.n}</b> · ${p.dim} mm · ×${p.qty}${p.note ? `<br><small class="muted">${p.note}</small>` : ''}</span>
      </label>`).join('');
    return `<div class="card"><h2>Kutija ${b}</h2>${items}</div>`;
  }).join('');
  document.querySelectorAll('[data-part]').forEach(cb => cb.onchange = e => {
    state.parts[e.target.dataset.part] = e.target.checked; save(); renderParts();
  });
  // pribor
  const need = {};
  // K (imbus 4 mm) je alat, a ne potrošni dio, pa se ne zbraja po koracima
  activeSteps().forEach(s => Object.entries(s.hw).forEach(([k, q]) => { if (k !== 'K') need[k] = (need[k] || 0) + q; }));
  let rows = '<tr><th>Oznaka</th><th>Naziv</th><th>Treba</th><th>Popis</th></tr>';
  Object.keys(HW).forEach(k => {
    if (k === 'K') { rows += `<tr><td>K</td><td>${HW.K.name} (alat)</td><td>–</td><td>${HW.K.ref}</td></tr>`; return; }
    const n = need[k] || 0;
    const r = HW[k].ref;
    const cls = n === 0 ? '' : (n === r ? 'ok-t' : 'bad-t');
    rows += `<tr><td>${k}</td><td>${HW[k].name}</td><td class="${cls}">${n}</td><td>${r}</td></tr>`;
  });
  $('hwTable').innerHTML = rows;
}

// ---------- PDF ----------
let pdfDoc = null;
const pdfCache = {};
function pdfPageFor(m) { return m >= 8 ? m - 4 : m + 1; }
$('pdfFile').onchange = async e => {
  const f = e.target.files[0];
  if (!f) return;
  if (!window.pdfjsLib) { $('pdfMsg').textContent = 'PDF biblioteka se nije učitala (provjeri internet).'; return; }
  pdfDoc = await pdfjsLib.getDocument({ data: await f.arrayBuffer() }).promise;
  Object.keys(pdfCache).forEach(k => delete pdfCache[k]);
  $('pdfMsg').textContent = `Učitano: ${pdfDoc.numPages} stranica.`;
  const s = activeSteps()[state.pos];
  if (s) showPdfPage(s.m);
};
async function showPdfPage(m) {
  if (!pdfDoc) return;
  const num = pdfPageFor(m);
  if (num < 1 || num > pdfDoc.numPages) { $('pdfMsg').textContent = `Stranica ${m}/46 nije u ovom PDF-u.`; return; }
  const page = await pdfDoc.getPage(num);
  const vp0 = page.getViewport({ scale: 1 });
  const width = Math.min(680, window.innerWidth - 40);
  const scale = width / vp0.width;
  const vp = page.getViewport({ scale });
  const c = $('pdfcanvas');
  c.width = vp.width; c.height = vp.height;
  await page.render({ canvasContext: c.getContext('2d'), viewport: vp }).promise;
  $('pdfMsg').textContent = `Stranica ${m}/46`;
}

// ---------- 3D ----------
const COMP = {
  top: [[1800, 16, 581, 900, 1992, 290]],
  base: [[1766, 16, 561, 900, 8, 280]],
  sideL: [[16, 1980, 564, 8, 1000, 290]],
  sideR: [[16, 1980, 564, 1792, 1000, 290]],
  mid: [[16, 1876, 544, 580, 1000, 290], [16, 1876, 544, 1220, 1000, 290]],
  frames: [[1766, 70, 544, 900, 1930, 290], [1766, 44, 544, 900, 1200, 290]],
  shelves: [300, 600, 900, 1200, 1500].map(y => [578, 16, 498, 1510, y, 290]),
  drawers: [100, 250, 400].map(y => [489, 144, 483, 900, y, 290]),
  doorsLR: [[582, 1890, 16, 290, 1000, -8], [582, 1890, 16, 1510, 1000, -8]],
  doorM: [[582, 1218, 16, 900, 1400, -8]],
  back: [[1766, 1980, 3, 900, 1000, 575]],
};
// koji dio pripada kojoj komponenti (pojednostavljeno)
const PART_COMP = { 1: 'sideL', 2: 'sideR', 3: 'mid', 5: 'mid', 8: 'mid', 4: 'frames', 6: 'frames', 9: 'frames', 21: 'frames', 22: 'frames', 25: 'frames', 12: 'frames', 20: 'frames', 24: 'frames', 7: 'top', 11: 'base', 10: 'shelves', 13: 'doorM', 14: 'doorsLR', 15: 'drawers', 16: 'drawers', 17: 'drawers', 18: 'drawers', 19: 'drawers', 23: 'back' };
const firstUse = {};
STEPS.forEach(s => s.parts.forEach(p => { const k = PART_COMP[p]; if (k && firstUse[k] === undefined) firstUse[k] = s.n; }));

let renderer, scene, camera, controls, groups = {};
let spin = true;
function init3D() {
  const el = $('three');
  renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(el.clientWidth, el.clientHeight);
  el.appendChild(renderer.domElement);
  scene = new THREE.Scene();
  scene.background = new THREE.Color(0xe9e6df);
  camera = new THREE.PerspectiveCamera(35, el.clientWidth / el.clientHeight, 10, 20000);
  camera.position.set(3200, 2200, 3400);
  controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(900, 1000, 290);
  controls.autoRotate = false; // bez automatske rotacije; model se zakreće samo prstom
  scene.add(new THREE.AmbientLight(0xffffff, 0.8));
  const dl = new THREE.DirectionalLight(0xffffff, 0.8); dl.position.set(2000, 4000, 3000); scene.add(dl);
  Object.entries(COMP).forEach(([key, boxes]) => {
    const g = new THREE.Group();
    boxes.forEach(([w, h, d, x, y, z]) => {
      const base = new THREE.Color(COLORS[key]);
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshStandardMaterial({ color: base }));
      mesh.position.set(x, y, z);
      mesh.userData.base = base.clone();
      g.add(mesh);
    });
    scene.add(g); groups[key] = g;
  });
  window.addEventListener('resize', () => {
    if (!renderer) return;
    renderer.setSize(el.clientWidth, el.clientHeight);
    camera.aspect = el.clientWidth / el.clientHeight; camera.updateProjectionMatrix();
  });
  animate();
}
function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}
function highlight3D(s) {
  if (!renderer) return;
  const current = new Set(s.parts.map(p => PART_COMP[p]).filter(Boolean));
  Object.entries(groups).forEach(([key, g]) => {
    const visible = firstUse[key] !== undefined && firstUse[key] <= s.n;
    g.visible = visible;
    g.children.forEach(m => {
      const hot = current.has(key);
      m.material.color.set(hot ? HOT : m.userData.base);
      m.material.emissive = new THREE.Color(hot ? 0x552200 : 0x000000);
    });
  });
}

// ---------- TABOVI ----------
document.querySelectorAll('nav button').forEach(b => b.onclick = () => {
  localStorage.setItem(TAB_KEY, b.dataset.tab);
  document.querySelectorAll('nav button').forEach(x => x.classList.toggle('on', x === b));
  document.querySelectorAll('section').forEach(x => x.classList.toggle('on', x.id === b.dataset.tab));
  if (b.dataset.tab === 'tab-steps') window.dispatchEvent(new Event('resize'));
  if (b.dataset.tab === 'tab-parts') renderParts();
});

function renderAll() { renderProjects(); renderSteps(); renderParts(); }

// legenda boja ispod 2D prikaza
$('legend').innerHTML = Object.keys(LEG).map(k => `<span class="leg"><i style="background:${COLORS[k]}"></i>${LEG[k]}</span>`).join('') +
  `<span class="leg"><i style="background:${HOT}"></i>Dijelovi trenutnog koraka</span>`;

// start tab (stari spremljeni tab, npr. 3D, više ne postoji -> koraci)
let startTab = localStorage.getItem(TAB_KEY) || 'tab-steps';
if (!document.getElementById(startTab)) startTab = 'tab-steps';
document.querySelectorAll('nav button').forEach(x => x.classList.toggle('on', x.dataset.tab === startTab));
document.querySelectorAll('section').forEach(x => x.classList.toggle('on', x.id === startTab));
init3D();
renderAll();
