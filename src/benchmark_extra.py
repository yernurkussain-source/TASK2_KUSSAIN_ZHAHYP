"""Supplementary benchmark at the analysis setting (n = 285, B = 10,000) with stronger baselines.

Added after peer review. Four implementations compute the same paired percentile bootstrap CI
of Spearman's rho on the main sample:

* ``original_loop``   - the original loop (``benchmark.association``): one ``scipy.stats.spearmanr``
                        call per resample, which also validates input and computes a p-value;
* ``lean_loop``       - the same loop with only ``rankdata`` and ``numpy.corrcoef`` per resample;
* ``scipy_bootstrap`` - ``scipy.stats.bootstrap`` (paired, percentile) with a vectorised statistic;
* ``vectorized``      - the proposed ``process_data.spearman_bootstrap``.

Each implementation gets 3 discarded warm-up runs and 20 timed runs; the order rotates between
repetitions. BLAS/OpenMP threads are fixed to 1 and garbage collection runs before every call.
The original loop is also profiled once with cProfile.

    python src/benchmark_extra.py            # about 3 minutes on two logical CPUs
"""
from __future__ import annotations

import os

for _var in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_var, '1')

import cProfile  # noqa: E402
import gc  # noqa: E402
import json  # noqa: E402
import platform  # noqa: E402
import pstats  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import scipy  # noqa: E402
from scipy import stats  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark  # noqa: E402
import process_data as pdm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
B = 10_000
WARMUP, RUNS = 3, 20


def lean_loop(x, y, resamples, seed, min_valid=0.95):
    rng = np.random.default_rng(seed)
    est = []
    for _ in range(resamples):
        idx = rng.integers(0, len(x), len(x))
        xs, ys = x[idx], y[idx]
        if xs.min() == xs.max() or ys.min() == ys.max():
            continue
        est.append(np.corrcoef(stats.rankdata(xs), stats.rankdata(ys))[0, 1])
    if len(est) / resamples < min_valid:
        raise ValueError('Too many degenerate bootstrap resamples')
    return [float(v) for v in np.quantile(est, [0.025, 0.975])]


def _spearman_rows(x, y, axis=-1):
    rx = stats.rankdata(x, axis=axis)
    ry = stats.rankdata(y, axis=axis)
    rx = rx - rx.mean(axis=axis, keepdims=True)
    ry = ry - ry.mean(axis=axis, keepdims=True)
    return (rx * ry).sum(axis=axis) / np.sqrt((rx ** 2).sum(axis=axis) * (ry ** 2).sum(axis=axis))


def scipy_bootstrap(x, y, resamples, seed):
    res = stats.bootstrap((x, y), _spearman_rows, paired=True, vectorized=True, n_resamples=resamples,
                          batch=2000, method='percentile', confidence_level=0.95,
                          random_state=np.random.default_rng(seed))
    return [float(res.confidence_interval.low), float(res.confidence_interval.high)]


def make_impls(x, y, seed):
    cfg = {'seed': seed, 'bootstrap_resamples': B, 'minimum_valid_bootstrap_fraction': 0.95}
    return {
        'original_loop': lambda: benchmark.association(x, y, cfg)['ci95_percentile_bootstrap'],
        'lean_loop': lambda: lean_loop(x, y, B, seed),
        'scipy_bootstrap': lambda: scipy_bootstrap(x, y, B, seed),
        'vectorized': lambda: pdm.spearman_bootstrap(x, y, B, seed)['ci95_percentile_bootstrap'],
    }


def profile_original(x, y, seed) -> dict:
    cfg = {'seed': seed, 'bootstrap_resamples': B, 'minimum_valid_bootstrap_fraction': 0.95}
    prof = cProfile.Profile()
    prof.enable()
    benchmark.association(x, y, cfg)
    prof.disable()
    st = pstats.Stats(prof)
    total = st.total_tt
    cum = {}
    for (fname, _line, func), (_cc, _nc, _tt, ct, _callers) in st.stats.items():
        key = func if func in ('spearmanr', 'rankdata', 'corrcoef') else None
        if key:
            cum[key] = max(cum.get(key, 0.0), ct)
    sp = cum.get('spearmanr', 0.0)
    rk = cum.get('rankdata', 0.0)
    return {'total_s': total, 'spearmanr_cumulative_s': sp, 'rankdata_cumulative_s': rk,
            'share_in_spearmanr': sp / total, 'share_in_rankdata': rk / total,
            'share_spearmanr_overhead_beyond_ranking': (sp - rk) / total}


def main():
    cfg = pdm.load_config(ROOT / 'configs' / 'research.yaml')
    seed = cfg['seed']
    df = pd.read_csv(ROOT / cfg['processed']['main'])
    x = df['ai_frequency'].to_numpy()
    y = df['ups_total'].to_numpy()
    impls = make_impls(x, y, seed)
    names = list(impls)
    log = []
    for phase, reps in (('warmup', WARMUP), ('benchmark', RUNS)):
        for rep in range(reps):
            order = names[rep % len(names):] + names[:rep % len(names)]
            for name in order:
                gc.collect()
                t0 = time.perf_counter_ns()
                ci = impls[name]()
                t1 = time.perf_counter_ns()
                log.append({'phase': phase, 'rep': rep, 'implementation': name, 'n_records': int(len(x)),
                            'bootstrap_resamples': B, 'latency_ms': (t1 - t0) / 1e6,
                            'ci_low': ci[0], 'ci_high': ci[1]})
            print(f'{phase} {rep + 1}/{reps}', flush=True)
    raw_dir = ROOT / 'data' / 'raw'
    with open(raw_dir / 'benchmark_b10000.jsonl', 'w', encoding='utf-8') as f:
        for rec in log:
            f.write(json.dumps(rec) + '\n')

    bench = pd.DataFrame([r for r in log if r['phase'] == 'benchmark'])
    rng = np.random.default_rng(seed)
    base_p50 = bench.loc[bench['implementation'] == 'vectorized', 'latency_ms'].to_numpy()
    rows = []
    for name in names:
        v = bench.loc[bench['implementation'] == name, 'latency_ms'].to_numpy()
        lo, hi = pdm.bootstrap_ci(v, np.median, 10_000, rng)
        ia = rng.integers(0, len(v), (10_000, len(v)))
        ib = rng.integers(0, len(base_p50), (10_000, len(base_p50)))
        ratio = np.median(v[ia], axis=1) / np.median(base_p50[ib], axis=1)
        ci = bench.loc[bench['implementation'] == name, ['ci_low', 'ci_high']].iloc[0]
        rows.append({'implementation': name, 'runs': int(len(v)), 'p50_ms': float(np.median(v)),
                     'p50_ci_low': lo, 'p50_ci_high': hi, 'p95_ms': float(np.percentile(v, 95)),
                     'iqr_ms': float(np.subtract(*np.percentile(v, [75, 25]))),
                     'speedup_of_vectorized': float(np.median(v) / np.median(base_p50)),
                     'speedup_ci_low': float(np.quantile(ratio, 0.025)),
                     'speedup_ci_high': float(np.quantile(ratio, 0.975)),
                     'rho_ci_low': float(ci['ci_low']), 'rho_ci_high': float(ci['ci_high'])})
    summary = pd.DataFrame(rows)
    summary.to_csv(ROOT / 'data' / 'processed' / 'benchmark_b10000_summary.csv', index=False)
    loop_ci = summary.set_index('implementation')[['rho_ci_low', 'rho_ci_high']]
    meta = {
        'design': f'n = {len(x)}, B = {B}, {WARMUP} warm-up + {RUNS} timed runs per implementation, rotating order',
        'threads': {k: os.environ.get(k) for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS')},
        'timer': 'time.perf_counter_ns around the call only; gc.collect() before each call',
        'cpu': platform.processor() or _cpu_model(), 'cpu_model': _cpu_model(), 'logical_cpus': os.cpu_count(),
        'os': platform.platform(), 'python': platform.python_version(),
        'numpy': np.__version__, 'scipy': scipy.__version__,
        'loop_variants_identical_ci': bool(np.allclose(loop_ci.loc['original_loop'], loop_ci.loc['lean_loop'], atol=1e-12)
                                           and np.allclose(loop_ci.loc['original_loop'], loop_ci.loc['vectorized'], atol=1e-12)),
        'profile_original_loop': profile_original(x, y, seed),
        'summary': rows,
    }
    (ROOT / 'reports' / 'benchmark_b10000.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    print(summary.to_string(index=False))
    print(json.dumps(meta['profile_original_loop'], indent=2))


def _cpu_model() -> str:
    try:
        for line in Path('/proc/cpuinfo').read_text().splitlines():
            if line.startswith('model name'):
                return line.split(':', 1)[1].strip()
    except OSError:
        pass
    return platform.processor()


if __name__ == '__main__':
    main()
