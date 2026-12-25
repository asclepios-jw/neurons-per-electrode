"""v7: 분류된 묶음마다 정답 없이 계산하는 품질 지표와, 정답으로 본 실제 상태를 나란히 적는다.
.venv/bin/python sim/quality.py 1 2 3   → results/v7/raw/seed_NN.jsonl (묶음 하나가 한 줄). .tmp/sorted*의 분류 결과를 쓴다"""
import os
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[k] = '1'
import json, sys, time
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / 'sim'))
import more as M, world as W
import spikeinterface.preprocessing as pre
from spikeinterface.core import NumpySorting, create_sorting_analyzer
from spikeinterface.comparison import compare_sorter_to_ground_truth
NAMES = ['num_spikes', 'firing_rate', 'presence_ratio', 'snr', 'isi_violation', 'rp_violation', 'amplitude_cv', 'amplitude_cutoff', 'sd_ratio', 'nearest_neighbor', 'd_prime', 'silhouette']
JOB = dict(n_jobs=1, chunk_duration='1s', progress_bar=False)
def plan(): return [(v, c, l, n, s) for l in ('D32', 'S16', 'S8') for v, c, n in (('v1', 'still', 10), ('v1', 'still', 20), ('v1', 'drift', 10), ('v2', 'hum', 10), ('v3', 'shrink', 10)) for s in (M.SC, M.TDC)]
PLAN10 = [('v10', c, l, 10, s) for c, l in (('v1', 'D32'), ('v1', 'S16'), ('v1', 'S8'), ('hum', 'S16'), ('hum', 'S8'), ('shrink', 'S16'), ('wave', 'D32'), ('wave', 'S16')) for s in (M.SC, M.TDC) if c != 'wave' or s == M.TDC]      # v10: 새 씨앗
def npz(v, seed, c, l, n, s): return R / (f'.tmp/sorted/{seed:02d}/main_{l}_{n}_{c}_{s}_main_.npz' if v == 'v1' else f'.tmp/sorted_{v}/{seed:02d}/{c}_{l}_{s}_main.npz')
def truth_of(gt, got):
    """묶음마다 가장 잘 맞는 정답과의 정확도, 섞이지 않은 정도(맞은 수/묶음 크기), 놓치지 않은 정도(맞은 수/정답 크기)"""
    c = compare_sorter_to_ground_truth(gt, got, exhaustive_gt=True, delta_time=.4); A = c.agreement_scores.reindex(index=gt.unit_ids, columns=got.unit_ids).values; H = c.match_event_count.reindex(index=gt.unit_ids, columns=got.unit_ids).values; g, n = np.array([len(gt.get_unit_spike_train(u)) for u in gt.unit_ids]), np.array([len(got.get_unit_spike_train(u)) for u in got.unit_ids]); b = A.argmax(0); j = np.arange(len(n))
    return [dict(best=int(b[i]), acc=round(float(A[b[i], i]), 4), pure=round(float(H[b[i], i] / max(n[i], 1)), 4), full=round(float(H[b[i], i] / max(g[b[i]], 1)), 4)) for i in j]
def metrics(rec, got):
    a = create_sorting_analyzer(got, pre.bandpass_filter(rec, freq_min=300, freq_max=6000, dtype='float32'), format='memory', sparse=False, **JOB)
    a.compute({'random_spikes': dict(max_spikes_per_unit=500, seed=42), 'waveforms': dict(ms_before=1., ms_after=2.), 'templates': {}, 'noise_levels': {}, 'spike_amplitudes': {}, 'principal_components': dict(n_components=3, mode='by_channel_local')}, **JOB)
    a.compute('quality_metrics', metric_names=NAMES, metric_params=dict(presence_ratio=dict(bin_duration_s=10)), n_jobs=1, progress_bar=False)
    return a.get_extension('quality_metrics').get_data()
def main(seed):
    new = seed > 10; out = R / f'results/{"v10/quality" if new else "v7/raw"}/seed_{seed:02d}.jsonl'; out.parent.mkdir(parents=True, exist_ok=True); done = {tuple(json.loads(l)['job']) for l in out.read_text().splitlines()} if out.exists() else set(); w = W.World(seed); have, x = None, None
    for job in sorted(PLAN10 if new else plan(), key=lambda j: (j[0], j[1], j[3])):
        if job in done: continue
        v, c, l, n, s = job; t0 = time.time()
        if have != (v, c): have = (v, c); x = w.clean(c) if v == 'v1' else M.EXP[v](seed)
        rec, gt = (w.recording(x, l, n), w.sorting()) if v == 'v1' else x.get((c, l, s, 'main'))
        z = np.load(npz(v, seed, c, l, n, s)); ids = np.unique(z['u']); got = NumpySorting.from_samples_and_labels(z['t'].astype('int64'), z['u'].astype('int64'), W.FS, unit_ids=ids); T = truth_of(gt, got); q = metrics(rec, got)
        with open(out, 'a') as f: f.write(json.dumps(dict(job=job, seed=seed, sec=round(time.time() - t0, 1), units=[dict(t, **{k: (None if not np.isfinite(float(v)) else round(float(v), 4)) for k, v in r.items()}) for t, r in zip(T, q.to_dict('records'))])) + '\n')
        print(seed, *job, len(ids), round(time.time() - t0), '초', flush=True)
if __name__ == '__main__':
    for s in sys.argv[1:]: main(int(s))
