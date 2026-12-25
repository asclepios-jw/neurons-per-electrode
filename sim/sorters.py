"""분류기 부르기. CPU 1스레드, 씨앗 고정. 전극 32개일 때만 켜지는 공통 기준 빼기(CMR)는 꺼서 전극 수와 섞이지 않게 한다."""
import copy, shutil, warnings, numpy as np
import spikeinterface.preprocessing as pre, spikeinterface.sorters as ss
from spikeinterface.core import NumpySorting, Templates, estimate_templates, get_noise_levels
warnings.filterwarnings('ignore')
JOB = dict(n_jobs=1, chunk_duration='1s', progress_bar=False)

def params(name, variant='main'):
    if name == 'mountainsort5': return dict(whitening_seed=42)      # 나머지는 기본값(대역 필터 300~6000 Hz와 백색화를 스스로 한다)
    p = copy.deepcopy(ss.get_default_sorter_params(name)); p['job_kwargs'] = dict(JOB); p['seed'] = 43 if variant == 'seed43' else 42
    if name == 'spykingcircus2':
        if variant != 'cmr': p['apply_preprocessing'] = False      # 대역 필터는 밖에서 같은 값으로 건다
        if variant == 'thr4': p['detection']['method_kwargs']['detect_threshold'] = 4; p['cleaning']['min_snr'] = 3
    else:
        p['cache_preprocessing_mode'] = 'memory'
        if variant != 'cmr': p['preprocessing_dict'] = {'bandpass_filter': dict(freq_min=150., freq_max=6000., ftype='bessel', filter_order=2, dtype='float32')}
        if variant == 'thr4': p['detect_threshold'] = 4.; p['template_min_snr_ptp'] = 2.5
        if variant == 'motion': p['apply_motion_correction'] = True
    return p

def run(name, rec, folder, variant='main'):
    b = str(folder) + '_rec'
    for f in (folder, b): shutil.rmtree(f, ignore_errors=True)
    r = rec = rec.save(folder=b, **JOB)      # 분류기는 파일에 있는 기록만 받는다
    if name == 'spykingcircus2' and variant != 'cmr': r = pre.bandpass_filter(rec, freq_min=150, freq_max=7000, ftype='bessel', filter_order=2, dtype='float32')
    try:
        s = ss.run_sorter(name, r, folder=folder, remove_existing_folder=True, delete_output_folder=False, verbose=False, raise_error=True, **params(name, variant))
        v = s.to_spike_vector(); return NumpySorting.from_samples_and_labels(v['sample_index'].copy(), v['unit_index'].copy(), rec.sampling_frequency, unit_ids=np.arange(len(s.unit_ids)))
    finally:
        for f in (folder, b): shutil.rmtree(f, ignore_errors=True)

def oracle(rec, truth):
    """정답 스파이크로 평균한 파형을 알려 준 채 시각만 찾게 한다. 나누기(clustering) 단계가 없는 참고선."""
    from spikeinterface.sortingcomponents.matching import find_spikes_from_templates
    r = pre.bandpass_filter(rec, freq_min=150, freq_max=7000, ftype='bessel', filter_order=2, dtype='float32')
    r = pre.whiten(r, mode='local', dtype='float32', seed=42).save(format='memory', **JOB)
    keep = [u for u in truth.unit_ids if truth.get_unit_spike_train(u).size > 0]
    truth = truth.select_units(keep); fs = rec.sampling_frequency; nb, na = int(.0005 * fs), int(.0015 * fs)
    T = estimate_templates(r, truth.to_spike_vector(), truth.unit_ids, nb, na, operator='average', return_in_uV=False, **JOB)
    tp = Templates(T.astype('float32'), fs, nb, is_in_uV=False, channel_ids=r.channel_ids, unit_ids=truth.unit_ids, probe=r.get_probe())
    from spikeinterface.core import compute_sparsity
    nl = get_noise_levels(r, return_in_uV=False, random_slices_kwargs=dict(seed=42), **JOB)
    tp = tp.to_sparse(compute_sparsity(tp, method='radius', radius_um=100., peak_sign='neg', amplitude_mode='extremum'))
    sp = find_spikes_from_templates(r, tp, method='circus-omp', job_kwargs=JOB)
    return NumpySorting.from_samples_and_labels(sp['sample_index'], sp['cluster_index'], fs, unit_ids=np.arange(len(keep)))
