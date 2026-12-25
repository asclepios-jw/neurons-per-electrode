"""정답과 견주기. 한 줄 = 한 번의 분류 결과."""
import numpy as np
from spikeinterface.comparison import compare_sorter_to_ground_truth
FOUND, WEAK = .8, .2

def classify(A, match):
    """A: 일치도 표(정답 × 찾은 묶음), match: 정답마다 짝지은 묶음(-1은 없음).
    묶음 = found(짝이고 0.8 이상) / invented(어느 정답과도 0.2 미만) / merged(정답 둘 이상과 0.2 이상) / partial(나머지: 일부만 맞거나 쪼개진 것)"""
    good = {int(j) for i, j in enumerate(match) if j >= 0 and A[i, j] >= FOUND}
    out = []
    for j in range(A.shape[1]):
        c = A[:, j]
        out.append('found' if j in good else 'invented' if not len(c) or c.max() < WEAK else 'merged' if (c >= WEAK).sum() >= 2 else 'partial')
    return out

def score(truth, got):
    """정답 뉴런마다 정확도 = 맞은 수 / (맞은 수 + 놓친 수 + 잘못 넣은 수). 0.4 ms 안이면 같은 스파이크. 일대일 짝."""
    n = len(truth.unit_ids)
    if not len(got.unit_ids) or not got.count_total_num_spikes(): return dict(acc=[0.] * n, rec=[0.] * n, prec=[0.] * n, match=[-1] * n, kinds=[])
    c = compare_sorter_to_ground_truth(truth, got, exhaustive_gt=True, delta_time=.4, match_score=.5)
    p = c.get_performance(); A = c.agreement_scores.reindex(index=truth.unit_ids, columns=got.unit_ids).values
    ids = list(got.unit_ids); m = [ids.index(x) if x in ids else -1 for x in c.hungarian_match_12.reindex(truth.unit_ids).values]
    f = lambda k: [round(float(v), 4) for v in p[k].fillna(0).values]
    return dict(acc=f('accuracy'), rec=f('recall'), prec=f('precision'), match=m, kinds=classify(A, m))
