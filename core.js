// 화면과 상관없는 계산. 브라우저와 node 시험이 같이 쓴다.
(function (root) {
  'use strict';
  const bytes = s => { if (typeof atob === 'function') { const b = atob(s), a = new Int8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a; } const b = Buffer.from(s, 'base64'); return new Int8Array(b.buffer, b.byteOffset, b.length); };
  function open(D) {
    const N = 20, C = 32, L = D.len, n = D.fs * D.sec, T = bytes(D.tmpl), Z = bytes(D.noise), still = D.steps.indexOf(0), sig = {};
    // 뉴런 u의 파형이 전극 c에서 내려가는 깊이(µV). 밀리지 않은 자리
    const peak = []; for (let u = 0; u < N; u++) { const p = new Float32Array(C); for (let c = 0; c < C; c++) { let m = 0; for (let i = 0; i < L; i++) m = Math.min(m, T[(((still * N + u) * L) + i) * C + c]); p[c] = -m * D.tscale[u]; } peak.push(p); }
    // 기록 = 파형을 스파이크 자리에 더한 것(30 kHz 자리에 맞춰 10 kHz로 읽는다)
    function clean(drift) {
      if (sig[drift]) return sig[drift]; const x = new Float32Array(n * C);
      for (const [t, u, g, k] of D.gt) { const s = drift === 'drift' ? k : still, a = t - D.pre, sc = g * D.tscale[u], base = (s * N + u) * L; let i = ((-a % D.q) + D.q) % D.q; for (; i < L; i += D.q) { const j = (a + i) / D.q; if (j < 0) continue; if (j >= n) break; const p = (base + i) * C, o = j * C; for (let c = 0; c < C; c++) x[o + c] += T[p + c] * sc; } }
      return sig[drift] = x;
    }
    const value = (drift, noise, c, j) => clean(drift)[j * C + c] + noise * Z[j * C + c] * D.nscale[c];
    const trace = (drift, noise, c, from = 0, to = n) => { const o = new Float32Array(to - from), x = clean(drift), s = noise * D.nscale[c]; for (let j = from; j < to; j++) o[j - from] = x[j * C + c] + s * Z[j * C + c]; return o; };
    const truth = D.gt.filter(g => g[0] >= 0 && g[0] < n * D.q).map(g => ({ t: Math.round(g[0] / D.q), u: g[1] }));
    const memo = {}, run = (l, nz, d, s) => { const k = [l, nz, d, s].join('|'); if (memo[k]) return memo[k]; const r = D.runs[k]; let t = 0; return memo[k] = { acc: r.acc, found: r.acc.map(a => a >= 80), extra: r.extra, spikes: r.t.map((dt, i) => ({ t: t += dt, u: r.u[i] })) }; };
    const best = (u, l) => D.layouts[l].reduce((a, c) => peak[u][c] > peak[u][a] ? c : a);
    return { N, C, n, peak, clean, value, trace, truth, run, best };
  }
  // 깊은 뉴런(아래)부터 낮은 음. 다섯 음계 네 옥타브, A2(110 Hz)에서 시작
  const STEP = [0, 2, 4, 7, 9], NAME = ['라', '시', '도♯', '미', '파♯'], freq = u => 110 * 2 ** ((12 * Math.floor(u / 5) + STEP[u % 5]) / 12), note = u => NAME[u % 5] + (2 + Math.floor(u / 5) + (u % 5 >= 2 ? 1 : 0));
  const MAX = .3; // 스피커로 보내는 가장 큰 값
  function notes(spikes, sec, fs, slow, rate) {
    const o = new Float32Array(Math.ceil((sec * slow + .4) * rate)), len = Math.round(.16 * rate), wave = {}, cnt = {}; for (const s of spikes) cnt[s.u] = (cnt[s.u] || 0) + 1;
    for (const { t, u } of spikes) { if (u >= 20) continue; const w = wave[u] || (wave[u] = Float32Array.from({ length: len }, (_, i) => { const x = i / rate, f = 2 * Math.PI * freq(u) * x; return (Math.sin(f) + .3 * Math.sin(2 * f)) * Math.min(1, x / .003) * Math.exp(-x / .035); })), a = Math.round(t / fs * slow * rate), g = 1 / Math.sqrt(1 + cnt[u] / 12); for (let i = 0; i < len && a + i < o.length; i++) o[a + i] += w[i] * g; }
    let m = 0; for (const v of o) m = Math.max(m, Math.abs(v)); if (m) for (let i = 0; i < o.length; i++) o[i] *= MAX / m; return o;
  }
  // 전극 소리: 200 µV가 상한의 3/4쯤이 되게 하고 넘는 것은 둥글게 눌러 상한을 넘지 않는다
  const raw = x => Float32Array.from(x, v => MAX * Math.tanh(v / 200));
  const drift = (t, um = 15, per = 80) => { const p = (t / per) % 1; return um * (p < .25 ? 4 * p : p < .75 ? 2 - 4 * p : 4 * p - 4); };
  const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
  // 신호 대 잡음비가 CUT보다 작으면 놓친다는 규칙이 맞힌 수. snr은 잡음을 곱한 값(µV)이다
  const CUT = 5, rule = (snr, noise, found) => found.filter((f, u) => f === (snr[u] / noise >= CUT)).length;
  const api = { rule, CUT, open, notes, raw, freq, note, drift, mean, MAX }; if (typeof module !== 'undefined') module.exports = api; else root.Core = api;
})(typeof window !== 'undefined' ? window : globalThis);
