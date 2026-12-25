"""분석이 아는 답을 되찾는지, 원자료가 계획대로 다 있고 짝이 맞는지"""
import sys, json; from pathlib import Path; R = Path(__file__).parent.parent; sys.path[:0] = [str(R / 'sim'), str(R / 'tools')]
import numpy as np, analyze as A, run, world as W

def test_ci():
    c = A.ci([1, 2, 3, 4]); assert c['mean'] == 2.5 and np.isclose(c['hi'] - 2.5, 3.1824 * np.std([1, 2, 3, 4], ddof=1) / 2, atol=1e-2)

def test_regression_finds_the_cause():
    """놓침을 첫 특징만으로 정하고, 둘째는 첫째와 닮게만 만든다. 따로 보면 둘 다 관계가 있지만 함께 넣으면 첫째만 남아야 한다"""
    r = np.random.default_rng(0); n = 1600; a = r.normal(size=n); b = .7 * a + .7 * r.normal(size=n); y = (r.random(n) < 1 / (1 + np.exp(-2 * a))).astype(int); g = np.repeat(np.arange(8), n // 8)
    assert A.roc_auc_score(y, b) > .6; p, q = A.cluster(np.c_[a, b], y, g, n=200); assert p['lo'] > 3 and q['lo'] < 1.3 and .7 < q['odds'] < 1.4

def test_raw_is_complete_and_paired():
    D, U = A.load(); assert sorted(U) == list(range(1, 9)) and len(D) == len(run.plan()) * 8
    for s in U:
        for j in run.plan(): r = D[(s, *j)]; assert len(r['acc']) == 20 and all(0 <= a <= 1 for a in r['acc']) and sum(k == 'found' for k in r['kinds']) == sum(a >= .8 for a in r['acc'])
        pos, _, _ = W.make_units(s); assert np.allclose(pos, U[s]['pos'], atol=.01)
        for l in W.LAYOUTS: assert np.allclose(np.array(U[s][f'{l}|5']['snr']), 4 * np.array(U[s][f'{l}|20']['snr']), atol=2e-3)   # 같은 뉴런, 잡음만 4배
        for k in ('rate', 'amp', 'near'):
            T = {tuple(D[(s, *j)]['treated']) for j in run.plan() if j[6] == k}; assert len(T) == 1 and len(next(iter(T))) == 10

def test_summary_matches_raw():
    D, _ = A.load(); o = json.loads((R / 'results/summary.json').read_text()); assert o['grid']['tridesclous2|S8|10|still']['found']['each'] == [sum(a >= .8 for a in D[(s, 'main', 'S8', 10, 'still', 'tridesclous2', 'main', '')]['acc']) for s in range(1, 9)]
