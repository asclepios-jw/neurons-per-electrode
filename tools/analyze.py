"""results/raw/*.jsonl -> results/summary.json, results/표.md. 계산은 실험계획.md 그대로."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.stats import t as tdist
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
R = Path(__file__).resolve().parent.parent
SORT, LAY, NOI, DRI = ('spykingcircus2', 'tridesclous2', 'oracle'), ('D32', 'S16', 'S8', 'S4', 'N16', 'N8', 'N4', 'C1'), (5, 10, 20), ('still', 'drift')
KINDS = ('invented', 'merged', 'partial')

def load(d=R / 'results/raw'):
    rows = [json.loads(l) for f in sorted(d.glob('seed_*.jsonl')) for l in f.read_text().splitlines()]
    return {(r['seed'], *r['job']): r for r in rows}, {int(f.stem[-2:]): json.loads(f.read_text()) for f in sorted(d.glob('units_*.json'))}
def ci(x):
    x = np.asarray(x, float); m = x.mean(); h = tdist.ppf(.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.nan
    return dict(mean=round(m, 3), lo=round(m - h, 3), hi=round(m + h, 3), each=[round(float(v), 3) for v in x])
def cluster(X, y, g, n=2000, seed=0):
    """표준화한 특징의 회귀 계수(한 표준편차마다 승산비)와 씨앗 단위 부트스트랩 구간"""
    X = (X - X.mean(0)) / X.std(0); fit = lambda i: np.exp(LogisticRegression(C=1e4, max_iter=500).fit(X[i], y[i]).coef_[0])
    b, r, G = fit(np.arange(len(y))), np.random.default_rng(seed), [np.flatnonzero(g == s) for s in np.unique(g)]; B = []
    for _ in range(n):
        i = np.concatenate([G[k] for k in r.integers(len(G), size=len(G))])
        if 0 < y[i].sum() < len(i): B.append(fit(i))
    lo, hi = np.percentile(B, [2.5, 97.5], axis=0); return [dict(odds=round(float(a), 3), lo=round(float(c), 3), hi=round(float(d), 3)) for a, c, d in zip(b, lo, hi)]

def analyze(D, U):
    S = sorted(U); acc = lambda s, *j: np.array(D[(s, *j)]['acc']); num = lambda s, *j, th=.8: int((acc(s, *j) >= th).sum())
    M = lambda l, n, d, k: ('main', l, n, d, k, 'main', '')
    out = dict(seeds=S, runs=len(D), errors=[list(map(str, k)) for k, r in D.items() if r['err']], cpu_hours=round(sum(r['sec'] for r in D.values()) / 3600, 2), grid={}, contrasts={}, look={}, do={}, settings={}, threshold={}, gap={})
    for k in SORT:
        for l in LAY:
            for n in NOI:
                for d in DRI:
                    rs = [D[(s, *M(l, n, d, k))] for s in S]; ins = [np.array(U[s][f'{l}|{n}']['inside'], bool) for s in S]
                    out['grid'][f'{k}|{l}|{n}|{d}'] = dict(found=ci([sum(a >= .8 for a in r['acc']) for r in rs]), inside=[int(i.sum()) for i in ins], inside_found=[int((np.array(r['acc']) >= .8)[i].sum()) for r, i in zip(rs, ins)],
                        **{q: [r['kinds'].count(q) for r in rs] for q in KINDS}, extra=ci([len(r['kinds']) - r['kinds'].count('found') for r in rs]))
        f = lambda l, n, d: np.array([num(s, *M(l, n, d, k)) for s in S])
        C = {'32 − 드문 8': (('D32', 10, 'still'), ('S8', 10, 'still')), '32 − 좁은 8': (('D32', 10, 'still'), ('N8', 10, 'still')), **{f'드문 {a} − 좁은 {a}': ((f'S{a}', 10, 'still'), (f'N{a}', 10, 'still')) for a in (16, 8, 4)},
             '잡음 5 − 잡음 20 (32개)': (('D32', 5, 'still'), ('D32', 20, 'still')), '밀림 없음 − 밀림 (32개)': (('D32', 10, 'still'), ('D32', 10, 'drift'))}
        out['contrasts'][k] = {c: ci(f(*a) - f(*b)) for c, (a, b) in C.items()}
        # 겉보기 관계
        def table(ls, ns):
            X, y, g = [], [], []
            for s in S:
                for l in ls:
                    for n in ns:
                        u = U[s][f'{l}|{n}']; i = np.array(u['inside'], bool); X.append(np.c_[np.log2(np.maximum(u['snr'], 1e-4)), np.log2(np.maximum(u['rate'], 1 / 120)), u['near'], u['alike']][i]); y.append((acc(s, *M(l, n, 'still', k)) >= .8)[i]); g += [s] * i.sum()
            return np.concatenate(X), np.concatenate(y).astype(int), np.array(g)
        for name, ls, ns in (('모든 조건', LAY, NOI), ('32개, 잡음 10', ('D32',), (10,)), ('드문 8개, 잡음 10', ('S8',), (10,))):
            X, y, g = table(ls, ns)
            if y.min() == y.max(): continue
            out['look'][f'{k}|{name}'] = dict(n=len(y), missed=int((1 - y).sum()), auc={q: round(float(roc_auc_score(y, X[:, j] * (-1 if q == 'alike' else 1))), 3) for j, q in enumerate(('snr', 'rate', 'near', 'alike'))}, odds=dict(zip(('snr', 'rate', 'near'), cluster(X[:, :3], y, g))))
        X, y, _ = table(LAY, NOI); e = [0, 4, 6, 8, 12, 16, 1e9]
        out['look'][f'{k}|구간'] = [dict(lo=a, hi=b if b < 1e9 else None, n=int(q.sum()), found=round(float(y[q].mean()), 3) if q.any() else None) for a, b in zip(e, e[1:]) for q in [(2 ** X[:, 0] >= a) & (2 ** X[:, 0] < b)]]
        # 개입: 같은 뉴런의 전후 (찾은 비율)
        for w in ('rate', 'amp', 'near'):
            r = {'treated_before': [], 'treated_after': [], 'other_before': [], 'other_after': []}
            for s in S:
                a = D[(s, 'do', 'S8', 10, 'still', k, 'main', w)]; T = np.isin(np.arange(20), a['treated']); b = acc(s, *M('S8', 10, 'still', k)) >= .8; c = np.array(a['acc']) >= .8
                for q, m in (('treated', T), ('other', ~T)): r[q + '_before'].append(int(b[m].sum())); r[q + '_after'].append(int(c[m].sum()))
            r['diff'] = ci(np.subtract(r['other_after' if w == 'near' else 'treated_after'], r['other_before' if w == 'near' else 'treated_before'])); r['other_diff'] = ci(np.subtract(r['other_after'], r['other_before'])); out['do'][f'{k}|{w}'] = r
        for th in (.6, .7, .8, .9): out['threshold'][f'{k}|{th}'] = {f'{l}|{n}|{d}': round(float(np.mean([num(s, *M(l, n, d, k), th=th) for s in S])), 2) for l in LAY for n in NOI for d in DRI}
        if k != 'oracle':   # 참고선은 찾았는데 분류기가 놓친 뉴런
            out['gap'][k] = {f'{l}|{n}|{d}': [int(((acc(s, *M(l, n, d, 'oracle')) >= .8) & (acc(s, *M(l, n, d, k)) < .8)).sum()) for s in S] for l in LAY for n in NOI for d in DRI}
            for l, n, d, v in [('S16', 10, 'drift', 'motion'), ('N16', 10, 'drift', 'motion'), ('S8', 10, 'drift', 'motion'), ('D32', 10, 'drift', 'torch'), ('D32', 20, 'still', 'thr4'), ('S8', 20, 'still', 'thr4'), ('D32', 10, 'still', 'cmr'), ('D32', 10, 'drift', 'motion'), ('D32', 10, 'still', 'seed43'), ('S8', 10, 'still', 'seed43')]:
                tag = 'post' if v == 'torch' or (v == 'motion' and l != 'D32') else 'set'
                if (S[0], tag, l, n, d, k, v, '') not in D: continue
                A, B = [D[(s, *M(l, n, d, k))] for s in S], [D[(s, tag, l, n, d, k, v, '')] for s in S]; F = lambda r: sum(a >= .8 for a in r['acc']); E = lambda r: len(r['kinds']) - r['kinds'].count('found')
                out['settings'][f'{k}|{v}|{l}|{n}|{d}'] = dict(before=[F(r) for r in A], after=[F(r) for r in B], diff=ci([F(b) - F(a) for a, b in zip(A, B)]), extra_before=[E(r) for r in A], extra_after=[E(r) for r in B], flips=[int(((np.array(a['acc']) >= .8) != (np.array(b['acc']) >= .8)).sum()) for a, b in zip(A, B)])
    return out

def table_md(o):
    g = lambda c: f"{c['mean']:.1f} ({c['lo']:.1f}~{c['hi']:.1f})"; L = [f"# 결과 표\n\n`tools/analyze.py`가 만든다. 씨앗 {o['seeds']}, 분류 {o['runs']}번, 계산 {o['cpu_hours']}시간(1스레드 기준), 오류 {len(o['errors'])}번. 괄호는 95% t 구간.\n"]
    for k in SORT:
        L += [f'\n## {k}\n', '찾은 뉴런 수(20개 중)\n', '| 배치 | ' + ' | '.join(f"{n} µV {'밀림' if d == 'drift' else '고정'}" for d in DRI for n in NOI) + ' |', '|---' * 7 + '|'] + [f'| {l} | ' + ' | '.join(g(o['grid'][f'{k}|{l}|{n}|{d}']['found']) for d in DRI for n in NOI) + ' |' for l in LAY]
        L += ['\n찾은 뉴런에 해당하지 않는 묶음 수: 지어낸 것 + 합친 것 + 일부만 맞은 것 (씨앗 평균)\n', '| 배치 | ' + ' | '.join(f"{n} µV {'밀림' if d == 'drift' else '고정'}" for d in DRI for n in NOI) + ' |', '|---' * 7 + '|'] + [f'| {l} | ' + ' | '.join(' + '.join(f"{np.mean(o['grid'][f'{k}|{l}|{n}|{d}'][q]):.1f}" for q in KINDS) for d in DRI for n in NOI) + ' |' for l in LAY]
        L += ['\n미리 정한 비교\n', '| 비교 | 차이 | 씨앗별 |', '|---|---|---|'] + [f"| {c} | {g(v)} | {', '.join(f'{x:+.0f}' for x in v['each'])} |" for c, v in o['contrasts'][k].items()]
    return '\n'.join(L) + '\n'

if __name__ == '__main__':
    D, U = load(); o = analyze(D, U); (R / 'results/summary.json').write_text(json.dumps(o, ensure_ascii=False, indent=1)); (R / 'results/표.md').write_text(table_md(o)); print(table_md(o))
    print(json.dumps({k: o[k] for k in ('look', 'do', 'settings')}, ensure_ascii=False, indent=None))
