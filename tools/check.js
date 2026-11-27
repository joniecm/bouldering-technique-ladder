// Walidacja zbudowanej strony: składnia skryptów i spójność danych.
// Uruchom po `python tools/build.py`: node tools/check.js
const fs = require('fs'), vm = require('vm'), path = require('path');

const file = path.resolve(__dirname, '..', 'dist', 'index.html');
if (!fs.existsSync(file)) { console.error('Brak dist/index.html – najpierw uruchom python tools/build.py'); process.exit(1); }
const html = fs.readFileSync(file, 'utf8');
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);

let problems = 0;
const warn = (...a) => { problems++; console.log('BŁĄD', ...a); };

scripts.forEach((s, i) => { try { new vm.Script(s, { filename: 'script' + i }); } catch (e) { warn('składnia skryptu', i, e.message); } });
if (problems) process.exit(1);

const ctx = {}; vm.createContext(ctx);
vm.runInContext(scripts[0] + '\n;this.T=T;this.M=M;this.PLAN=PLAN;this.SRC=SRC;this.LEVELS=LEVELS;', ctx);
const { T, M, PLAN, SRC, LEVELS } = ctx;

const KINDS = new Set(['i', 'k', 'o', 'b', 'l']);
const levelIds = new Set(LEVELS.map(l => l.id));
const ids = new Set();
let tips = 0, clips = 0;

for (const x of [...T, ...M]) {
  if (ids.has(x.id)) warn('powtórzony id', x.id);
  ids.add(x.id);
  if (T.includes(x) && !levelIds.has(x.lv)) warn('nieznany poziom', x.id, x.lv);
  for (const f of ['n', 'why', 'how', 'err', 'drill', 'next', 'clips']) {
    if (!x[f] || (Array.isArray(x[f]) && !x[f].length)) warn('brak pola', x.id, f);
  }
  x.clips.forEach((c, ci) => {
    clips++;
    if (!/^[\w-]{11}$/.test(c.v)) warn('dziwny identyfikator filmu', x.id, c.v);
    if (!SRC[c.v]) warn('film spoza listy źródeł', x.id, c.v);
    if (!(c.b > c.a)) warn('zły zakres fragmentu', x.id, ci, c.a, c.b);
    let last = -1;
    c.tips.forEach(p => {
      tips++;
      if (!KINDS.has(p[1])) warn('nieznany rodzaj podpowiedzi', x.id, p);
      if (p[0] < c.a - 2 || p[0] > c.b) warn('podpowiedź poza fragmentem', x.id, ci, p[0], `${c.a}–${c.b}`);
      if (p[0] <= last) warn('podpowiedzi nie rosną w czasie', x.id, ci, p[0]);
      if (!p[2] || p[2].length > 115) warn('pusta lub za długa podpowiedź', x.id, p[2]);
      last = p[0];
    });
  });
}
for (const p of PLAN) for (const id of [...p.t, ...(p.m || [])]) if (!ids.has(id)) warn('plan wskazuje nieznany id', id);
const inPlan = new Set(PLAN.flatMap(p => [...p.t, ...(p.m || [])]));
for (const id of ids) if (!inPlan.has(id)) warn('pozycji nie ma w planie', id);
const used = new Set([...T, ...M].flatMap(x => x.clips.map(c => c.v)));
for (const v of Object.keys(SRC)) if (!used.has(v)) warn('film nieużyty', v);

console.log(`techniki ${T.length}, moduły ${M.length}, fragmenty ${clips}, podpowiedzi ${tips}, filmy ${used.size}/${Object.keys(SRC).length}, problemy ${problems}`);
process.exit(problems ? 1 : 0);
