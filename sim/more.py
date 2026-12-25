"""v2부터의 기록과 실행. v1의 world.py를 그대로 두고 덧붙인다.
.venv/bin/python sim/more.py v2 1 2 3   → results/v2/raw/seed_NN.jsonl. 끊기면 남은 것만 이어서 한다."""
import os
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[k] = '1'
import importlib.util, json, sys, time, traceback
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfiltfilt
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / 'sim'))
import world as W, sorters as S
from score import score
from spikeinterface.core import NumpyRecording, NumpySorting, generate_sorting, generate_templates
SC, TDC, OR, MS = 'spykingcircus2', 'tridesclous2', 'oracle', 'mountainsort5'
BAND = butter(3, [300, 6000], 'band', fs=W.FS, output='sos')
def rms(x): return sosfiltfilt(BAND, x[:int(20 * W.FS)], axis=0).std(0)       # 전극마다 300~6000 Hz의 세기(처음 20초)
def add(x, t, u, bank, gain, nb):
    w = bank.shape[1]
    for i in range(len(t)): a = t[i] - nb; x[a:a + w] += bank[u[i]] * gain[i]
    return x

# ---- v2: 먼 곳 뉴런의 웅성거림 ----
N_FAR, HUM = 1000, 6.
def far_units(seed):
    """전극 줄에서 옆으로 100~200 µm 떨어진 뉴런 1000개. 넓이에 고르게 흩는다"""
    r = np.random.default_rng([seed, 11]); d = np.sqrt(r.uniform(100 ** 2, 200 ** 2, N_FAR)); a = r.uniform(-np.pi / 2, np.pi / 2, N_FAR); u = lambda a, b: r.uniform(a, b, N_FAR)
    pos = np.c_[d * np.sin(a), u(-150, 770), d * np.cos(a)]
    P = dict(alpha=u(200, 400), depolarization_ms=u(.09, .14), repolarization_ms=u(.5, .8), recovery_ms=u(1., 1.5), positive_amplitude=u(.05, .15), smooth_ms=u(.03, .07), spatial_decay=u(60, 90), propagation_speed=u(250, 350), ellipse_shrink=u(.4, 1), ellipse_angle=u(0, 2 * np.pi))
    return pos, P, np.clip(np.exp(r.normal(np.log(3), .9, N_FAR)), .3, 20)
def hum(w, contacts=None):
    """웅성거림 기록과 먼 뉴런의 스파이크. 세기(300~6000 Hz)가 전극 평균 HUM µV가 되게 전체에 같은 수를 곱한다"""
    ch = np.c_[np.zeros(W.N_CH), np.arange(W.N_CH) * W.PITCH] if contacts is None else contacts; pos, P, rate = far_units(w.seed)
    B = generate_templates(ch, pos, W.FS, W.MS_BEFORE, W.MS_AFTER, seed=0, unit_params=P, mode='ellipsoid').astype('float32')
    s = generate_sorting(num_units=N_FAR, sampling_frequency=W.FS, durations=[w.dur], firing_rates=rate, refractory_period_ms=4., seed=w.seed + 5000).to_spike_vector(); L = B.shape[1]
    s = s[(s['sample_index'] > L) & (s['sample_index'] < w.n - L)]; t, u = s['sample_index'].astype('int64'), s['unit_index'].astype('int64')
    x = add(np.zeros((w.n, len(ch)), 'float32'), t, u, B, np.random.default_rng([w.seed, 12]).normal(1, .05, len(t)).astype('float32'), w.nb)
    k = HUM / rms(x).mean(); return x * k, dict(k=float(k), peak=(-B.min((1, 2)) * k).round(1).tolist(), t=t, u=u)

def rec_of(x, idx):
    r = NumpyRecording([x[:, idx]], W.FS, channel_ids=[str(i) for i in idx]); r.set_probe(W.make_probe(idx)); r.set_channel_gains(1.); r.set_channel_offsets(0.); return r
def overlap(got, t, u, n):
    """정답과 안 맞는 묶음이 먼 뉴런 하나와 얼마나 맞나: 묶음마다 가장 큰 일치도"""
    from spikeinterface.comparison import compare_sorter_to_ground_truth
    if not len(got.unit_ids) or not got.count_total_num_spikes(): return []
    A = compare_sorter_to_ground_truth(NumpySorting.from_samples_and_labels(t, u, W.FS, unit_ids=np.arange(n)), got, exhaustive_gt=False, delta_time=.4).agreement_scores
    return [round(float(v), 3) for v in A.reindex(columns=got.unit_ids).values.max(0)]

class V2:
    """hum = 원래 잡음 10 + 웅성거림, gauss = 같은 세기만큼 원래 잡음을 전극마다 키운 것"""
    @staticmethod
    def plan(): return [(c, l, s, 'main') for c in ('hum', 'gauss') for l in ('D32', 'S16', 'S8', 'N8') for s in (SC, TDC, OR)]
    def __init__(self, seed):
        w = self.w = W.World(seed); c = w.clean('still'); h, self.far = hum(w); a, b = rms(10 * w.noise), rms(10 * w.noise + h)
        self.x = dict(hum=c + 10 * w.noise + h, gauss=c + 10 * w.noise * (b / a).astype('float32')); self.info = dict(rms_base=a.round(2).tolist(), rms_hum=b.round(2).tolist(), far_peak=self.far['peak'], far_scale=self.far['k'])
    def get(self, job): return rec_of(self.x[job[0]], W.LAYOUTS[job[1]]), self.w.sorting()
    def more(self, job, got): return dict(far=overlap(got, self.far['t'], self.far['u'], N_FAR)) if job[0] == 'hum' and job[2] != OR else {}

# ---- v3: 이어 쏠 때 작아지는 파형 ----
MORE_P, DROP, TAU = .6, .25, 50.      # 뒤따르는 스파이크가 하나 더 있을 확률, 한 번 쏠 때 줄어드는 몫, 돌아오는 시간(ms)
def burst_trains(w):
    """뉴런 10개를 무작위로 골라 버스트로 바꾼다. 원래 스파이크를 40%만 남기고, 남은 것마다 3~8 ms 간격으로 평균 1.5개가 뒤따르게 해 평균 발화율을 비슷하게 둔다"""
    r = np.random.default_rng([w.seed, 6]); T = np.sort(r.permutation(W.N_UNITS)[:W.N_UNITS // 2]); ts, us, last = [], [], w.n - w.bank.shape[2]
    for k in range(W.N_UNITS):
        t = w.t[w.u == k]
        if k in T:
            t = t[r.random(len(t)) < 1 - MORE_P]; o = []
            for i, a in enumerate(t):
                o.append(a); end = (t[i + 1] if i + 1 < len(t) else last) - int(.003 * W.FS)
                while r.random() < MORE_P:
                    a = a + int(r.uniform(.003, .008) * W.FS)
                    if a >= end: break
                    o.append(a)
            t = np.array(o, 'int64')
        ts.append(t); us.append(np.full(len(t), k))
    t, u = np.concatenate(ts), np.concatenate(us); i = np.argsort(t, kind='stable'); return T, t[i], u[i]
def shrink(t, u, T):
    """스파이크마다 크기 배수. 쏠 때마다 남은 크기의 DROP만큼 줄고 TAU로 돌아온다. 고른 뉴런에만 쓴다"""
    a = np.ones(len(t), 'float32')
    for k in T:
        d, p = 0., None
        for i in np.flatnonzero(u == k):
            if p is not None: d *= np.exp(-(t[i] - p) / W.FS * 1000 / TAU)
            a[i] = 1 - d; d += (1 - d) * DROP; p = t[i]
    return a
class V3:
    """same = 버스트이지만 크기는 그대로, shrink = 이어 쏠수록 작아짐, flat = 같은 뉴런을 shrink의 평균 크기로 고르게 줄임. 스파이크 시각과 잡음은 셋이 같다"""
    @staticmethod
    def plan(): return [(c, l, s, 'main') for c in ('shrink', 'flat', 'same') for l in ('D32', 'S16', 'S8') for s in (SC, TDC, OR)]
    def __init__(self, seed):
        w = self.w = W.World(seed); T, t, u = burst_trains(w); g = np.random.default_rng([seed, 7]).normal(1, .05, len(t)).astype('float32'); a = shrink(t, u, T); m = (np.bincount(u, a, W.N_UNITS) / np.maximum(np.bincount(u, minlength=W.N_UNITS), 1)).astype('float32'); B = w.bank[int(W.DRIFT_UM)]
        self.x = {c: add(np.zeros((w.n, W.N_CH), 'float32'), t, u, B, g * q, w.nb) + 10 * w.noise for c, q in (('same', 1.), ('shrink', a), ('flat', m[u]))}; self.t, self.u = t, u
        on = np.isin(u, T); self.info = dict(mean=m.round(3).tolist(), burst=T.tolist(), rate=(np.bincount(u, minlength=20) / w.dur).round(2).tolist(), rate_v1=(np.bincount(w.u, minlength=20) / w.dur).round(2).tolist(), size=np.percentile(a[on], [5, 25, 50, 75]).round(3).tolist(), small=round(float((a[on] < .7).mean()), 3))
    def get(self, job): return rec_of(self.x[job[0]], W.LAYOUTS[job[1]]), NumpySorting.from_samples_and_labels(self.t, self.u, W.FS, unit_ids=np.arange(W.N_UNITS))

# ---- v4: 밀림의 모양 ----
def shape(kind, t, y):
    """밀린 거리(µm). small = v1의 파도를 ±5로, jump = 60초에 -15에서 +15로 한 번에, tilt = 맨 아래는 그대로이고 위로 갈수록 v1의 파도만큼"""
    if kind == 'jump': return np.where(t < W.DUR / 2, -W.DRIFT_UM, W.DRIFT_UM)
    return W.displacement(t) * (5 / W.DRIFT_UM if kind == 'small' else np.clip(y / ((W.N_CH - 1) * W.PITCH), 0, 1) if kind == 'tilt' else 1.)
class V4:
    @staticmethod
    def plan(): return [(c, l, s, v) for c in ('jump', 'tilt', 'small') for l in ('D32', 'S16') for s, v in ((SC, 'main'), (TDC, 'main'), (TDC, 'motion'))]
    def __init__(self, seed): self.w, self.x, self.info = W.World(seed), {}, {}
    def clean(self, c):
        w = self.w; d = np.round(shape(c, w.t / W.FS, w.pos[w.u, 1])).astype(int) + int(W.DRIFT_UM); L = w.bank.shape[2]; x = np.zeros((w.n, W.N_CH), 'float32')
        for i in range(len(w.t)): a = w.t[i] - w.nb; x[a:a + L] += w.bank[d[i], w.u[i]] * w.gain[i]
        return x
    def get(self, job):
        if job[0] not in self.x: self.x = {job[0]: self.clean(job[0]) + 10 * self.w.noise}
        return rec_of(self.x[job[0]], W.LAYOUTS[job[1]]), self.w.sorting()

# ---- v5: 다른 방식의 분류기(MountainSort5). .venv-ms5로 돌린다 ----
class V5:
    @staticmethod
    def plan(): return [(c, l, MS, 'main') for c, ls in (('v1', tuple(W.LAYOUTS)), ('hum', ('D32', 'S16', 'S8', 'N8')), ('gauss', ('D32', 'S16', 'S8', 'N8')), ('shrink', ('D32', 'S16', 'S8')), ('flat', ('D32', 'S16', 'S8')), ('same', ('D32', 'S16', 'S8')), ('wave', ('D32', 'S16'))) for l in ls]
    def __init__(self, seed): self.seed, self.info, self.e, self.w = seed, {}, None, W.World(seed)
    def get(self, job):
        c = job[0]
        if c in ('hum', 'gauss', 'shrink', 'flat', 'same'):
            k = V2 if c in ('hum', 'gauss') else V3
            if type(self.e) is not k: self.e = k(self.seed)
            return self.e.get(job)
        if self.e != c: self.e = c; self.x = self.w.clean('drift' if c == 'wave' else 'still') + 10 * self.w.noise
        return rec_of(self.x, W.LAYOUTS[job[1]]), self.w.sorting()

# ---- v6: 같은 수의 전극을 어떤 모양으로 놓나 ----
def contacts(shape, n):
    """길이 620 µm 안팎, 가운데 310 µm. line = 1줄, pair = 2줄 나란히, zig = 엇갈림(옆으로 ±10 µm), tet = 넷씩 묶음(이웃 20 µm)"""
    mid = lambda k, p: 310 + (np.arange(k) - (k - 1) / 2) * p
    if shape == 'line': return np.c_[np.zeros(n), mid(n, 640 / n)]
    if shape == 'zig': return np.c_[np.where(np.arange(n) % 2, 10., -10.), mid(n, 640 / n)]
    if shape == 'pair': return np.array([[x, y] for y in mid(n // 2, 1280 / n) for x in (-10., 10.)])
    r = 20 / np.sqrt(2); return np.array([[a * r, y + b * r] for y in mid(n // 4, 2560 / n) for a, b in ((0, -1), (-1, 0), (1, 0), (0, 1))])
GEO = {f'{k}{n}': contacts(k, n) for n in (32, 16) for k in ('line', 'pair', 'zig', 'tet')}
def probe_of(xy):
    from probeinterface import Probe
    p = Probe(ndim=2, si_units='um'); p.set_contacts(xy, shapes='circle', shape_params={'radius': 6}); p.set_device_channel_indices(np.arange(len(xy))); return p
class V6:
    """전극 자리를 모두 모아 잡음과 뉴런 신호를 한 번 만들고, 모양마다 자기 자리만 골라 쓴다(짝지은 비교)"""
    @staticmethod
    def plan(): return [('still', g, s, 'main') for g in GEO for s in (SC, TDC, OR)] + [('wave', g, TDC, 'motion') for g in GEO if g.endswith('32')]
    def __init__(self, seed):
        from spikeinterface.generation import generate_noise
        w = self.w = W.World(seed); a = np.unique(np.concatenate(list(GEO.values())).round(3), axis=0); self.xy = a; self.idx = {g: [int(np.flatnonzero(np.abs(a - q).max(1) < .01)[0]) for q in p] for g, p in GEO.items()}
        self.noise = generate_noise(probe_of(a), W.FS, [w.dur], noise_levels=1., spatial_decay=25., seed=seed).get_traces().astype('float32') * 10; self.x = {}
        T = self.bank([0.])[0]; pk = -T.min(1); self.info = dict(snr={g: (pk[:, i].max(1) / 10).round(3).tolist() for g, i in self.idx.items()}, seen={g: ((pk[:, i] > 30).sum(1)).tolist() for g, i in self.idx.items()})
    def bank(self, steps): return np.stack([generate_templates(self.xy, self.w.pos + [0, d, 0], W.FS, W.MS_BEFORE, W.MS_AFTER, seed=0, unit_params=self.w.params, mode='ellipsoid') for d in steps]).astype('float32')
    def get(self, job):
        w, c = self.w, job[0]
        if c not in self.x:
            B = self.bank(W.STEPS if c == 'wave' else [0.]); d = np.round(W.displacement(w.t / W.FS)).astype(int) + int(W.DRIFT_UM) if c == 'wave' else np.zeros(len(w.t), int); L = B.shape[2]; x = self.noise.copy()
            for i in range(len(w.t)): a = w.t[i] - w.nb; x[a:a + L] += B[d[i], w.u[i]] * w.gain[i]
            self.x = {c: x}
        i = self.idx[job[1]]; r = NumpyRecording([self.x[c][:, i]], W.FS, channel_ids=[str(k) for k in range(len(i))]); r.set_probe(probe_of(self.xy[i])); r.set_channel_gains(1.); r.set_channel_offsets(0.); return r, w.sorting()

# ---- v10: 새 씨앗(11~18)으로 핵심 결론 다시 확인 ----
class V10:
    SEEDS = tuple(range(11, 19))
    @staticmethod
    def plan():
        two = [(c, l, s, 'main') for c, ls in (('v1', ('D32', 'S16', 'N16', 'S8')), ('hum', ('S16', 'S8')), ('gauss', ('S16', 'S8')), ('shrink', ('S16',)), ('flat', ('S16',)), ('still', ('line32', 'zig32'))) for l in ls for s in (SC, TDC)]
        return two + [(c, l, TDC, v) for c, l in (('wave', 'D32'), ('wave', 'S16'), ('jump', 'S16')) for v in ('main', 'motion')] + [(c, l, MS, 'main') for c, l in (('hum', 'D32'), ('gauss', 'D32'), ('hum', 'S8'), ('gauss', 'S8'), ('shrink', 'S16'), ('flat', 'S16'))]
    def __init__(self, seed): self.seed, self.e = seed, None; self.info = dict(burst=burst_trains(W.World(seed))[0].tolist())
    def get(self, job):
        c = job[0]; k = V2 if c in ('hum', 'gauss') else V3 if c in ('shrink', 'flat') else V4 if c == 'jump' else V6 if c == 'still' else V5
        if type(self.e) is not k: self.e = k(self.seed)
        return self.e.get(job)

EXP = dict(v2=V2, v3=V3, v4=V4, v5=V5, v6=V6, v10=V10)
def main(ver, seed):
    E = EXP[ver]; torch = importlib.util.find_spec('torch') is not None; ms5 = importlib.util.find_spec('mountainsort5') is not None; out = R / f'results/{ver}/raw/seed_{seed:02d}.jsonl'; out.parent.mkdir(parents=True, exist_ok=True); sp = R / f'.tmp/sorted_{ver}/{seed:02d}'; sp.mkdir(parents=True, exist_ok=True)
    done = {tuple(json.loads(l)['job']) for l in out.read_text().splitlines()} if out.exists() else set()
    todo = [j for j in E.plan() if j not in done and (j[3] == 'motion') == torch and (j[2] == MS) == ms5]
    if not todo: return
    e = E(seed); (out.parent / f'info_{seed:02d}.json').write_text(json.dumps(e.info))
    for job in todo:
        rec, gt = e.get(job); t0 = time.time(); err = ''
        try: got = S.oracle(rec, gt) if job[2] == OR else S.run(job[2], rec, R / f'.tmp/work_{ver}_{seed}_{int(torch)}', job[3])
        except Exception as x: err = repr(x)[-300:]; traceback.print_exc(); got = NumpySorting.from_samples_and_labels(np.array([], int), np.array([], int), W.FS, unit_ids=[])
        sec = time.time() - t0; v = got.to_spike_vector(); np.savez_compressed(sp / ('_'.join(map(str, job)) + '.npz'), t=v['sample_index'].astype('int32'), u=v['unit_index'].astype('int16'))
        row = dict(job=job, seed=seed, sec=round(sec, 1), err=err, **score(gt, got), **(e.more(job, got) if hasattr(e, 'more') else {}))
        with open(out, 'a') as f: f.write(json.dumps(row) + '\n')
        print(ver, seed, *job, round(sec), '초 찾음', sum(a >= .8 for a in row['acc']), '묶음', len(row['kinds']), err, flush=True)

if __name__ == '__main__':
    for s in sys.argv[2:]: main(sys.argv[1], int(s))
