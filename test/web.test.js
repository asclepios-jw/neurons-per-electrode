// 화면이 다시 더한 기록과 담긴 결과가 원래 것과 같은지: node test/web.test.js
const assert = require('node:assert'), fs = require('node:fs'), path = require('node:path'), R = process.argv[2] || path.join(__dirname, '..');
const C = require('../core.js'), D = new Function(fs.readFileSync(R + '/data.js', 'utf8') + ';return DATA')(), ref = JSON.parse(fs.readFileSync(R + '/test/ref.json')), S = JSON.parse(fs.readFileSync(R + '/results/summary.json')), W = C.open(D);
const LAY = ['D32', 'S16', 'S8', 'S4', 'N16', 'N8', 'N4', 'C1'], SORT = ['spykingcircus2', 'tridesclous2', 'oracle'];
for (const d of ['still', 'drift']) ref.ch.forEach((c, i) => { const x = W.trace(d, ref.noise, c, ref.start, ref.start + 1000), y = ref.trace[d][i]; let e = 0, m = 0; y.forEach((v, j) => { e = Math.max(e, Math.abs(v - x[j])); m = Math.max(m, Math.abs(v)); }); assert(e < 3.5, `${d} 전극 ${c} 오차 ${e}`); console.log('통과 다시 더한 기록', d, '전극', c, '가장 큰 오차', e.toFixed(2), 'µV / 가장 큰 값', m.toFixed(0)); });
const raw = fs.readFileSync(R + '/results/raw/seed_01.jsonl', 'utf8').trim().split('\n').map(JSON.parse), units = JSON.parse(fs.readFileSync(R + '/results/raw/units_01.json')); let n = 0;
for (const r of raw.filter(r => r.job[0] === 'main')) { const [, l, nz, d, s] = r.job, w = W.run(l, nz, d, s); r.acc.forEach((a, u) => { assert.equal(w.found[u], a >= .8, r.job + ' ' + u); n++; }); assert.equal(w.extra.reduce((a, b) => a + b), r.kinds.filter(k => k !== 'found').length); for (const k of w.spikes) assert(k.t >= 0 && k.t <= W.n && (k.u >= 100 || w.found[k.u])); }
assert.equal(n, 48 * 3 * 20); console.log('통과 씨앗 1의 찾음/놓침', n, '칸이 원자료와 같음');
for (const s of SORT) for (const l of LAY) for (const nz of [5, 10, 20]) for (const d of ['still', 'drift']) { const p = D.pts[[l, nz, d, s].join('|')].map(x => [...x].filter(c => c === '1').length), g = S.grid[[s, l, nz, d].join('|')].found; assert.deepEqual(p, g.each); assert(Math.abs(C.mean(p) - g.mean) < 1e-3); }
console.log('통과 씨앗별 점이 요약과 같음');
D.pos.forEach((p, u) => p.forEach((v, i) => assert(Math.abs(v - units.pos[u][i]) < .06))); console.log('통과 뉴런 자리');
// 찾은 뉴런의 스파이크는 정답과 짝이 맞는다(정확도 80% 이상이니 6초에서도 대체로 맞아야 한다)
{ const w = W.run('D32', 5, 'still', 'tridesclous2'); let hit = 0, all = 0; for (const k of w.spikes) if (k.u < 100) { all++; if (W.truth.some(g => g.u === k.u && Math.abs(g.t - k.t) <= 5)) hit++; } assert(all > 100 && hit / all > .9); console.log('통과 찾은 스파이크와 정답의 시각', hit, '/', all); }
for (const sl of [1, 4]) { const x = C.notes(W.truth, D.sec, D.fs, sl, 22050); let m = 0; for (const v of x) m = Math.max(m, Math.abs(v)); assert(m <= C.MAX + 1e-6 && m > .25 && x.length >= D.sec * sl * 22050); }
{ const x = C.raw([1e5, -1e5, 0]); assert(Math.abs(x[0]) <= C.MAX + 1e-6 && x[2] === 0); } assert(new Set(Array.from({ length: 20 }, (_, u) => C.note(u))).size === 20 && Math.abs(C.freq(5) - 220) < 1e-9 && C.note(0) === '라2' && C.note(2) === '도♯3'); console.log('통과 소리 크기와 음 이름');
assert(C.rule([49, 51, 100, 10], 10, [false, true, false, true]) === 2 && C.CUT === 5); console.log('통과 맞혀 보기의 견줄 규칙');
assert(C.drift(20) === 15 && C.drift(60) === -15 && C.drift(0) === 0); // v2부터의 화면 자료(more.js)가 요약 파일과 같은지
{ const M = new Function(fs.readFileSync(R + '/more.js', 'utf8') + ';return MORE')(); for (const v in M) assert.deepEqual(M[v], JSON.parse(fs.readFileSync(`${R}/results/${v}/summary.json`))); console.log('통과 more.js', Object.keys(M).join()); }
console.log('모두 통과');
