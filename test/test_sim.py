"""핵심 함수 확인: .venv/bin/python -m pytest -q test"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent.parent / 'sim'))
import numpy as np, pytest
import world as W, run, score as K
from spikeinterface.core import NumpySorting
@pytest.fixture(scope='module')
def w(): return W.World(900, dur=8.)

def test_layouts():
    y = {k: np.array(v) * W.PITCH for k, v in W.LAYOUTS.items()}
    assert [len(y[k]) for k in ('D32', 'S16', 'S8', 'S4', 'N16', 'N8', 'N4', 'C1')] == [32, 16, 8, 4, 16, 8, 4, 1]
    assert all(np.all(np.diff(y[k]) == 20) for k in ('D32', 'N16', 'N8', 'N4'))
    assert [np.unique(np.diff(y[k])).tolist() for k in ('S16', 'S8', 'S4')] == [[40], [80], [160]]
    assert all(abs(y[k].mean() - 310) <= 20 for k in y)                 # 모두 가운데
    assert set(W.LAYOUTS['S4']) <= set(range(32)) and y['S4'][-1] - y['S4'][0] > y['N16'][-1] - y['N16'][0]

def test_same_seed_same_world(w):
    v = W.World(900, dur=8.); assert np.array_equal(v.t, w.t) and np.array_equal(v.noise, w.noise) and np.array_equal(v.clean('still'), w.clean('still'))
    assert not np.array_equal(W.make_units(901)[0], w.pos)

def test_paired_recordings(w):
    c = w.clean('still'); full = w.recording(c, 'D32', 10).get_traces()
    for l, idx in W.LAYOUTS.items():
        r = w.recording(c, l, 10); assert np.array_equal(r.get_traces(), full[:, idx]); assert np.allclose(r.get_channel_locations()[:, 1], np.array(idx) * 20)
    assert np.allclose(w.recording(c, 'D32', 20).get_traces() - c, 2 * (full - c), atol=1e-3)

def test_noise_level(w): assert abs(w.noise.std() - 1) < .02

def test_injection(w):
    """떼어 놓인 스파이크 자리에 그 뉴런의 파형이 그대로 있다"""
    c = w.clean('still'); L = w.bank.shape[2]; gap = np.diff(w.t); i = next(i for i in range(1, len(w.t) - 1) if gap[i - 1] > L and gap[i] > L)
    a = w.t[i] - w.nb; assert np.allclose(c[a:a + L], w.bank[15, w.u[i]] * w.gain[i], atol=1e-3)

def test_drift(w):
    t = np.linspace(0, 80, 8001); d = W.displacement(t); assert abs(d.max() - 15) < .01 and abs(d.min() + 15) < .01 and d[0] == 0 and np.abs(np.diff(d)).max() < .01
    assert np.allclose(w.bank[15 + 7], W.templates_at(w.pos, w.params, 7.)) and w.clean('drift').shape == w.clean('still').shape

def test_features(w):
    f = w.features('D32', 10); g = w.features('S8', 20); assert np.all(g['snr'] * 2 <= f['snr'] + 1e-6) and np.all(f['near'] > 15) and f['inside'].all()
    i = 3; j = np.argsort(np.linalg.norm(w.pos - w.pos[i], axis=1))[1]; assert np.isclose(f['near'][i], np.linalg.norm(w.pos[i] - w.pos[j]))

def test_treat(w):
    T, a, k = run.treat(w, 'rate'); on = np.isin(w.u, T); assert len(T) == 10 and k[~on].all() and .1 < k[on].mean() < .4 and (a == 1).all()
    T2, a, k = run.treat(w, 'amp'); assert np.array_equal(T, T2) and k.all() and np.all(a[T] == .5) and a.sum() == 15
    _, a, k = run.treat(w, 'near'); assert not k[on].any() and k[~on].all()

def test_classify():
    A = np.array([[.9, 0, .1, .3, 0], [0, .6, 0, .3, .1]]); assert K.classify(A, [0, 1]) == ['found', 'partial', 'invented', 'merged', 'invented']

def test_score():
    r = np.random.default_rng(0); t = np.sort(r.choice(29000, 200, replace=False)) * 100 + 500; u = np.arange(200) % 2
    mk = lambda t, u, n: NumpySorting.from_samples_and_labels(t, u, W.FS, unit_ids=np.arange(n)); gt = mk(t, u, 2)
    s = K.score(gt, mk(t, 1 - u, 2)); assert s['acc'] == [1, 1] and s['match'] == [1, 0] and s['kinds'] == ['found'] * 2
    s = K.score(gt, mk(t[u == 0], u[u == 0], 1)); assert s['acc'] == [1, 0]                         # 하나만 찾음
    k = u == 0; k[np.flatnonzero(k)[:30]] = False; s = K.score(gt, mk(t[k], u[k], 1)); assert np.isclose(s['acc'][0], .7) and s['kinds'] == ['partial']
    s = K.score(gt, mk(t, u * 0, 1)); assert s['kinds'] == ['merged'] and max(s['acc']) <= .5         # 둘을 하나로 합침
    s = K.score(gt, mk(np.r_[t, t[:60] + 40], np.r_[u, np.full(60, 2)], 3)); assert s['kinds'][2] == 'invented' and s['acc'] == [1, 1]
