"""정답을 아는 가상 신경 기록. 씨앗 하나 = 뉴런 20개의 자리, 파형, 스파이크 시각과 바탕 잡음 한 벌.
전극 배치, 잡음 크기, 밀림은 모두 이 한 벌에서 잘라 내거나 곱해서 만든다(짝지은 비교)."""
import numpy as np
from probeinterface import Probe
from spikeinterface.core import NumpyRecording, NumpySorting, generate_sorting, generate_templates
from spikeinterface.generation import generate_noise

FS, N_CH, PITCH, N_UNITS, DUR = 30000., 32, 20., 20, 120.
MS_BEFORE, MS_AFTER = 1.5, 3.0
DRIFT_UM, DRIFT_PERIOD = 15., 80.      # 위아래 ±15 µm, 톱니 한 번 왕복에 80초
STEPS = np.arange(-DRIFT_UM, DRIFT_UM + 1)
NOISES, DRIFTS = (5, 10, 20), ('still', 'drift')
# 이름 -> 32개 가운데 쓰는 전극. S = 같은 범위에서 드문드문, N = 간격 20 µm 그대로 두고 가운데로 좁힘
LAYOUTS = {'D32': list(range(32)),
           'S16': list(range(1, 32, 2)), 'S8': list(range(2, 32, 4)), 'S4': list(range(4, 32, 8)),
           'N16': list(range(8, 24)), 'N8': list(range(12, 20)), 'N4': list(range(14, 18)), 'C1': [16]}

def make_probe(idx=None):
    p = Probe(ndim=2, si_units='um')
    y = np.arange(N_CH)[list(range(N_CH)) if idx is None else idx] * PITCH
    p.set_contacts(np.c_[np.zeros(len(y)), y], shapes='circle', shape_params={'radius': 6})
    p.set_device_channel_indices(np.arange(len(y)))
    return p

def displacement(t):
    """시각(초) -> 밀린 거리(µm). 0에서 시작하는 삼각파."""
    ph = (np.asarray(t) / DRIFT_PERIOD) % 1.
    return DRIFT_UM * np.where(ph < .25, 4 * ph, np.where(ph < .75, 2 - 4 * ph, 4 * ph - 4))

def make_units(seed):
    r = np.random.default_rng([seed, 1]); L = (N_CH - 1) * PITCH; pos = []
    while len(pos) < N_UNITS:          # 서로 15 µm 넘게 떨어뜨린다
        q = np.array([r.uniform(-35, 35), r.uniform(0, L), r.uniform(5, 45)])
        if all(np.linalg.norm(q - p) > 15 for p in pos): pos.append(q)
    pos = np.array(pos); pos = pos[np.argsort(pos[:, 1])]
    u = lambda a, b: r.uniform(a, b, N_UNITS)
    params = dict(alpha=u(150, 500), depolarization_ms=u(.09, .14), repolarization_ms=u(.5, .8), recovery_ms=u(1., 1.5),
                  positive_amplitude=u(.05, .15), smooth_ms=u(.03, .07), spatial_decay=u(20, 40), propagation_speed=u(250, 350),
                  ellipse_shrink=u(.4, 1), ellipse_angle=u(0, 2 * np.pi))
    rate = np.clip(np.exp(r.normal(np.log(3), .9, N_UNITS)), .3, 20)
    return pos, params, rate

def templates_at(pos, params, dy=0.):
    p = pos.copy(); p[:, 1] += dy
    ch = np.c_[np.zeros(N_CH), np.arange(N_CH) * PITCH]
    return generate_templates(ch, p, FS, MS_BEFORE, MS_AFTER, seed=0, unit_params=params, mode='ellipsoid')

class World:
    def __init__(self, seed, dur=DUR):
        self.seed, self.dur, self.n = seed, dur, int(dur * FS)
        self.pos, self.params, self.rate = make_units(seed)
        self.nb = int(MS_BEFORE * FS / 1000)
        self.bank = np.stack([templates_at(self.pos, self.params, d) for d in STEPS]).astype('float32')
        s = generate_sorting(num_units=N_UNITS, sampling_frequency=FS, durations=[dur], firing_rates=self.rate,
                             refractory_period_ms=4., seed=seed).to_spike_vector()
        w = self.bank.shape[2]; keep = (s['sample_index'] > w) & (s['sample_index'] < self.n - w); s = s[keep]
        self.t, self.u = s['sample_index'].astype('int64'), s['unit_index'].astype('int64')
        self.gain = np.random.default_rng([seed, 2]).normal(1, .05, len(self.t)).astype('float32')
        self._noise = None
    @property
    def noise(self):                   # 크기 1인 바탕 잡음(가까운 전극끼리 닮음). 잡음 조건은 여기에 5, 10, 20을 곱한다
        if self._noise is None:
            self._noise = generate_noise(make_probe(), FS, [self.dur], noise_levels=1., spatial_decay=25., seed=self.seed).get_traces().astype('float32')
        return self._noise
    def clean(self, drift, amp=None, keep=None):
        """amp: 뉴런별 크기 배수, keep: 남길 스파이크. 개입 실험에서만 쓴다."""
        x = np.zeros((self.n, N_CH), 'float32'); w = self.bank.shape[2]
        d = np.round(displacement(self.t / FS)).astype(int) + int(DRIFT_UM) if drift == 'drift' else np.full(len(self.t), int(DRIFT_UM))
        for i in (range(len(self.t)) if keep is None else np.flatnonzero(keep)):
            a = self.t[i] - self.nb; k = self.u[i]
            x[a:a + w] += self.bank[d[i], k] * (self.gain[i] * (1. if amp is None else amp[k]))
        return x
    def recording(self, clean, layout, noise):
        idx = LAYOUTS[layout]
        r = NumpyRecording([clean[:, idx] + noise * self.noise[:, idx]], FS, channel_ids=[str(i) for i in idx])
        r.set_probe(make_probe(idx)); r.set_channel_gains(1.); r.set_channel_offsets(0.)
        return r
    def sorting(self, keep=None):
        k = slice(None) if keep is None else keep
        return NumpySorting.from_samples_and_labels(self.t[k], self.u[k], FS, unit_ids=np.arange(N_UNITS))
    def features(self, layout, noise, amp=None):
        """뉴런마다: 신호 대 잡음비, 발화율, 가장 가까운 이웃까지의 거리, 가장 닮은 이웃과의 파형 닮음, 전극 범위 안인지."""
        idx = LAYOUTS[layout]; T = self.bank[int(DRIFT_UM)][:, :, idx] * (1. if amp is None else np.asarray(amp)[:, None, None])
        snr = -T.min(axis=(1, 2)) / noise
        D = np.linalg.norm(self.pos[:, None] - self.pos[None], axis=2); np.fill_diagonal(D, np.inf)
        F = T.reshape(N_UNITS, -1); G = F @ F.T; n = np.sqrt(np.diag(G)); C = G / np.outer(n, n); np.fill_diagonal(C, -1)
        y = np.array(idx) * PITCH; half = 10. if len(idx) == 1 else (y[1] - y[0]) / 2
        return dict(snr=snr, rate=np.bincount(self.u, minlength=N_UNITS) / self.dur, near=D.min(1), alike=C.max(1),
                    inside=(self.pos[:, 1] >= y[0] - half) & (self.pos[:, 1] <= y[-1] + half))
