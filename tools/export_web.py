"""웹에 담을 자료 data.js를 만든다. 예로 보이는 기록은 씨앗 1의 20~26초(계획에서 정한 씨앗, 밀림이 가장 큰 때부터 6초).
기록 = 뉴런 파형을 스파이크 자리에 더한 것 + 잡음이라, 파형과 잡음을 따로 담고 화면에서 다시 더한다(test/web.test.js가 원래 기록과 견준다)."""
import base64, json, sys
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfiltfilt
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / 'sim'), str(R / 'tools')]
import world as W
from analyze import load, SORT, LAY, NOI, DRI, KINDS
SEED, T0, SEC, Q, PAD = 1, 20, 6, 3, 90        # Q: 30 kHz -> 10 kHz
sos = butter(3, [300, 4000], 'band', fs=W.FS, output='sos')
flt = lambda x: sosfiltfilt(sos, x, axis=0).astype('float32')
def pack(x, per):
    """마지막 축(전극) 또는 전체의 가장 큰 값에 맞춰 8비트로 줄인다"""
    s = np.abs(x).max(axis=tuple(range(x.ndim - 1))) / 127 if per else np.full(x.shape[-1], np.abs(x).max() / 127); return np.round(x / s).astype('int8'), s

def main():
    D, U = load(); w = W.World(SEED); a, b = int(T0 * W.FS), int((T0 + SEC) * W.FS)
    m = 9000; noise = flt(w.noise[a - m:b + m])[m:-m][::Q]; n8, ns = pack(noise, True)
    near = (w.t > a - 400) & (w.t < b + 400); d = np.round(W.displacement(w.t / W.FS)).astype(int) + 15; used = sorted({15, *d[near].tolist()})
    B = w.bank[used]; B = np.pad(B, ((0, 0), (0, 0), (PAD, PAD), (0, 0))); T = np.stack([[flt(B[i, u]) for u in range(20)] for i in range(len(used))]); L = T.shape[2] // Q * Q; T = T[:, :, :L]
    t8, ts = zip(*[pack(T[:, u].reshape(-1, 32), False) for u in range(20)]); t8 = np.stack([x.reshape(len(used), L, 32) for x in t8], 1)
    gt = [[int(t - a), int(u), round(float(g), 3), used.index(int(k))] for t, u, g, k in zip(w.t[near], w.u[near], w.gain[near], d[near])]
    f = U[SEED]; runs = {}
    for l in LAY:
        for n in NOI:
            for dr in DRI:
                for k in SORT:
                    j = ('main', l, n, dr, k, 'main', ''); r = D[(SEED, *j)]; z = np.load(R / f'.tmp/sorted/{SEED:02d}' / ('_'.join(map(str, j)) + '.npz')); i = (z['t'] >= a) & (z['t'] < b)
                    who = {g: u for u, g in enumerate(r['match']) if g >= 0 and r['acc'][u] >= .8}     # 묶음 번호 -> 뉴런, 나머지 묶음은 100+번호
                    runs[f'{l}|{n}|{dr}|{k}'] = dict(acc=[int(x * 100 + 1e-6) for x in r['acc']], extra=[r['kinds'].count(q) for q in KINDS], t=np.diff(np.round((z['t'][i] - a) / Q).astype(int), prepend=0).tolist(), u=[who.get(int(x), 100 + int(x)) for x in z['u'][i]])
    pts = {f'{l}|{n}|{dr}|{k}': [''.join('1' if x >= .8 else '0' for x in D[(s, 'main', l, n, dr, k, 'main', '')]['acc']) for s in sorted(U)] for l in LAY for n in NOI for dr in DRI for k in SORT}
    S = json.loads((R / 'results/summary.json').read_text()); b64 = lambda x: base64.b64encode(x.tobytes()).decode()
    ch = [0, 9, 16, 31]; ref = {}
    for dr in DRI:   # 견줄 원래 기록: 네 전극, 짧은 구간
        c = flt(w.clean(dr)[a - m:b + m] + 10 * w.noise[a - m:b + m])[m:-m][::Q]; ref[dr] = c[20000:21000][:, ch].round(2).T.tolist()
    (R / 'test/ref.json').write_text(json.dumps(dict(ch=ch, start=20000, noise=10, trace=ref)))
    data = dict(fs=W.FS / Q, sec=SEC, t0=T0, q=Q, pre=w.nb + PAD, len=L, steps=[x - 15 for x in used], pos=w.pos.round(1).tolist(), layouts=W.LAYOUTS, rate=np.round(f['D32|10']['rate'], 2).tolist(), near=f['D32|10']['near'],
                snr={l: np.round(np.array(f[f'{l}|10']['snr']) * 10, 1).tolist() for l in LAY}, gt=gt, runs=runs, pts=pts, all=[dict(snr={l: np.round(np.array(U[s][f'{l}|10']['snr']) * 10, 1).tolist() for l in LAY}, rate=np.round(U[s]['D32|10']['rate'], 2).tolist(), inside={l: ''.join('1' if x else '0' for x in U[s][f'{l}|10']['inside']) for l in LAY}) for s in sorted(U)],
                sum=dict(contrasts=S['contrasts'], do=S['do'], settings=S['settings'], look=S['look'], extra={k: v['extra']['mean'] for k, v in S['grid'].items()}), tscale=[float(x[0]) for x in ts], nscale=[float(x) for x in ns], tmpl=b64(t8), noise=b64(n8))
    (R / 'data.js').write_text('var DATA=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n'); print((R / 'data.js').stat().st_size / 1e6, 'MB, 파형 자리', data['steps'], '스파이크', len(gt))
if __name__ == '__main__': main()
