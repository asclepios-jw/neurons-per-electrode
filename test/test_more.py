"""v2부터의 기록이 뜻한 대로 만들어지는지, 원자료가 다 있는지"""
import json, sys; from pathlib import Path; R = Path(__file__).parent.parent; sys.path[:0] = [str(R / 'sim'), str(R / 'tools')]
import numpy as np, pytest, more as M, world as W
assert M.__file__.endswith('sim/more.py')
@pytest.fixture(scope='module')
def w(): return W.World(900, dur=25.)

def test_hum_level_and_distance(w):
    pos, P, rate = M.far_units(900); d = np.hypot(pos[:, 0], pos[:, 2]); assert len(pos) == 1000 and d.min() >= 100 and d.max() <= 200
    h, f = M.hum(w); assert abs(M.rms(h).mean() - M.HUM) < .02 and M.rms(h).std() < 1; assert np.median(f['peak']) < 20
def test_gauss_matches_hum(w):
    h, _ = M.hum(w); n = 10 * w.noise; k = M.rms(n + h) / M.rms(n); assert np.allclose(M.rms(n * k), M.rms(n + h), rtol=1e-3) and (k > 1.2).all()

def test_burst_trains():
    w = W.World(900); T, t, u = M.burst_trains(w); assert len(T) == 10 and np.all(np.diff(t) >= 0)
    for k in range(20):
        a, b = w.t[w.u == k], t[u == k]
        if k not in T: assert np.array_equal(a, b)
        else: assert np.diff(b).min() >= .0029 * W.FS and .5 < len(b) / len(a) < 1.6
    on = np.isin(u, T); a = M.shrink(t, u, T); assert (a[~on] == 1).all() and a.max() <= 1 and a[on].min() > .2 and (a[on] < .8).mean() > .3
def test_shrink_rule():
    f = W.FS / 1000; a = M.shrink(np.array([0, 5 * f, 10000 * f]), np.zeros(3, int), [0]); assert np.allclose(a, [1, 1 - .25 * np.exp(-.1), 1], atol=1e-6)

def test_drift_shapes():
    t = np.linspace(0, 120, 2401); top, low = np.full(len(t), 620.), np.zeros(len(t))
    j = M.shape('jump', t, low); assert set(j) == {-15., 15.} and np.count_nonzero(np.diff(j)) == 1
    assert np.allclose(M.shape('tilt', t, low), 0) and np.allclose(M.shape('tilt', t, top), W.displacement(t)) and abs(M.shape('small', t, low)).max() <= 5.001
def test_geometry():
    for k, p in M.GEO.items():
        assert len(p) == int(k[-2:]) and abs(p[:, 1].mean() - 310) < 1e-6; D = np.linalg.norm(p[:, None] - p[None], axis=2) + 1e9 * np.eye(len(p)); assert D.min() > 19.9

@pytest.mark.parametrize('v', [v for v in M.EXP if (R / f'results/{v}/summary.json').exists()])
def test_raw_complete(v):
    for s in getattr(M.EXP[v], 'SEEDS', range(1, 9)):
        J = [tuple(json.loads(l)['job']) for l in (R / f'results/{v}/raw/seed_{s:02d}.jsonl').read_text().splitlines()]; assert sorted(J) == sorted(M.EXP[v].plan())
@pytest.mark.parametrize('v', [v for v in M.EXP if (R / f'results/{v}/summary.json').exists()])
def test_summary_matches_raw(v):
    o = json.loads((R / f'results/{v}/summary.json').read_text())['cells']; n = 0
    for i, s in enumerate(getattr(M.EXP[v], 'SEEDS', range(1, 9))):
        for l in (R / f'results/{v}/raw/seed_{s:02d}.jsonl').read_text().splitlines():
            r = json.loads(l)
            if v == 'v6': j = r['job']; c = o['|'.join([j[1][:-2], j[1][-2:] if j[0] == 'still' else 'drift', j[2]])]
            else: c = o.get('|'.join(r['job'][:3] if r['job'][3] == 'main' else [r['job'][0] + '+' + r['job'][3], *r['job'][1:3]]))
            if c: n += 1; assert c['found'][i] == sum(a >= .8 for a in r['acc'])
    assert n

def test_quality():
    """묶음 수와 통과 수를 원자료에서 다시 세고, 정답과의 비교가 아는 답을 내는지 본다"""
    import quality as Q; from spikeinterface.core import NumpySorting
    t = np.arange(1, 201) * 3000; mk = lambda t, u, n: NumpySorting.from_samples_and_labels(t, u, W.FS, unit_ids=np.arange(n)); gt = mk(t, np.arange(200) % 2, 2)
    r = Q.truth_of(gt, mk(t, np.zeros(200, int), 1))[0]; assert r['pure'] == .5 and r['full'] == 1 and r['acc'] == .5                       # 둘을 합침
    r = Q.truth_of(gt, mk(t[::4], np.zeros(50, int), 1))[0]; assert r['pure'] == 1 and r['full'] == .5 and r['best'] == 0                    # 절반만 잡음
    o = json.loads((R / 'results/v7/summary.json').read_text()); U = []
    for s in range(1, 9):
        L = [json.loads(l) for l in (R / f'results/v7/raw/seed_{s:02d}.jsonl').read_text().splitlines()]; assert sorted(tuple(r['job']) for r in L) == sorted(Q.plan()); U += [u for r in L for u in r['units']]
    ok = [u['isi_violations_ratio'] < .5 and not (u['amplitude_cutoff'] is not None and u['amplitude_cutoff'] >= .1) and u['presence_ratio'] > .9 for u in U]; d = o['default']['모두']
    assert len(U) == o['n'] == d['n'] and sum(ok) == d['passed'] and sum(u['acc'] >= .8 for u in U) == d['good'] == o['whys']['좋음']['n']
