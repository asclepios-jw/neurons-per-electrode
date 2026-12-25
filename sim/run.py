"""실험을 돌린다: .venv/bin/python sim/run.py 씨앗...   씨앗마다 results/raw/seed_NN.jsonl. 끊기면 남은 것만 이어서 한다.
밀림 보정은 torch가 있어야 해서 .venv-torch/bin/python으로 한 번 더 돌린다."""
import os
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[k] = '1'
import importlib.util, json, sys, time, traceback
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / 'sim'))
import world as W, sorters as S
from score import score
HAS_TORCH = importlib.util.find_spec('torch') is not None
TDC, SC, OR = 'tridesclous2', 'spykingcircus2', 'oracle'

def plan():
    """(이름표, 배치, 잡음, 밀림, 분류기, 변형, 개입)"""
    J = [('main', l, n, d, s, 'main', '') for n in (10, 5, 20) for d in W.DRIFTS for l in W.LAYOUTS for s in (SC, TDC, OR)]
    J += [('do', 'S8', 10, 'still', s, 'main', k) for k in ('rate', 'amp', 'near') for s in (SC, TDC, OR)]
    J += [('set', l, 20, 'still', s, 'thr4', '') for l in ('D32', 'S8') for s in (SC, TDC)]
    J += [('set', 'D32', 10, 'still', s, 'cmr', '') for s in (SC, TDC)] + [('set', 'D32', 10, 'drift', TDC, 'motion', '')]
    J += [('set', l, 10, 'still', s, 'seed43', '') for l in ('D32', 'S8') for s in (SC, TDC)]
    # 본 실험의 결과를 본 뒤에 더한 것(실험계획.md '바뀐 점'): 밀림 보정을 전극이 드문 배치에서도, 그리고 torch가 있는 환경 자체의 영향
    J += [('post', l, 10, 'drift', TDC, 'motion', '') for l in ('S16', 'S8', 'N16')] + [('post', 'D32', 10, 'drift', TDC, 'torch', '')]
    return J

def treat(w, kind):
    """절반(10개)을 무작위로 골라 하나만 바꾼다. 돌려주는 것: 바뀐 뉴런, 뉴런별 크기 배수, 남길 스파이크"""
    r = np.random.default_rng([w.seed, 3]); T = np.sort(r.permutation(W.N_UNITS)[:W.N_UNITS // 2]); on = np.isin(w.u, T)
    amp = np.ones(W.N_UNITS, 'float32'); keep = np.ones(len(w.t), bool)
    if kind == 'rate': keep = ~on | (np.random.default_rng([w.seed, 4]).random(len(w.t)) < .25)   # 스파이크 넷 중 하나만 남긴다
    if kind == 'amp': amp[T] = .5
    if kind == 'near': keep = ~on                                                                 # 절반을 없애고 남은 뉴런을 본다
    return T, amp, keep

def main(seed):
    out = R / f'results/raw/seed_{seed:02d}.jsonl'; out.parent.mkdir(parents=True, exist_ok=True); sp = R / f'.tmp/sorted/{seed:02d}'; sp.mkdir(parents=True, exist_ok=True)
    done = {tuple(json.loads(l)['job']) for l in out.read_text().splitlines()} if out.exists() else set()
    w = W.World(seed); clean = {}; w.noise
    json.dump(dict(pos=w.pos.round(2).tolist(), **{f'{l}|{n}': {k: np.asarray(v, float).round(4).tolist() for k, v in w.features(l, n).items()} for l in W.LAYOUTS for n in W.NOISES}),
              open(R / f'results/raw/units_{seed:02d}.json', 'w'))
    for job in plan():
        if job in done or (job[5] in ('motion', 'torch')) != HAS_TORCH: continue      # 이 둘만 torch가 있는 .venv-torch로 돌린다
        tag, lay, n, d, s, var, do = job; key = do or d
        if key not in clean:
            if do: clean.clear(); T, amp, keep = treat(w, do); clean[key] = w.clean('still', amp, keep)
            else: clean[key] = w.clean(d); T, keep = np.array([], int), None
        if not do: T, keep = np.array([], int), None
        rec, gt = w.recording(clean[key], lay, n), w.sorting(keep); t0 = time.time(); err = ''
        try: got = S.oracle(rec, gt) if s == OR else S.run(s, rec, R / f'.tmp/work{seed}', var)
        except Exception as e:
            err = repr(e)[-300:]; traceback.print_exc()
            from spikeinterface.core import NumpySorting
            got = NumpySorting.from_samples_and_labels(np.array([], int), np.array([], int), W.FS, unit_ids=[])
        sec = time.time() - t0; v = got.to_spike_vector(); np.savez_compressed(sp / ('_'.join(map(str, job)) + '.npz'), t=v['sample_index'].astype('int32'), u=v['unit_index'].astype('int16'))
        row = dict(job=job, seed=seed, sec=round(sec, 1), err=err, treated=T.tolist(), **score(gt, got))
        with open(out, 'a') as f: f.write(json.dumps(row) + '\n')
        print(seed, *job, round(sec), '초 찾음', sum(a >= .8 for a in row['acc']), '묶음', len(row['kinds']), err, flush=True)

if __name__ == '__main__':
    for s in sys.argv[1:]: main(int(s))
