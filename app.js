'use strict';
(() => {
const D = DATA, W = Core.open(D), $ = q => document.querySelector(q), el = (t, a = {}, ...k) => { const e = document.createElement(t); for (const [n, v] of Object.entries(a)) n in e ? e[n] = v : e.setAttribute(n, v); e.append(...k); return e; };
const HUE = ['#0b57c2', '#b80f2e', '#00695c'], INK = '#231a0c', GREY = '#6b6a63', ST = { lay: 'S16', noise: 10, drift: 'still', sorter: 'tridesclous2', at: 1.2, slow: 1 };
const SNAME = { spykingcircus2: 'spykingcircus2', tridesclous2: 'tridesclous2', oracle: '정답 파형을 준 경우' }, LAY = ['D32', 'S16', 'S8', 'S4', 'N16', 'N8', 'N4', 'C1'];
let G = null; // 맞혀 보기: {off: 끈 뉴런}. 결과를 볼 때까지 화면의 어디에도 답이 나오지 않게 cur()가 고른 것만 돌려준다
const real = () => W.run(ST.lay, ST.noise, ST.drift, ST.sorter), cur = () => G && !G.done ? { found: Array.from({ length: 20 }, (_, u) => !G.off.has(u)), spikes: [], extra: [0, 0, 0] } : real(), count = l => D.layouts[l].length, isIn = (s, l, u) => D.all[s].inside[l][u] === '1';

// 고르는 단추
const groups = [];
function options(box, key, list) { const o = el('div', { className: 'opts' }); for (const [v, t, label] of list) { if (v === null) { o.append(el('span', {}, t)); continue; } const b = el('button', { type: 'button' }, t); if (label) b.setAttribute('aria-label', label); b.dataset.v = v; b.onclick = () => { if (G?.done) G = null; ST[key] = v; draw(); }; groups.push([b, key, v]); o.append(b); } $(box).append(o); }
options('#lay', 'lay', [[null, '양 끝'], ['D32', '32개', '촘촘히 32개'], ['C1', '1개', '전극 1개']]);
options('#lay', 'lay', [[null, '드문드문'], ...[16, 8, 4].map(n => ['S' + n, n + '개', `드문드문 ${n}개`])]);
options('#lay', 'lay', [[null, '좁게'], ...[16, 8, 4].map(n => ['N' + n, n + '개', `좁게 ${n}개`])]);
for (const b of ['#noise', '#f1']) { if (b === '#f1') $(b).append(el('span', {}, '잡음 (µV)')); options(b, 'noise', [5, 10, 20].map(n => [n, '' + n, `잡음 ${n} 마이크로볼트`])); if (b === '#f1') $(b).append(el('span', {}, '밀림')); options(b === '#f1' ? b : '#drift', 'drift', [['still', '없음', '밀림 없음'], ['drift', '±15 µm', '밀림 있음']]); }
options('#sorter', 'sorter', Object.entries(SNAME));

// 신경 조직 그림. 골지 염색처럼 몸통과 가지를 그린다
const tree = u => { let s = u * 7919 + 13; const r = () => (s = (s * 16807) % 2147483647) / 2147483647, L = []; for (let k = 0; k < 6; k++) { let a = k === 0 ? -Math.PI / 2 + (r() - .5) * .5 : r() * Math.PI * 2, x = 0, y = 0, p = [[0, 0]]; for (let i = 0; i < (k ? 4 : 8); i++) { a += (r() - .5) * .7; x += Math.cos(a) * 5.5; y += Math.sin(a) * 5.5; p.push([x, y]); if (i > 1 && r() < .3) L.push([[x, y], [x + Math.cos(a + .8) * 7, y + Math.sin(a + .8) * 7], [x + Math.cos(a + 1) * 12, y + Math.sin(a + 1) * 12]]); } L.push(p); } return L; }, TREES = Array.from({ length: 20 }, (_, u) => tree(u));
function fit(c, h) { const w = c.clientWidth, r = Math.min(devicePixelRatio || 1, 2); if (c.width !== Math.round(w * r) || c.height !== Math.round(h * r)) { c.width = Math.round(w * r); c.height = Math.round(h * r); c.style.height = h + 'px'; } const g = c.getContext('2d'); g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, h); return [g, w]; }
const WIN = 100; // 한눈에 보는 1/1000초
let pick = 16;
const heard = () => { const L = D.layouts[ST.lay]; return L.reduce((a, c) => Math.abs(c - pick) < Math.abs(a - pick) ? c : a); };
function drawMap() {
  const H = 716, [g, w] = fit($('#map'), H), R = cur(), sw = Math.min(210, w * .4), mid = sw * .5, y = d => H - 48 - d, used = new Set(D.layouts[ST.lay]), shift = ST.drift === 'drift' ? Core.drift(D.t0 + ST.at) : 0;
  // 전극 자루
  g.fillStyle = '#231a0c'; g.globalAlpha = .82; g.beginPath(); g.roundRect(mid - 9, y(640), 18, 662, 9); g.fill(); g.globalAlpha = 1;
  for (let c = 0; c < 32; c++) { g.beginPath(); g.arc(mid, y(c * 20), used.has(c) ? 6 : 2.2, 0, 7); g.fillStyle = used.has(c) ? '#fff' : '#a08a5c'; g.fill(); }
  for (let u = 0; u < 20; u++) {
    const [px, py] = D.pos[u], X = mid + px * Math.min(2, sw / 105), Y = y(py + shift), on = R.found[u], col = HUE[u % 3];
    g.strokeStyle = on ? col : GREY; g.lineWidth = on ? 1.5 : 1; g.globalAlpha = on ? .75 : .4; g.setLineDash([]); for (const l of TREES[u]) { g.beginPath(); l.forEach(([a, b], i) => g[i ? 'lineTo' : 'moveTo'](X + a, Y + b)); g.stroke(); }
    g.globalAlpha = 1; g.beginPath(); g.arc(X, Y, 10.5, 0, 7); g.fillStyle = on ? col : '#d8c79c'; g.fill(); g.lineWidth = 1.5; if (!on) g.setLineDash([3, 2.5]); g.strokeStyle = on ? '#fff' : GREY; g.stroke(); g.setLineDash([]);
    g.fillStyle = on ? '#fff' : '#4c4b45'; g.font = '500 12px Body, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(u + 1, X, Y + .5);
    if (G?.done && on === G.off.has(u)) { g.strokeStyle = INK; g.lineWidth = 2.5; g.beginPath(); g.arc(X, Y, 15.5, 0, 7); g.stroke(); } // 틀리게 맞힌 뉴런
    if (!on) { g.strokeStyle = GREY; g.lineWidth = 1.5; g.beginPath(); g.moveTo(X - 9, Y + 9); g.lineTo(X + 9, Y - 9); g.stroke(); }
  }
  // 전극마다의 기록
  const x0 = sw + 6, tw = w - x0 - 4, from = Math.round(ST.at * D.fs), n = Math.round(WIN / 1000 * D.fs), K = .22, X = j => x0 + (j - from) / n * tw;
  g.save(); g.beginPath(); g.rect(x0, 0, tw, H); g.clip(); const tr = {}, tags = [];
  for (const c of D.layouts[ST.lay]) { const v = tr[c] = W.trace(ST.drift, ST.noise, c, from, Math.min(W.n, from + n)); g.strokeStyle = INK; g.globalAlpha = .62; g.lineWidth = .9; g.beginPath(); v.forEach((a, i) => g[i ? 'lineTo' : 'moveTo'](X(from + i), y(c * 20) - a * K)); g.stroke(); }
  g.globalAlpha = 1; const inside = s => s.t >= from - 5 && s.t < from + n + 5;
  for (const s of R.spikes) if (inside(s)) {
    if (s.u >= 100) { let c = heard(), m = 0; for (const e of D.layouts[ST.lay]) for (let i = -3; i <= 3; i++) { const v = -(tr[e][s.t - from + i] || 0); if (v > m) { m = v; c = e; } } tags.push([X(s.t), y(c * 20) - 11, '?', INK]); continue; }
    const p = W.peak[s.u], b = W.best(s.u, ST.lay); g.strokeStyle = HUE[s.u % 3]; g.lineWidth = 2.2;
    for (const c of D.layouts[ST.lay]) if (p[c] > Math.max(p[b] * .3, ST.noise * 1.5)) { g.beginPath(); let k = 0; for (let j = s.t - 6; j < s.t + 11; j++) { const v = tr[c][j - from]; if (v !== undefined) g[k++ ? 'lineTo' : 'moveTo'](X(j), y(c * 20) - v * K); } g.stroke(); }
    tags.push([X(s.t), y(b * 20) + p[b] * K + 9, s.u + 1, HUE[s.u % 3]]);
  }
  if (!G || G.done) for (const s of W.truth) if (inside(s) && !R.found[s.u]) { const b = W.best(s.u, ST.lay), Y = y(b * 20) + Math.min(W.peak[s.u][b] * K, 36) + 8; g.strokeStyle = GREY; g.setLineDash([2, 2]); g.lineWidth = 1.5; g.beginPath(); g.arc(X(s.t), Y, 8, 0, 7); g.fillStyle = '#ecbf5e'; g.fill(); g.stroke(); g.setLineDash([]); g.fillStyle = '#4c4b45'; g.font = '500 11px Body, sans-serif'; g.fillText(s.u + 1, X(s.t), Y + .5); }
  g.font = '500 12px Body, sans-serif'; const put = []; for (let [a, b, t, c] of tags) { while (put.some(p => Math.abs(p[0] - a) < 15 && Math.abs(p[1] - b) < 12)) a += 15; put.push([a, b]); const q = g.measureText(t).width + 8; g.fillStyle = t === '?' ? '#ecbf5e' : c; g.beginPath(); g.roundRect(a - q / 2, b - 8, q, 16, 4); g.fill(); g.fillStyle = t === '?' ? INK : '#fff'; g.fillText(t, a, b + 1); }
  g.restore();
  // 듣는 전극, 눈금
  g.fillStyle = INK; g.textAlign = 'left'; g.font = '400 13px Body, sans-serif'; const hy = y(heard() * 20); g.beginPath(); g.moveTo(x0 - 2, hy); g.lineTo(x0 - 11, hy - 6); g.lineTo(x0 - 11, hy + 6); g.fill();
  g.strokeStyle = INK; g.lineWidth = 1.5; g.beginPath(); g.moveTo(w - 14, H - 14 - 100 * K); g.lineTo(w - 14, H - 14); g.lineTo(w - 14 - 10 / WIN * tw, H - 14); g.stroke(); g.textAlign = 'right'; g.fillText('세로 100 µV, 가로 10 ms', w - 22 - 10 / WIN * tw, H - 14); g.textAlign = 'left';
  g.beginPath(); g.moveTo(6, y(0)); g.lineTo(6, y(100)); g.stroke(); g.fillText('100 µm', 0, y(0) + 16);
  $('#map').setAttribute('aria-label', G && !G.done ? '맞혀 보는 중입니다. 위의 번호 단추로 뉴런을 끄고 켭니다.' : `전극 ${count(ST.lay)}개와 뉴런 20개의 자리. 찾은 뉴런 ${R.found.flatMap((f, u) => f ? [u + 1] : []).join(', ') || '없음'}. 놓친 뉴런 ${R.found.flatMap((f, u) => f ? [] : [u + 1]).join(', ') || '없음'}.`);
}
function drawRaster() {
  const [g, w] = fit($('#raster'), 20 * 15 + 22), R = cur(), x0 = 74, X = t => x0 + t / W.n * (w - x0 - 2); g.font = '400 12px Body, sans-serif'; g.textBaseline = 'middle';
  for (let u = 0; u < 20; u++) { const y = (19 - u) * 15 + 8, on = R.found[u]; g.fillStyle = on ? INK : '#4c4b45'; g.fillText(u + 1, 0, y); g.fillText(Core.note(u), 20, y); if (!on) g.fillText('×', 58, y); g.lineWidth = 1.2; g.strokeStyle = on ? INK : GREY; g.beginPath(); for (const s of W.truth) if (s.u === u) { g.moveTo(X(s.t), y - 6); g.lineTo(X(s.t), y - 1); } g.stroke(); if (on) { g.strokeStyle = HUE[u % 3]; g.beginPath(); for (const s of R.spikes) if (s.u === u) { g.moveTo(X(s.t), y); g.lineTo(X(s.t), y + 5); } g.stroke(); } }
  g.fillStyle = INK; for (let s = 0; s <= 6; s += 2) { g.textAlign = s === 6 ? 'right' : s ? 'center' : 'left'; g.fillText(s + '초', X(s * D.fs), 314); } g.textAlign = 'left';
  g.fillStyle = '#231a0c30'; g.fillRect(X(ST.at * D.fs), 0, Math.max(3, X(WIN / 1000 * D.fs) - x0), 302);
  $('#raster').setAttribute('aria-label', '뉴런 20개의 6초 동안 스파이크. 실제 스파이크와 분류기가 찾은 스파이크를 위아래로 견준 그림');
}

// 소리. 누른 뒤에만 켠다
let ctx, src = null, t0 = 0, kind = null, raf = 0;
const KIND = { raw: '섞인 소리', sorted: '나뉜 소리', truth: '정답 소리' };
function stop() { if (src) { src.onended = null; try { src.stop(); } catch {} src = null; } kind = null; cancelAnimationFrame(raf); marks(); }
function start(k) {
  const keep = src ? place() : 0; stop(); ctx ||= new (window.AudioContext || window.webkitAudioContext)(); ctx.resume(); const rate = 22050; let x, r = rate;
  if (k === 'raw') { x = Core.raw(W.trace(ST.drift, ST.noise, heard())); r = D.fs; } else x = Core.notes(k === 'truth' ? W.truth : cur().spikes, D.sec, D.fs, ST.slow, rate);
  const b = ctx.createBuffer(1, x.length, r); b.copyToChannel(x, 0); src = ctx.createBufferSource(); src.buffer = b; if (k === 'raw') src.playbackRate.value = 1 / ST.slow;
  const gain = ctx.createGain(); gain.gain.value = .8; src.connect(gain).connect(ctx.destination); const off = keep < D.sec - .05 ? keep : 0; src.start(0, k === 'raw' ? off : off * ST.slow); t0 = ctx.currentTime - off * ST.slow; kind = k; src.onended = stop; marks(); tick();
  window.__sound = { kind: k, peak: x.reduce((m, v) => Math.max(m, Math.abs(v)), 0), length: x.length / r };
}
const place = () => ctx ? Math.min(D.sec, (ctx.currentTime - t0) / ST.slow) : 0;
function tick() { const p = place(); if (p >= D.sec) { stop(); return; } const page = Math.floor(p / (WIN / 1000)) * (WIN / 1000), at = Math.min(5.9, matchMedia('(prefers-reduced-motion: reduce)').matches ? Math.floor(p) : page); if (at !== ST.at) { ST.at = at; view(); } raf = requestAnimationFrame(tick); }
const PB = {}; for (const [k, t] of Object.entries(KIND)) { PB[k] = el('button', { type: 'button', onclick: () => kind === k ? stop() : start(k) }, t); $('#play').append(PB[k]); }
const SB = {}; for (const [v, t] of [[1, '실제 속도'], [4, '4배 느리게']]) { SB[v] = el('button', { type: 'button', onclick: () => { const k = kind; stop(); ST.slow = v; marks(); if (k) start(k); } }, t); $('#slow').append(SB[v]); }
function marks() {
  for (const k in PB) { PB[k].setAttribute('aria-pressed', kind === k); PB[k].textContent = kind === k ? KIND[k] + ' 멈추기' : KIND[k]; } for (const v in SB) SB[v].setAttribute('aria-pressed', ST.slow == v);
  const n = cur().found.filter(Boolean).length; $('#now').textContent = kind === 'raw' ? `그림의 화살표가 가리키는 전극(아래에서 ${heard() + 1}번째)에 잡힌 그대로입니다.` : kind === 'sorted' ? (n ? `찾은 뉴런 ${n}개만 소리가 납니다. 놓친 뉴런은 조용합니다.` : '찾은 뉴런이 없어 아무 소리도 나지 않습니다.') : kind === 'truth' ? '뉴런 20개의 실제 스파이크를 모두 울립니다.' : `섞인 소리는 아래에서 ${heard() + 1}번째 전극의 것입니다. 그림의 전극을 누르거나 위아래 방향키로 바꿉니다.`;
}
const spot = u => { const w = $('#map').clientWidth, sw = Math.min(210, w * .4), [px, py] = D.pos[u]; return [sw * .5 + px * Math.min(2, sw / 105), 716 - 48 - py - (ST.drift === 'drift' ? Core.drift(D.t0 + ST.at) : 0), sw]; };
$('#map').onclick = e => { const r = $('#map').getBoundingClientRect(); if (G && !G.done) { const x = e.clientX - r.left, y = e.clientY - r.top, d = Array.from({ length: 20 }, (_, u) => Math.hypot(spot(u)[0] - x, spot(u)[1] - y)), u = d.indexOf(Math.min(...d)); if (d[u] < 24) { flip(u); return; } } const c = (r.height - 48 - (e.clientY - r.top)) / 20; pick = Math.max(0, Math.min(31, Math.round(c))); if (kind === 'raw') start('raw'); drawMap(); marks(); };
$('#map').onkeydown = e => { const d = { ArrowUp: 1, ArrowDown: -1 }[e.key]; if (!d || G && !G.done) return; e.preventDefault(); const L = [...D.layouts[ST.lay]].sort((a, b) => a - b), i = Math.max(0, Math.min(L.length - 1, L.indexOf(heard()) + d)); pick = L[i]; if (kind === 'raw') start('raw'); drawMap(); marks(); };
const slider = $('#when input'); slider.oninput = () => { if (kind) stop(); ST.at = slider.value / 1000; view(); };
function view() { slider.value = ST.at * 1000; $('#when output').textContent = `${ST.at.toFixed(2)}~${(ST.at + .1).toFixed(2)}초`; drawMap(); drawRaster(); }

// 그래프
const NS = 'http://www.w3.org/2000/svg', sv = (t, a = {}, ...k) => { const e = document.createElementNS(NS, t); for (const n in a) e.setAttribute(n, a[n]); e.append(...k); return e; }, tip = $('#tip');
function hint(e, text) { e.setAttribute('tabindex', '0'); e.setAttribute('role', 'img'); e.setAttribute('aria-label', text.replace(/\n/g, ', ')); const show = (x, y) => { tip.textContent = text; tip.hidden = false; const r = tip.getBoundingClientRect(); tip.style.left = Math.max(8, Math.min(innerWidth - r.width - 8, x + 14)) + 'px'; tip.style.top = Math.max(8, y - r.height - 12) + 'px'; }; e.onpointermove = v => show(v.clientX, v.clientY); e.onpointerleave = e.onblur = () => tip.hidden = true; e.onfocus = () => { const r = e.getBoundingClientRect(); show(r.x + r.width / 2, r.y); }; }
const dot = (x, y, c) => sv('circle', { cx: x, cy: y, r: 5, fill: c, stroke: '#f8f8f5', 'stroke-width': 2 }), sq = (x, y, c) => sv('rect', { x: x - 5, y: y - 5, width: 10, height: 10, fill: c, stroke: '#f8f8f5', 'stroke-width': 2 }), cross = (x, y, c, r = 4) => sv('path', { d: `M${x - r} ${y - r}L${x + r} ${y + r}M${x - r} ${y + r}L${x + r} ${y - r}`, stroke: c, 'stroke-width': 1.6, fill: 'none' });
const fig = (t, s, g) => el('figure', {}, el('figcaption', {}, t, el('small', {}, s)), g), legend = (...k) => el('div', { className: 'legend' }, ...k.map(([m, t]) => el('span', {}, sv('svg', { viewBox: '0 0 18 14' }, m), t)));
const per = (l, s, n = ST.noise, d = ST.drift) => D.pts[[l, n, d, s].join('|')].map(x => [...x].filter(c => c === '1').length), f1 = v => v.toFixed(1), table = (h, rows) => el('table', {}, el('thead', {}, el('tr', {}, ...h.map(x => el('th', {}, x)))), el('tbody', {}, ...rows.map(r => el('tr', {}, ...r.map((x, i) => el(i ? 'td' : 'th', {}, '' + x))))));
const SPARSE = ['D32', 'S16', 'S8', 'S4', 'C1'], NARROW = ['D32', 'N16', 'N8', 'N4', 'C1'], cond = () => `잡음 ${ST.noise} µV, 밀림 ${ST.drift === 'drift' ? '있음' : '없음'}`;
function chart1() {
  const box = $('#c1'); box.replaceChildren(legend([dot(9, 7, HUE[0]), '드문드문 (범위 그대로)'], [sq(9, 7, HUE[1]), '좁게 (간격 그대로)'], [sv('circle', { cx: 9, cy: 7, r: 2.5, fill: GREY }), '씨앗 하나의 결과']));
  for (const s in SNAME) { const X = i => 48 + i * 66, Y = v => 236 - v * 10.6, g = sv('svg', { viewBox: '0 0 340 290' });
    for (const v of [0, 5, 10, 15, 20]) g.append(sv('path', { d: `M30 ${Y(v)}H336`, stroke: '#d9d8d0' }), Object.assign(sv('text', { x: 24, y: Y(v) + 5, 'text-anchor': 'end' }), { textContent: v }));
    SPARSE.forEach((l, i) => g.append(Object.assign(sv('text', { x: X(i), y: 258, 'text-anchor': 'middle' }), { textContent: count(l) }))); g.append(Object.assign(sv('text', { x: 180, y: 282, 'text-anchor': 'middle' }), { textContent: '전극 수(개)' }));
    [[SPARSE, HUE[0], dot, -1], [NARROW, HUE[1], sq, 1]].forEach(([L, c, mark, side]) => { const m = L.map(l => Core.mean(per(l, s))); L.forEach((l, i) => { if (side > 0 && (i === 0 || i === 4)) return; per(l, s).forEach((v, k) => g.append(sv('circle', { cx: X(i) + side * (9 + (k % 4) * 4), cy: Y(v), r: 2.4, fill: c, opacity: .45 }))); }); g.append(sv('path', { d: 'M' + m.map((v, i) => `${X(i)} ${Y(v)}`).join('L'), fill: 'none', stroke: c, 'stroke-width': 2, 'stroke-dasharray': side > 0 ? '7 4' : 'none' })); L.forEach((l, i) => { if (side > 0 && (i === 0 || i === 4)) return; const e = sv('g', {}, sv('circle', { cx: X(i), cy: Y(m[i]), r: 13, fill: 'transparent' }), mark(X(i), Y(m[i]), c)); hint(e, `${side < 0 ? (i && i < 4 ? '드문드문 ' : '') : '좁게 '}${count(l)}개: 평균 ${f1(m[i])}개\n씨앗별 ${per(l, s).join(', ')}\n정답과 안 맞는 묶음 평균 ${f1(D.sum.extra[[s, l, ST.noise, ST.drift].join('|')])}개`); g.append(e); }); });
    box.append(fig(SNAME[s], `찾은 뉴런 수, 20개 중. ${cond()}`, g)); }
  $('#t1').replaceChildren(table(['전극 배치', ...Object.values(SNAME)], LAY.map(l => [T.lay[l], ...Object.keys(SNAME).map(s => `${f1(Core.mean(per(l, s)))} (${Math.min(...per(l, s))}~${Math.max(...per(l, s))}), 안 맞는 묶음 ${f1(D.sum.extra[[s, l, ST.noise, ST.drift].join('|')])}`)])), el('p', { className: 'small' }, `${cond()}. 씨앗 8개의 평균(가장 작은 값~가장 큰 값)입니다.`));
}
function chart2() {
  const box = $('#c2'), lx = v => 44 + (Math.log2(Math.max(1, Math.min(64, v)))) / 6 * 286, ly = v => 240 - (Math.log2(Math.max(.25, Math.min(32, v))) + 2) / 7 * 226; box.replaceChildren(legend([dot(9, 7, HUE[0]), '찾음'], [cross(9, 7, GREY), '놓침']));
  for (const s in SNAME) { const g = sv('svg', { viewBox: '0 0 340 290' }), hit = [], miss = []; let n = 0, m = 0;
    for (const v of [.25, 1, 4, 16]) g.append(sv('path', { d: `M44 ${ly(v)}H330`, stroke: '#d9d8d0' }), Object.assign(sv('text', { x: 38, y: ly(v) + 5, 'text-anchor': 'end' }), { textContent: v })); for (const v of [1, 2, 4, 8, 16, 32]) g.append(Object.assign(sv('text', { x: lx(v), y: 260, 'text-anchor': 'middle' }), { textContent: v }));
    g.append(Object.assign(sv('text', { x: 188, y: 284, 'text-anchor': 'middle' }), { textContent: '신호 대 잡음비' }));
    D.all.forEach((a, k) => { const p = D.pts[[ST.lay, ST.noise, ST.drift, s].join('|')][k]; for (let u = 0; u < 20; u++) if (isIn(k, ST.lay, u)) { const on = p[u] === '1', r = a.snr[ST.lay][u] / ST.noise, x = lx(r), y = ly(a.rate[u]), e = sv('g', {}, on ? sv('circle', { cx: x, cy: y, r: 4.5, fill: HUE[0], stroke: '#f8f8f5', 'stroke-width': 1 }) : cross(x, y, GREY), sv('circle', { cx: x, cy: y, r: 9, fill: 'transparent' })); hint(e, `씨앗 ${k + 1}의 뉴런 ${u + 1}: ${on ? '찾음' : '놓침'}\n신호 대 잡음비 ${f1(r)}, 1초에 ${f1(a.rate[u])}번`); e.removeAttribute('tabindex'); (on ? hit : miss).push(e); n++; m += !on; } });
    g.append(...miss, ...hit); box.append(fig(SNAME[s], `세로는 1초 스파이크 수. ${n}개 중 ${m}개 놓침`, g)); }
  $('#say2cond')?.remove(); box.before(el('p', { id: 'say2cond', className: 'small' }, `지금 고른 조건(${T.lay[ST.lay]}, ${cond()})에서 전극 범위 안에 있는 뉴런을 씨앗 8개 모두 찍었습니다.`));
}
function chart3() {
  const box = $('#c3'), NM = { rate: '스파이크를 1/4로', amp: '파형 크기를 절반으로', near: '이웃 절반을 없앰' }, rows = []; box.append(legend([sv('circle', { cx: 9, cy: 7, r: 5, fill: '#f8f8f5', stroke: INK, 'stroke-width': 2 }), '바꾸기 전'], [dot(9, 7, HUE[1]), '바꾼 뒤'], [sv('circle', { cx: 9, cy: 7, r: 2.5, fill: GREY }), '씨앗 하나(바꾼 뒤)']));
  for (const s in SNAME) { const g = sv('svg', { viewBox: '0 0 340 230' }), X = v => 14 + v * 31; for (const v of [0, 2, 4, 6, 8, 10]) g.append(sv('path', { d: `M${X(v)} 0V196`, stroke: '#d9d8d0' }), Object.assign(sv('text', { x: X(v), y: 216, 'text-anchor': 'middle' }), { textContent: v }));
    Object.keys(NM).forEach((k, i) => { const r = D.sum.do[s + '|' + k], q = k === 'near' ? 'other' : 'treated', a = r[q + '_before'], b = r[q + '_after'], A = Core.mean(a), B = Core.mean(b), y = 40 + i * 64; g.append(Object.assign(sv('text', { x: 14, y: y - 20 }), { textContent: NM[k] })); b.forEach((v, j) => g.append(sv('circle', { cx: X(v), cy: y + 11 + (j % 4) * 3.5, r: 2.2, fill: GREY, opacity: .7 }))); const e = sv('g', {}, sv('path', { d: `M${X(A)} ${y}H${X(B)}`, stroke: INK, 'stroke-width': 2 }), sv('circle', { cx: X(A), cy: y, r: 5, fill: '#f8f8f5', stroke: INK, 'stroke-width': 2 }), dot(X(B), y, HUE[1]), sv('rect', { x: 0, y: y - 14, width: 340, height: 40, fill: 'transparent' })); hint(e, `${NM[k]}: 평균 ${f1(A)} → ${f1(B)}개\n씨앗별 ${a.map((v, j) => v + '→' + b[j]).join(', ')}`); g.append(e); const dd = r.diff; rows.push([NM[k], SNAME[s], `${f1(A)} → ${f1(B)}`, `${dd.mean.toFixed(1)} (${dd.lo.toFixed(1)}~${dd.hi.toFixed(1)})`, dd.each.map(v => (v > 0 ? '+' : '') + v).join(', ')]); });
    box.append(fig(SNAME[s], '뉴런 10개 중 찾은 수', g)); }
  $('#t3').append(table(['바꾼 것', '방법', '전 → 뒤', '차이 (95% 구간)', '씨앗별 차이'], rows.sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0)));
}
// v2부터의 결과: 줄마다 조건 몇 개를 나란히 찍는다. list = [[표식, 이름, 칸 앞머리]...], rows = [[칸 뒷머리, 줄 이름]...]
const oring = (x, y) => sv('circle', { cx: x, cy: y, r: 5, fill: '#f8f8f5', stroke: INK, 'stroke-width': 2 }), tri = (x, y, c) => sv('path', { d: `M${x} ${y - 6}L${x + 6} ${y + 5}H${x - 6}Z`, fill: c, stroke: '#f8f8f5', 'stroke-width': 1.5 });
const MARK = { ring: oring, blue: (x, y) => dot(x, y, HUE[0]), red: (x, y) => sq(x, y, HUE[1]), green: (x, y) => tri(x, y, HUE[2]) };
function lanes(box, tbl, cells, list, panels, max = 20, sub = '찾은 뉴런 수, 20개 중', key = 'found', again) {
  const at = (h, r, k) => cells[[h, r, k].join('|')], out = []; if (again) list = again; else $(box).append(legend(...list.map(([m, t]) => [MARK[m](9, 7), t]), [sv('circle', { cx: 9, cy: 7, r: 2.5, fill: GREY }), '씨앗 하나의 결과']));
  for (const [k, title, rows] of panels) { const step = 22 + list.length * 17, H = rows.length * step, X = v => 14 + v * 312 / max, g = sv('svg', { viewBox: `0 0 340 ${H + 30}` });
    for (let v = 0; v <= max; v += max > 10 ? 5 : 2) g.append(sv('path', { d: `M${X(v)} 0V${H}`, stroke: '#d9d8d0' }), Object.assign(sv('text', { x: X(v), y: H + 20, 'text-anchor': 'middle' }), { textContent: v }));
    rows.forEach(([r, name], i) => { g.append(Object.assign(sv('text', { x: 14, y: i * step + 15, class: 'halo' }), { textContent: name })); list.forEach(([m, t, h], j) => { const c = at(h, r, k); if (!c) return; const y = i * step + 31 + j * 17, v = Core.mean(c[key]); c[key].forEach(q => g.append(sv('circle', { cx: X(q), cy: y, r: 2.4, fill: GREY, opacity: .55 }))); const e = sv('g', {}, sv('rect', { x: 0, y: y - 8, width: 340, height: 17, fill: 'transparent' }), MARK[m](X(v), y)); hint(e, `${title}, ${name}\n${t}: 평균 ${f1(v)}개\n씨앗별 ${c[key].join(', ')}\n정답과 안 맞는 묶음 평균 ${f1(Core.mean(c.extra))}개`); g.append(e); out.push([title, name, t, f1(v), c[key].join(', '), f1(Core.mean(c.extra))]); }); });
    $(box).append(fig(title, sub, g)); }
  $(tbl).append(table(tbl === '#t9' ? ['무엇', '조건', '방법', '찾은 수', '씨앗별', '안 맞는 묶음'] : ['방법', '전극', '조건', '찾은 수', '씨앗별', '안 맞는 묶음'], out));
}
const BY = Object.entries(SNAME), rowsOf = (...l) => l.map(x => [x, T.lay[x]]);
function more() {
  lanes('#c6', '#t6', MORE.v2.cells, [['ring', '잡음 10 µV만', 'v1'], ['blue', '같은 세기의 고른 잡음을 더함', 'gauss'], ['red', '웅성거림을 더함', 'hum']], BY.map(([k, t]) => [k, t, rowsOf('D32', 'S16', 'S8', 'N8')]));
  lanes('#c7', '#t7', MORE.v3.cells, [['ring', '크기 그대로', 'same'], ['blue', '고르게 작아짐', 'flat'], ['red', '이어 쏠수록 작아짐', 'shrink']], BY.map(([k, t]) => [k, t, rowsOf('D32', 'S16', 'S8')]), 10, '이어 쏘는 뉴런 10개 중 찾은 수', 'burst');
  // 밀림: 줄 = 밀림의 모양, 표식 = 보정을 껐나 켰나
  const V = {}, SH = [['still', '밀림 없음'], ['small', '±5 µm로 천천히'], ['wave', '±15 µm로 천천히'], ['tilt', '위로 갈수록 많이, ±15 µm까지'], ['jump', '한 번에 30 µm']]; for (const [k, c] of Object.entries(MORE.v4.cells)) { const [h, l, s] = k.split('|'), on = h.endsWith('+motion'); V[[on ? 'on' : 'off', h.replace('+motion', ''), s + l].join('|')] = c; }
  lanes('#c8', '#t8', V, [['ring', '기본 설정 (보정 끔)', 'off'], ['red', '밀림 보정을 켬', 'on']], [['tridesclous2D32', 'tridesclous2, 촘촘히 32개', SH], ['tridesclous2S16', 'tridesclous2, 드문드문 16개', SH], ['spykingcircus2D32', 'spykingcircus2, 촘촘히 32개', SH]]);
  // 놓는 모양: 줄 = 모양, 표식 = 전극 수
  const Y = {}, GN = [['line', '1줄'], ['pair', '2줄 나란히'], ['zig', '엇갈림'], ['tet', '넷씩 묶음']]; for (const [k, c] of Object.entries(MORE.v6.cells)) { const [a, n, s] = k.split('|'); Y[[n, a, s].join('|')] = c; }
  $('#c10').append(el('div', { className: 'shapes' }, ...GN.map(([a, t]) => { const p = MORE.v6.geo[a + '32'], q = MORE.v6.geo[a + '16'], draw1 = (P, y, c) => P.map(([x, z]) => sv('circle', { cx: 10 + z / 2, cy: y + x / 2, r: 3.6, fill: c })); return el('figure', {}, el('figcaption', {}, t), sv('svg', { viewBox: '-8 0 346 62', role: 'img', 'aria-label': `${t}. 위는 32개, 아래는 16개` }, sv('path', { d: 'M4 16H326M4 46H326', stroke: '#d9d8d0', 'stroke-width': 22, 'stroke-linecap': 'round' }), ...draw1(p, 16, INK), ...draw1(q, 46, HUE[0]))); })));
  lanes('#c10', '#t10', Y, [['ring', '32개', '32'], ['blue', '16개', '16'], ['red', '32개, 밀리는 기록에서 보정을 켬', 'drift']], BY.map(([k, t]) => [k, t, GN]));
  // 정답 없이 쓰는 지표
  { const M = MORE.v7, box = $('#c11'), X = v => 14 + v * 312, frame = (rows, h, ticks) => { const g = sv('svg', { viewBox: `0 0 340 ${rows * h + 30}` }); for (const [v, t] of ticks) g.append(sv('path', { d: `M${X(v)} 0V${rows * h}`, stroke: '#d9d8d0' }), Object.assign(sv('text', { x: X(v), y: rows * h + 20, 'text-anchor': 'middle' }), { textContent: t })); return g; }, name = (g, y, t) => g.append(Object.assign(sv('text', { x: 14, y, class: 'halo' }), { textContent: t })), PC = [[0, '0'], [.25, '25'], [.5, '50'], [.75, '75'], [1, '100%']], pc = v => Math.round(v * 100) + '%';
    const D7 = Object.entries(M.default).slice(1, 6), a = frame(D7.length, 44, PC); D7.forEach(([n, v], i) => { const y = i * 44 + 31, e = sv('g', {}, sv('path', { d: `M${X(v.base)} ${y}H${X(v.precision)}`, stroke: INK, 'stroke-width': 2 }), oring(X(v.base), y), sq(X(v.precision), y, HUE[1]), sv('rect', { x: 0, y: y - 15, width: 340, height: 30, fill: 'transparent' })); name(a, y - 14, n); hint(e, `${n}\n거르기 전: 묶음 ${v.n}개 중 좋은 것 ${pc(v.base)}\n거른 뒤: ${v.passed}개 중 ${pc(v.precision)}\n좋은 묶음 중 통과 ${pc(v.recall)}`); a.append(e); });
    const W7 = Object.entries(M.whys), b = frame(W7.length, 44, PC), WN = { '좋음': '좋은 묶음', '섞임': '다른 뉴런이 섞임', '놓침': '스파이크를 많이 놓침', '둘 다': '섞이고 놓침' }; W7.forEach(([n, v], i) => { const y = i * 44 + 22, r = v.passed / v.n, e = sv('g', {}, sv('rect', { x: X(0), y, width: r * 312, height: 13, fill: i ? HUE[1] : HUE[0] }), Object.assign(sv('text', { x: X(r) + (r > .8 ? -6 : 6), y: y + 11, 'text-anchor': r > .8 ? 'end' : 'start', class: r > .8 ? 'inv' : '' }), { textContent: pc(r) }), sv('rect', { x: 0, y: y - 18, width: 340, height: 36, fill: 'transparent' })); name(b, y - 5, WN[n]); hint(e, `${WN[n]}: ${v.n}개 중 ${v.passed}개 통과`); b.append(e); });
    const O = Object.values(M.one).filter(o => o.n === M.n).sort((p, q) => q.auc - p.auc), AX = v => (v - .4) / .6, c = frame(O.length, 36, [.5, .6, .7, .8, .9, 1].map(v => [AX(v), '' + v])); O.forEach((o, i) => { const y = i * 36 + 26, e = sv('g', {}, sv('path', { d: `M${X(AX(Math.max(.4, o.lo)))} ${y}H${X(AX(o.hi))}`, stroke: INK, 'stroke-width': 2 }), dot(X(AX(o.auc)), y, HUE[0]), sv('rect', { x: 0, y: y - 14, width: 340, height: 28, fill: 'transparent' })); name(c, y - 10, o.name); hint(e, `${o.name}: AUC ${o.auc.toFixed(2)} (95% 구간 ${o.lo.toFixed(2)}~${o.hi.toFixed(2)})`); c.append(e); });
    box.append(legend([oring(9, 7), '거르기 전'], [sq(9, 7, HUE[1]), '흔한 문턱으로 거른 뒤']), fig('좋은 묶음의 비율', '조건마다, 두 분류기와 세 배치를 모아', a), fig('문턱을 통과한 비율', '묶음의 실제 상태마다', b), fig('지표 하나로 가려내는 힘', 'AUC. 0.5는 동전 던지기, 1은 완벽', c));
    $('#t11').append(table(['조건', '묶음', '좋은 비율', '통과', '통과한 것 중 좋은 비율', '좋은 것 중 통과'], Object.entries(M.default).map(([n, v]) => [n, v.n, pc(v.base), v.passed, pc(v.precision), pc(v.recall)])), table(['지표', '계산된 묶음', 'AUC (95% 구간)'], Object.values(M.one).sort((p, q) => q.auc - p.auc).map(o => [o.name, o.n, `${o.auc.toFixed(2)} (${o.lo.toFixed(2)}~${o.hi.toFixed(2)})`]))); }
  { const sg = (v, k = 1) => (v > 0 ? '+' : '') + v.toFixed(k); $('#t12').append(table(['비교 (양수면 예측한 쪽)', '분류기', '처음 씨앗', '새 씨앗 (95% 구간)', '판정'], MORE.v10.tests.map(t => { if (t.no === 9) { const h = o => ['0.5', '0.1'].map(a => `${a}일 때 ${Math.round(o[a].good * 100)}% / ${Math.round(o[a].mixed * 100)}%`).join(', '); return ['불응기 위반 문턱을 통과한 좋은 묶음 / 섞인 묶음', t.who, h(t.old), h(t.isi), t.verdict]; } const k = t.no === 10 ? 2 : 1, d = t.diff; return [t.what, t.who, sg(t.old, k), `${sg(d.mean, k)} (${sg(d.lo, k)}~${sg(d.hi, k)})`, t.verdict]; }))); }
  // 세 분류기: 줄 = 조건, 표식 = 분류기
  const U = {}; for (const [k, c] of Object.entries(MORE.v5.cells)) { const [h, l, s] = k.split('|'); U[[s, h + l, 'x'].join('|')] = c; U[[s, h + l, 'b'].join('|')] = { ...c, found: c.burst }; } const three = [['ring', 'spykingcircus2', 'spykingcircus2'], ['blue', 'tridesclous2', 'tridesclous2'], ['red', 'mountainsort5', 'mountainsort5']];
  lanes('#c9', '#t9', U, three, [['x', '전극을 줄이면', rowsOf('D32', 'S16', 'S8', 'N16', 'N8').map(([l, t]) => ['v1' + l, t])], ['x', '드문드문 16개에서 웅성거림과 밀림', [['v1S16', '잡음 10 µV만'], ['gaussS16', '고른 잡음을 더함'], ['humS16', '웅성거림을 더함'], ['waveS16', '±15 µm로 밀림']]]]);
  lanes('#c9', '#t9', U, null, [['b', '드문드문 16개에서 이어 쏘는 뉴런', [['sameS16', '크기 그대로'], ['flatS16', '고르게 작아짐'], ['shrinkS16', '이어 쏠수록 작아짐']]]], 10, '이어 쏘는 뉴런 10개 중 찾은 수', 'found', three);
}
function strip(box) { let s = box.querySelector(':scope > .strip'); if (!s) box.append(s = el('div', { className: 'strip', role: 'group' })); s.setAttribute('aria-label', '그래프. 좁은 화면에서는 옆으로 넘깁니다'); s.append(...box.querySelectorAll(':scope > figure')); }
function fixed() {
  for (const k of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 0]) $('#say' + k).innerHTML = T['say' + k]; chart3(); more(); document.querySelectorAll('.charts').forEach(strip);
  $('#t4').append(table(['바꾼 설정', '분류기', '전극, 잡음, 밀림', '찾은 뉴런 (전 → 뒤)', '차이 (95% 구간)', '안 맞는 묶음 (전 → 뒤)'], Object.entries(D.sum.settings).map(([k, v]) => { const [s, q, l, n, d] = k.split('|'); return [T.set[q], s, `${T.lay[l]}, ${n} µV, ${d === 'drift' ? '밀림' : '없음'}`, `${f1(Core.mean(v.before))} → ${f1(Core.mean(v.after))}`, `${v.diff.mean.toFixed(1)} (${v.diff.lo.toFixed(1)}~${v.diff.hi.toFixed(1)})`, `${f1(Core.mean(v.extra_before))} → ${f1(Core.mean(v.extra_after))}`]; })));
}
// 먼저 맞혀 보기
const SEEN = new Set([['S16', 10, 'still', 'tridesclous2'].join('|')]), key = () => [ST.lay, ST.noise, ST.drift, ST.sorter].join('|');
function flip(u) { G.off.has(u) ? G.off.delete(u) : G.off.add(u); guess(); view(); }
function another() { const L = []; for (const l of ['S16', 'S8', 'S4', 'N16', 'N8']) for (const n of [5, 10, 20]) for (const d of ['still', 'drift']) for (const s of ['spykingcircus2', 'tridesclous2']) if (!SEEN.has([l, n, d, s].join('|'))) L.push([l, n, d, s]); const still = L.filter(x => x[2] === 'still'), P = SEEN.size < 4 && still.length ? still : L, [l, n, d, s] = P[Math.floor(Math.random() * P.length)]; Object.assign(ST, { lay: l, noise: n, drift: d, sorter: s }); G = { off: new Set() }; if (kind) stop(); draw(); $('#guess').scrollIntoView({ block: 'nearest' }); $('#guess button').focus({ preventScroll: true }); }
function guess() {
  const box = $('#guess'), at = document.activeElement?.dataset?.u; $('#count').hidden = $('#extra').hidden = !!G && !G.done; for (const k of ['sorted']) PB[k].disabled = !!G && !G.done;
  if (!G) { box.replaceChildren(el('button', { type: 'button', onclick: another }, '먼저 맞혀 보기')); return; }
  const out = el('button', { type: 'button', onclick: () => { G = null; draw(); $('#guess button').focus(); } }, '그만하기');
  if (!G.done) { box.replaceChildren(el('p', {}, el('b', {}, '놓칠 것 같은 뉴런을 눌러 끄세요.'), ` ${T.lay[ST.lay]}, 잡음 ${ST.noise} µV, 밀림 ${ST.drift === 'drift' ? '있음' : '없음'}, ${SNAME[ST.sorter]}입니다. 그림의 뉴런을 눌러도 됩니다.`), el('div', { className: 'nums' }, ...Array.from({ length: 20 }, (_, u) => { const b = el('button', { type: 'button', onclick: () => flip(u) }, u + 1); b.dataset.u = u; b.setAttribute('aria-pressed', G.off.has(u)); b.setAttribute('aria-label', `뉴런 ${u + 1} ${G.off.has(u) ? '놓칠 것' : '찾을 것'}`); return b; })), el('div', { className: 'row' }, el('button', { type: 'button', className: 'go', onclick: () => { G.done = true; SEEN.add(key()); draw(); $('#guess button').focus({ preventScroll: true }); } }, `${G.off.size}개를 놓친다고 보고 결과 보기`), out)); if (at !== undefined) box.querySelector(`[data-u="${at}"]`).focus({ preventScroll: true }); return; }
  const F = real().found, hit = F.filter((f, u) => f !== G.off.has(u)).length, no = u => u + 1, a = F.flatMap((f, u) => f && G.off.has(u) ? [no(u)] : []), b = F.flatMap((f, u) => !f && !G.off.has(u) ? [no(u)] : []), best = Core.rule(D.all[0].snr[ST.lay], ST.noise, F), miss = F.filter(f => !f).length;
  box.replaceChildren(el('p', {}, el('b', {}, `20개 중 ${hit}개를 맞혔습니다.`), a.length ? ` 놓칠 줄 알았는데 찾은 뉴런은 ${a.join(', ')}번입니다.` : '', b.length ? ` 찾을 줄 알았는데 놓친 뉴런은 ${b.join(', ')}번입니다.` : '', hit < 20 ? ' 틀린 뉴런은 그림에서 굵은 테로 둘렀습니다.' : ''), el('p', { className: 'small' }, `신호 대 잡음비가 ${Core.CUT}보다 작은 뉴런만 놓친다고 하면 ${best}개, 모두 찾는다고 하면 ${20 - miss}개를 맞힙니다.`), el('div', { className: 'row' }, el('button', { type: 'button', onclick: another }, '다른 조건으로 한 번 더'), out));
}
function draw() {
  const R = cur(), n = R.found.filter(Boolean).length, x = R.extra, m = x.reduce((a, b) => a + b); for (const [b, k, v] of groups) b.setAttribute('aria-pressed', ST[k] === v);
  $('#count b').textContent = n + '개'; $('#count span').textContent = `찾음, 뉴런 20개 중 ${20 - n}개 놓침`; $('#extra').textContent = m ? `정답과 안 맞는 묶음 ${m}개: ` + ['지어낸 것', '둘 이상을 합친 것', '일부만 맞은 것'].flatMap((t, i) => x[i] ? [`${t} ${x[i]}`] : []).join(', ') : '정답과 안 맞는 묶음은 없습니다.';
  guess(); if (kind) start(kind); else marks(); view(); chart1(); chart2(); strip($('#c1')); strip($('#c2'));
}
$('#lic').onclick = () => { $('#box pre').textContent = LICENSE; $('#box').showModal(); }; $('#close').onclick = () => $('#box').close();
let rt; addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(view, 80); }); document.addEventListener('visibilitychange', () => { if (document.hidden && kind) stop(); });
fixed(); draw(); document.fonts?.ready.then(view); window.__app = { guess: () => G, real, ST, W, cur, stop, playing: () => kind };
})();
