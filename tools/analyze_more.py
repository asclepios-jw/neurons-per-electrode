"""v2부터의 분석: results/vN/raw → results/vN/summary.json, 표.md, 그리고 화면용 more.js.
.venv/bin/python tools/analyze_more.py v2      그 버전만 다시 계산하고 more.js는 있는 버전을 모두 모은다"""
import json, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / 'sim'), str(R / 'tools')]
import analyze as A
SC, TDC, OR, MS = 'spykingcircus2', 'tridesclous2', 'oracle', 'mountainsort5'; SEEDS = range(1, 9)
NAME = dict(D32='32개', S16='드문 16개', S8='드문 8개', S4='드문 4개', N16='좁은 16개', N8='좁은 8개', N4='좁은 4개', C1='1개', oracle='정답 파형')
def load(v, seeds=SEEDS):
    D = {}
    for s in seeds:
        for l in (R / f'results/{v}/raw/seed_{s:02d}.jsonl').read_text().splitlines(): r = json.loads(l); D[(s, *r['job'])] = r
    return D, {s: json.loads((R / f'results/{v}/raw/info_{s:02d}.json').read_text()) for s in seeds}
V1 = {k: r for k, r in A.load()[0].items()}
def old(s, l, k, n=10, d='still'): return V1[(s, 'main', l, n, d, k, 'main', '')]
F = lambda r: sum(a >= .8 for a in r['acc'])
E = lambda r: len(r['kinds']) - r['kinds'].count('found')
def cell(rs): return dict(found=[F(r) for r in rs], extra=[E(r) for r in rs], kinds={q: [r['kinds'].count(q) for r in rs] for q in A.KINDS}, err=sum(bool(r['err']) for r in rs))
g = lambda c: f"{c['mean']:+.1f} ({c['lo']:+.1f}~{c['hi']:+.1f})"
m1 = lambda x: f'{np.floor(np.mean(x) * 10 + .5 + 1e-9) / 10:.1f}'      # 화면(toFixed)과 같게 반올림

def grid(D, conds, lays, sorts, base=True, seeds=SEEDS):
    o = {}
    for k in sorts:
        for l in lays:
            if base: o[f'v1|{l}|{k}'] = cell([old(s, l, k) for s in seeds])
            for c in conds: o[f'{c}|{l}|{k}'] = cell([D[(s, c, l, k, 'main')] for s in seeds])
    return o
def diff(G, a, b, what='found'): return A.ci(np.subtract(G[a][what], G[b][what]))
def md(title, G, conds, lays, sorts, label, D):
    L = [f'# {title}\n\n`tools/analyze_more.py`가 만든다. 씨앗 8개 평균. 괄호는 95% t 구간. 이 모의실험에만 해당한다.\n', '| 방법 | 배치 | ' + ' | '.join(label[c] for c in conds) + ' |', '|---' * (2 + len(conds)) + '|']
    L += [f'| {k} | {NAME.get(l, l)} | ' + ' | '.join(f"{m1(G[f'{c}|{l}|{k}']['found'])} (안 맞는 묶음 {m1(G[f'{c}|{l}|{k}']['extra'])})" for c in conds) + ' |' for k in sorts for l in lays]
    L += ['\n| 비교 | 찾은 수 차이 | 씨앗별 | 안 맞는 묶음 차이 |', '|---|---|---|---|'] + [f"| {n} | {g(d['found'])} | {', '.join(f'{x:+.0f}' for x in d['found']['each'])} | {g(d['extra'])} |" for n, d in D.items()]
    return '\n'.join(L) + '\n'
def contrasts(G, pairs, lays, sorts, label): return {f'{k}, {NAME.get(l, l)}: {label[a]} − {label[b]}': {q: diff(G, f'{a}|{l}|{k}', f'{b}|{l}|{k}', q) for q in ('found', 'extra')} for a, b in pairs for k in sorts for l in lays}

def v2():
    D, I = load('v2'); lab = dict(v1='잡음 10만', gauss='고른 잡음을 더함', hum='웅성거림을 더함'); L, S = ('D32', 'S16', 'S8', 'N8'), (SC, TDC, OR); G = grid(D, ('gauss', 'hum'), L, S); C = contrasts(G, (('hum', 'gauss'), ('hum', 'v1')), L, S, lab)
    far = {f'{l}|{k}': [int(sum(q != 'found' and a >= .2 for q, a in zip(D[(s, 'hum', l, k, 'main')]['kinds'], D[(s, 'hum', l, k, 'main')]['far']))) for s in SEEDS] for l in L for k in (SC, TDC)}
    peak = np.concatenate([I[s]['far_peak'] for s in SEEDS]); info = dict(rms_base=round(float(np.mean([I[s]['rms_base'] for s in SEEDS])), 2), rms_hum=round(float(np.mean([I[s]['rms_hum'] for s in SEEDS])), 2), peak_median=round(float(np.median(peak)), 1), peak_max=float(peak.max()))
    t = md('v2 먼 곳 뉴런의 웅성거림', G, ('v1', 'gauss', 'hum'), L, S, lab, C) + '\n먼 뉴런 하나와 일치도 0.2 이상인 안 맞는 묶음(씨앗 평균): ' + ', '.join(f'{k} {m1(v)}' for k, v in far.items()) + f'\n\n세기 {info}\n'
    return dict(cells=G, contrasts=C, far=far, info=info), t

def v3():
    D, I = load('v3'); lab = dict(v1='버스트 없음', same='버스트, 크기 그대로', flat='고르게 작아짐', shrink='이어 쏠수록 작아짐'); c3, L, S = ('same', 'flat', 'shrink'), ('D32', 'S16', 'S8'), (SC, TDC, OR); G = {}; Q = {}
    for k in S:
        for l in L:
            for c in ('v1',) + c3:
                rs = [old(s, l, k) if c == 'v1' else D[(s, c, l, k, 'main')] for s in SEEDS]; T = [np.array(I[s]['burst']) for s in SEEDS]; O = [np.setdiff1d(np.arange(20), t) for t in T]; a = lambda q: [np.array(r[q]) for r in rs]
                G[f'{c}|{l}|{k}'] = dict(cell(rs), burst=[int((x[t] >= .8).sum()) for x, t in zip(a('acc'), T)], other=[int((x[t] >= .8).sum()) for x, t in zip(a('acc'), O)])
                Q[f'{c}|{l}|{k}'] = dict(rec=round(float(np.mean([x[t].mean() for x, t in zip(a('rec'), T)])), 3), prec=round(float(np.mean([x[t][p[t] > 0].mean() for x, p, t in zip(a('prec'), a('rec'), T) if (p[t] > 0).any()])), 3))
    C = {f'{k}, {NAME[l]}: {lab[a]} − {lab[b]}': {q: diff(G, f'{a}|{l}|{k}', f'{b}|{l}|{k}', q) for q in ('burst', 'other', 'extra')} for a, b in (('shrink', 'flat'), ('shrink', 'same'), ('flat', 'same')) for k in S for l in L}
    pool = {f'{k}|{a}-{b}': A.ci(np.mean([np.subtract(G[f'{a}|{l}|{k}']['burst'], G[f'{b}|{l}|{k}']['burst']) for l in L], 0)) for a, b in (('shrink', 'flat'), ('shrink', 'same')) for k in S}
    t = '# v3 이어 쏠 때 작아지는 파형\n\n`tools/analyze_more.py`가 만든다. 씨앗 8개 평균, 괄호는 95% t 구간. 버스트로 바꾼 뉴런 10개 중 찾은 수이다. 이 모의실험에만 해당한다.\n\n| 방법 | 배치 | ' + ' | '.join(lab[c] for c in ('v1',) + c3) + ' |\n|' + '---|' * 6 + '\n'
    t += ''.join(f'| {k} | {NAME[l]} | ' + ' | '.join(f"{m1(G[f'{c}|{l}|{k}']['burst'])}, 나머지 10개 중 {m1(G[f'{c}|{l}|{k}']['other'])}, 안 맞는 묶음 {m1(G[f'{c}|{l}|{k}']['extra'])}" for c in ('v1',) + c3) + ' |\n' for k in S for l in L)
    t += '\n| 비교 | 버스트 뉴런 | 씨앗별 | 바꾸지 않은 뉴런 | 안 맞는 묶음 |\n|---|---|---|---|---|\n' + ''.join(f"| {n} | {g(d['burst'])} | {', '.join(f'{x:+.0f}' for x in d['burst']['each'])} | {g(d['other'])} | {g(d['extra'])} |\n" for n, d in C.items())
    t += '\n세 배치 평균의 차이: ' + ', '.join(f'{k} {g(v)}' for k, v in pool.items()) + '\n\n버스트 뉴런의 재현율(놓치지 않은 몫)과 짝지은 묶음의 정밀도(섞이지 않은 몫)\n\n| 조건 | 재현율 | 정밀도 |\n|---|---|---|\n' + ''.join(f"| {k} | {v['rec']} | {v['prec']} |\n" for k, v in Q.items())
    return dict(cells=G, contrasts=C, pool=pool, quality=Q, info=dict(size=np.mean([I[s]['size'] for s in SEEDS], 0).round(3).tolist(), small=round(float(np.mean([I[s]['small'] for s in SEEDS])), 3))), t

def v4():
    D, I = load('v4'); T = lambda s, l, v: old(s, l, TDC, 10, 'drift') if v == 'main' else V1[(s, 'set' if l == 'D32' else 'post', l, 10, 'drift', TDC, 'motion', '')]
    G = {}; L = ('D32', 'S16'); lab = dict(still='밀림 없음', small='±5 µm 물결', wave='±15 µm 물결', tilt='위쪽만 ±15 µm', jump='한 번에 30 µm')
    for l in L:
        for c in lab:
            G[f'{c}|{l}|{SC}'] = cell([old(s, l, SC) if c == 'still' else old(s, l, SC, 10, 'drift') if c == 'wave' else D[(s, c, l, SC, 'main')] for s in SEEDS]); G[f'{c}|{l}|{TDC}'] = cell([old(s, l, TDC) if c == 'still' else T(s, l, 'main') if c == 'wave' else D[(s, c, l, TDC, 'main')] for s in SEEDS])
            if c != 'still': G[f'{c}+motion|{l}|{TDC}'] = cell([T(s, l, 'motion') if c == 'wave' else D[(s, c, l, TDC, 'motion')] for s in SEEDS])
    C = {f'{TDC}, {NAME[l]}, {lab[c]}: 보정 켬 − 끔': {q: diff(G, f'{c}+motion|{l}|{TDC}', f'{c}|{l}|{TDC}', q) for q in ('found', 'extra')} for l in L for c in ('small', 'wave', 'tilt', 'jump')}
    C.update({f'{TDC}, {NAME[l]}, {lab[c]}: 보정 켬 − 밀림 없음': {q: diff(G, f'{c}+motion|{l}|{TDC}', f'still|{l}|{TDC}', q) for q in ('found', 'extra')} for l in L for c in ('small', 'wave', 'tilt', 'jump')})
    C.update({f'{k}, {NAME[l]}: {lab[c]} − 밀림 없음': {q: diff(G, f'{c}|{l}|{k}', f'still|{l}|{k}', q) for q in ('found', 'extra')} for k in (SC, TDC) for l in L for c in ('small', 'wave', 'tilt', 'jump')})
    t = '# v4 밀림의 모양\n\n`tools/analyze_more.py`가 만든다. 잡음 10 µV, 씨앗 8개 평균, 괄호는 95% t 구간. ±15 µm 물결과 밀림 없음은 v1의 결과이다. 이 모의실험에만 해당한다.\n\n| 배치 | 밀림 | spykingcircus2 | tridesclous2 | tridesclous2 + 보정 |\n|---|---|---|---|---|\n' + ''.join(f"| {NAME[l]} | {lab[c]} | {m1(G[f'{c}|{l}|{SC}']['found'])} | {m1(G[f'{c}|{l}|{TDC}']['found'])} | {m1(G[f'{c}+motion|{l}|{TDC}']['found']) if c != 'still' else ''} |\n" for l in L for c in lab)
    t += '\n| 비교 | 찾은 수 차이 | 씨앗별 | 안 맞는 묶음 차이 |\n|---|---|---|---|\n' + ''.join(f"| {n} | {g(d['found'])} | {', '.join(f'{x:+.0f}' for x in d['found']['each'])} | {g(d['extra'])} |\n" for n, d in C.items())
    return dict(cells=G, contrasts=C), t

def v5():
    D, I = load('v5'); D2, (D3, I3) = load('v2')[0], load('v3'); G = {}
    lab = dict(v1='잡음 10', gauss='고른 잡음 더함', hum='웅성거림 더함', same='버스트, 크기 그대로', flat='고르게 작아짐', shrink='이어 쏠수록 작아짐', wave='±15 µm 물결')
    def src(s, c, l, k):
        if k == MS: return D[(s, c, l, MS, 'main')]
        return old(s, l, k) if c == 'v1' else old(s, l, k, 10, 'drift') if c == 'wave' else (D2 if c in ('hum', 'gauss') else D3)[(s, c, l, k, 'main')]
    for (c, l, _, _) in sorted({k[1:] for k in D}):
        for k in (SC, TDC, MS):
            G[f'{c}|{l}|{k}'] = cell([src(s, c, l, k) for s in SEEDS])
            if c in ('same', 'flat', 'shrink'): G[f'{c}|{l}|{k}']['burst'] = [int((np.array(src(s, c, l, k)['acc'])[I3[s]['burst']] >= .8).sum()) for s in SEEDS]
    P = [(('v1', 'D32'), ('v1', 'S16')), (('v1', 'S16'), ('v1', 'N16')), (('v1', 'D32'), ('v1', 'S8')), (('hum', 'D32'), ('gauss', 'D32')), (('hum', 'S16'), ('gauss', 'S16')), (('hum', 'S8'), ('gauss', 'S8')), (('shrink', 'D32'), ('flat', 'D32')), (('shrink', 'S16'), ('flat', 'S16')), (('shrink', 'S8'), ('flat', 'S8')), (('wave', 'D32'), ('v1', 'D32')), (('wave', 'S16'), ('v1', 'S16'))]
    C = {f'{lab[a[0]]} {NAME[a[1]]} − {lab[b[0]]} {NAME[b[1]]}': {k: diff(G, f'{a[0]}|{a[1]}|{k}', f'{b[0]}|{b[1]}|{k}', 'burst' if a[0] == 'shrink' else 'found') for k in (SC, TDC, MS)} for a, b in P}
    keys = list(dict.fromkeys('|'.join(k.split('|')[:2]) for k in G)); L = list(NAME); keys.sort(key=lambda q: (list(lab).index(q.split('|')[0]), L.index(q.split('|')[1])))
    anyone = {l: dict(any=[int(np.any([np.array(src(s, 'v1', l, k)['acc']) >= .8 for k in (SC, TDC, MS)], 0).sum()) for s in SEEDS], all=[int(np.all([np.array(src(s, 'v1', l, k)['acc']) >= .8 for k in (SC, TDC, MS)], 0).sum()) for s in SEEDS]) for l in W_LAY}
    t = '# v5 분류기 하나 더 (MountainSort5)\n\n`tools/analyze_more.py`가 만든다. 씨앗 8개 평균, 괄호는 95% t 구간. 이 모의실험에만 해당한다.\n\n| 조건 | 배치 | spykingcircus2 | tridesclous2 | mountainsort5 |\n|---|---|---|---|---|\n' + ''.join(f"| {lab[q.split('|')[0]]} | {NAME[q.split('|')[1]]} | " + ' | '.join(f"{m1(G[f'{q}|{k}']['found'])} (안 맞는 묶음 {m1(G[f'{q}|{k}']['extra'])})" for k in (SC, TDC, MS)) + ' |\n' for q in keys)
    t += '\n찾은 수의 차이. 버스트는 이어 쏘는 뉴런 10개 중에서 센 것이다\n\n| 비교 | spykingcircus2 | tridesclous2 | mountainsort5 |\n|---|---|---|---|\n' + ''.join(f'| {n} | ' + ' | '.join(g(d[k]) for k in (SC, TDC, MS)) + ' |\n' for n, d in C.items())
    t += '\n세 분류기 가운데 하나라도 찾은 뉴런 / 셋 다 찾은 뉴런(잡음 10, 밀림 없음)\n\n| 배치 | 하나라도 | 셋 다 |\n|---|---|---|\n' + ''.join(f"| {NAME[l]} | {m1(v['any'])} | {m1(v['all'])} |\n" for l, v in anyone.items())
    return dict(cells=G, contrasts=C, agree=anyone), t

GNAME = dict(line='1줄', pair='2줄 나란히', zig='엇갈림', tet='넷씩 묶음')
def v6():
    D, I = load('v6'); G = {}; S = (SC, TDC, OR); K = tuple(GNAME)
    for n in (32, 16):
        for s_ in K:
            for k in S: G[f'{s_}|{n}|{k}'] = cell([D[(s, 'still', f'{s_}{n}', k, 'main')] for s in SEEDS])
        if n == 32:
            for s_ in K: G[f'{s_}|drift|{TDC}'] = cell([D[(s, 'wave', f'{s_}32', TDC, 'motion')] for s in SEEDS])
    C = {f"{k}, {n if n != 'drift' else '32'}개{'(밀림 보정)' if n == 'drift' else ''}: {GNAME[a]} − 1줄": {q: diff(G, f'{a}|{n}|{k}', f'line|{n}|{k}', q) for q in ('found', 'extra')} for n in (32, 16, 'drift') for k in (S if n != 'drift' else (TDC,)) for a in K[1:]}
    snr = {f'{a}|{n}': [round(float(np.median([x for s in SEEDS for x in I[s]['snr'][f'{a}{n}']])), 2), round(float(np.mean([np.sum(np.array(I[s]['snr'][f'{a}{n}']) >= 5) for s in SEEDS])), 2)] for n in (32, 16) for a in K}
    t = '# v6 전극을 놓는 모양\n\n`tools/analyze_more.py`가 만든다. 잡음 10 µV, 씨앗 8개 평균, 괄호는 95% t 구간. 이 모의실험에만 해당한다.\n\n| 방법 | 전극 | ' + ' | '.join(GNAME.values()) + ' |\n|---|---|---|---|---|---|\n' + ''.join(f"| {k} | {n if n != 'drift' else '32, 밀림 보정'} | " + ' | '.join(f"{m1(G[f'{a}|{n}|{k}']['found'])} (안 맞는 묶음 {m1(G[f'{a}|{n}|{k}']['extra'])})" for a in K) + ' |\n' for n in (32, 16, 'drift') for k in (S if n != 'drift' else (TDC,)))
    t += '\n| 비교 | 찾은 수 차이 | 씨앗별 | 안 맞는 묶음 차이 |\n|---|---|---|---|\n' + ''.join(f"| {n} | {g(d['found'])} | {', '.join(f'{x:+.0f}' for x in d['found']['each'])} | {g(d['extra'])} |\n" for n, d in C.items()) + '\n가장 큰 전극의 신호 대 잡음비 중앙값과, 그 값이 5 이상인 뉴런 수: ' + ', '.join(f'{k} {v[0]} / {v[1]}' for k, v in snr.items()) + '\n'
    return dict(cells=G, contrasts=C, snr=snr), t

def v7():
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    auc = A.roc_auc_score; X = []
    for s in SEEDS:
        for l in (R / f'results/v7/raw/seed_{s:02d}.jsonl').read_text().splitlines():
            r = json.loads(l); X += [dict(u, seed=s, cond=f'{r["job"][1]}{r["job"][3]}', lay=r['job'][2], sorter=r['job'][4]) for u in r['units']]
    for u in X: u['good'] = u['acc'] >= .8; u['why'] = '좋음' if u['good'] else '섞임' if u['pure'] < .8 <= u['full'] else '놓침' if u['full'] < .8 <= u['pure'] else '둘 다'
    ok = lambda u: (u['isi_violations_ratio'] is None or u['isi_violations_ratio'] < .5) and (u['amplitude_cutoff'] is None or u['amplitude_cutoff'] < .1) and (u['presence_ratio'] or 0) > .9
    CL = dict(still10='잡음 10', still20='잡음 20', drift10='밀림', hum10='웅성거림', shrink10='버스트')
    def rate(U):
        P = [u for u in U if ok(u)]; G = [u for u in U if u['good']]; return dict(n=len(U), good=len(G), passed=len(P), pass_good=sum(u['good'] for u in P), precision=round(sum(u['good'] for u in P) / max(len(P), 1), 3), recall=round(sum(ok(u) for u in G) / max(len(G), 1), 3), base=round(len(G) / max(len(U), 1), 3))
    default = {'모두': rate(X), **{n: rate([u for u in X if u['cond'] == c]) for c, n in CL.items()}, **{NAME[l]: rate([u for u in X if u['lay'] == l]) for l in ('D32', 'S16', 'S8')}, **{k: rate([u for u in X if u['sorter'] == k]) for k in (SC, TDC)}}
    whys = {q: dict(n=sum(u['why'] == q for u in X), passed=sum(u['why'] == q and ok(u) for u in X)) for q in ('좋음', '섞임', '놓침', '둘 다')}
    Q = dict(nn_hit_rate=('이웃 맞힘률', 1), snr=('신호 대 잡음비', 1), d_prime=('d′', 1), silhouette=('실루엣', 1), nn_miss_rate=('이웃 틀림률', -1), sd_ratio=('파형 퍼짐', -1), isi_violations_ratio=('불응기 위반', -1), presence_ratio=('있던 시간', 1), firing_rate=('발화율', 1), amplitude_cutoff=('크기 잘림', -1), amplitude_cv_median=('크기 흔들림', -1))
    y, sd = np.array([u['good'] for u in X]), np.array([u['seed'] for u in X]); rng = np.random.default_rng(0); I = {s: np.flatnonzero(sd == s) for s in SEEDS}; boots = [np.concatenate([I[s] for s in rng.integers(1, 9, 8)]) for _ in range(1000)]; one = {}
    for q, (n, sg) in Q.items():
        v = np.array([np.nan if u[q] is None else sg * u[q] for u in X], float); h = np.isfinite(v); B = [auc(y[b][h[b]], v[b][h[b]]) for b in boots]
        mixed = np.array([u['why'] in ('좋음', '섞임') for u in X]) & h; one[q] = dict(name=n, n=int(h.sum()), auc=round(float(auc(y[h], v[h])), 3), lo=round(float(np.percentile(B, 2.5)), 3), hi=round(float(np.percentile(B, 97.5)), 3), mixed=round(float(auc(y[mixed], v[mixed])), 3))
    f = ['nn_hit_rate', 'nn_miss_rate', 'snr', 'd_prime', 'silhouette', 'sd_ratio', 'isi_violations_ratio', 'presence_ratio', 'firing_rate']; Z = np.array([[0. if u[q] is None else np.log(max(u[q], 1e-3)) if q in ('snr', 'firing_rate', 'sd_ratio') else u[q] for q in f] for u in X], float)
    tr, te = sd <= 4, sd >= 5; m = make_pipeline(StandardScaler(), LogisticRegression(C=1., max_iter=2000)).fit(Z[tr], y[tr]); p = m.predict_proba(Z[te])[:, 1]; best = max((q for q in one if one[q]['n'] == len(X)), key=lambda q: auc(y[tr], [Q[q][1] * u[q] for u, t in zip(X, tr) if t]))
    pick = np.array([Q[best][1] * u[best] for u in X]); base = np.array([ok(u) for u in X])
    def at(score, k): i = np.argsort(-score)[:k]; return round(float(y[te][i].mean()), 3)       # 같은 수만큼 남길 때 좋은 묶음의 비율
    K = int(y[te].sum()); model = dict(train=int(tr.sum()), test=int(te.sum()), test_good=K, auc=round(float(auc(y[te], p)), 3), best=Q[best][0], best_auc=round(float(auc(y[te], pick[te])), 3), top_model=at(p, K), top_best=at(pick[te], K), default_precision=round(float(y[te][base[te]].mean()), 3), default_recall=round(float(base[te][y[te]].mean()), 3), cells={})
    for c, n in CL.items():
        j = np.array([u['cond'] == c for u in X])[te]; model['cells'][n] = dict(auc=round(float(auc(y[te][j], p[j])), 3), best_auc=round(float(auc(y[te][j], pick[te][j])), 3))
    t = f'# v7 정답 없이 쓰는 품질 지표\n\n`tools/analyze_more.py`가 만든다. 묶음 {len(X)}개, 좋은 묶음(정확도 0.8 이상) {int(y.sum())}개. 이 모의실험에만 해당한다.\n\n흔히 쓰는 문턱(ISI 위반 < 0.5, 크기 잘림 < 0.1, 있던 시간 > 0.9)\n\n| 묶음 | 전체 | 거르기 전 좋은 비율 | 통과 | 통과한 것 중 좋은 비율 | 좋은 것 중 통과 |\n|---|---|---|---|---|---|\n' + ''.join(f"| {k} | {v['n']} | {v['base']} | {v['passed']} | {v['precision']} | {v['recall']} |\n" for k, v in default.items())
    t += '\n나쁜 묶음의 까닭과 통과\n\n| 상태 | 묶음 | 통과 |\n|---|---|---|\n' + ''.join(f"| {k} | {v['n']} | {v['passed']} ({v['passed'] / max(v['n'], 1):.0%}) |\n" for k, v in whys.items())
    t += '\n지표 하나로 가려내는 힘(AUC. 0.5는 동전 던지기)\n\n| 지표 | 계산된 묶음 | AUC (95% 구간) | 좋음과 섞임만 |\n|---|---|---|---|\n' + ''.join(f"| {v['name']} | {v['n']} | {v['auc']} ({v['lo']}~{v['hi']}) | {v['mixed']} |\n" for v in sorted(one.values(), key=lambda v: -v['auc'])) + f'\n씨앗 1~4로 배우고 5~8에서 평가: {json.dumps(model, ensure_ascii=False)}\n'
    return dict(cells={}, default=default, whys=whys, one=one, model=model, n=len(X), good=int(y.sum())), t

W_LAY = ('D32', 'S16', 'S8', 'S4', 'N16', 'N8', 'N4', 'C1')
VERS = {k: v for k, v in list(globals().items()) if k[0] == 'v' and k[1:].isdigit()}
if __name__ == '__main__':
    for v in sys.argv[1:]:
        o, t = VERS[v](); (R / f'results/{v}/summary.json').write_text(json.dumps(o, ensure_ascii=False, indent=1)); (R / f'results/{v}/표.md').write_text(t); print(t)
    M = {}
    for v in VERS:
        f = R / f'results/{v}/summary.json'
        if f.exists(): M[v] = json.loads(f.read_text())
    (R / 'more.js').write_text('var MORE=' + json.dumps(M, ensure_ascii=False, separators=(',', ':')) + ';\n'); print('more.js', (R / 'more.js').stat().st_size)
