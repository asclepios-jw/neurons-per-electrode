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
        assert len(p) == int(k[-2:]) and abs(p[:, 1].mean() - 310) < 1e-6; D = np.linalg.norm(p[:, None] - p[None], axis=2) + 1e9 * np.eye(len(p)); assert D.min() > 19.9 - (0 if 'x' in k else 0)

@pytest.mark.parametrize('v', [v for v in M.EXP if (R / f'results/{v}/summary.json').exists()])
def test_raw_complete(v):
    for s in range(1, 9):
        J = [tuple(json.loads(l)['job']) for l in (R / f'results/{v}/raw/seed_{s:02d}.jsonl').read_text().splitlines()]; assert sorted(J) == sorted(M.EXP[v].plan())
@pytest.mark.parametrize('v', [v for v in M.EXP if (R / f'results/{v}/summary.json').exists()])
def test_summary_matches_raw(v):
    o = json.loads((R / f'results/{v}/summary.json').read_text())['cells']; n = 0
    for s in range(1, 9):
        for l in (R / f'results/{v}/raw/seed_{s:02d}.jsonl').read_text().splitlines():
            r = json.loads(l); c = o.get('|'.join(r['job'][:3] if r['job'][3] == 'main' else [r['job'][0] + '+' + r['job'][3], *r['job'][1:3]]))
            if c: n += 1; assert c['found'][s - 1] == sum(a >= .8 for a in r['acc'])
    assert n
