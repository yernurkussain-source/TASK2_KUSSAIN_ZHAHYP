"""Robustness analyses added after peer review.

Reads the committed processed files and writes ``reports/robustness.json`` and
``data/processed/robustness_*.csv``:

* overlap of the three analysis samples (main, Sensitivity A, Sensitivity B);
* a specification ("multiverse") analysis over plausible raw-file exclusion rules;
* the linear frequency term against a categorical one (classical and HC3 tests);
* a proportional-odds (ordinal logistic) model of the UPS total;
* contrasts between adjacent frequency levels (is there a plateau?);
* the sensitivity power of the primary test.

    python src/robustness.py
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import process_data as pdm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SIGNATURE = ['gender', 'education', 'ai_frequency'] + [f'ups_{i}' for i in range(1, 7)]


# ------------------------------------------------------------------ sample overlap
def _signatures(df: pd.DataFrame, with_age: bool = True) -> Counter:
    cols = (['age'] if with_age else []) + SIGNATURE
    rows = df[cols].copy()
    for c in cols:
        if c not in ('gender', 'education'):
            rows[c] = pd.to_numeric(rows[c], errors='coerce').round(0).astype('Int64')
    return Counter(map(tuple, rows.astype(str).to_numpy()))


def sample_overlap(main: pd.DataFrame, raw: pd.DataFrame) -> dict:
    """Records of the main sample that also appear in A and B, matched on all analysed fields.

    The cleaned and raw workbooks carry no shared identifier, so a record is matched when age,
    gender, education, frequency and all six UPS answers agree (multiset matching).
    """
    a = raw[raw['in_sensitivity_a']]
    b = raw[raw['in_sensitivity_b']]
    sig_main = _signatures(main)

    sig_main_no_age = _signatures(main, with_age=False)

    def matched(other, with_age=True):
        mine = sig_main if with_age else sig_main_no_age
        return int(sum((mine & _signatures(other, with_age)).values()))

    a_ids, b_ids = set(a['record_id']), set(b['record_id'])
    return {
        'n_main': int(len(main)), 'n_a': int(len(a)), 'n_b': int(len(b)),
        'main_matched_in_a': matched(a), 'main_matched_in_b': matched(b),
        'main_matched_in_a_ignoring_age': matched(a, False), 'main_matched_in_b_ignoring_age': matched(b, False),
        'a_subset_of_b': a_ids <= b_ids, 'a_and_b_shared': int(len(a_ids & b_ids)),
        'matching_fields': ['age'] + SIGNATURE,
    }


# ------------------------------------------------------------------ multiverse
RULES = {
    'exclude_higher_secondary': lambda r: r['education'] == 'higher_secondary',
    'exclude_inconsistent_use': lambda r: (r['academic_ai_use'] == 'no') & (r['ai_frequency'] >= 1),
    'exclude_non_academic_users': lambda r: r['academic_ai_use'] != 'yes',
    'exclude_rarely_never': lambda r: r['ai_frequency'] == 0,
    'exclude_ambiguous_age': lambda r: r['age_ambiguous'].astype(bool),
}


def multiverse(raw: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Spearman rho over all 2^5 combinations of five contestable exclusion rules.

    Rules that are not contestable are always applied: consent, age below 18, and missing or
    invalid required values (none of the eligible records fails the last two).
    """
    base = raw[raw['exclusion_reason_b'].isin(['', 'education_higher_secondary',
                                               'inconsistent_use_no_but_frequency'])
               | raw['exclusion_reason_b'].isna()].copy()
    base = base[base['ups_total'].notna() & base['ai_frequency'].notna()]
    an = cfg['analysis']
    rows, seen = [], {}
    for flags in itertools.product([False, True], repeat=len(RULES)):
        keep = pd.Series(True, index=base.index)
        for (name, rule), on in zip(RULES.items(), flags):
            if on:
                keep &= ~rule(base)
        sub = base[keep]
        key = tuple(sorted(sub['record_id']))
        spec = dict(zip(RULES, flags))
        if key in seen:
            res = seen[key]
        else:
            r = pdm.spearman_bootstrap(sub['ai_frequency'].to_numpy(), sub['ups_total'].to_numpy(),
                                       an['bootstrap_resamples'], cfg['seed'],
                                       an['minimum_valid_bootstrap_fraction'])
            res = {'n': int(len(sub)), 'rho': r['spearman_rho'], 'ci_low': r['ci95_percentile_bootstrap'][0],
                   'ci_high': r['ci95_percentile_bootstrap'][1], 'p': r['p_value_asymptotic_two_sided']}
            seen[key] = res
        rows.append({**spec, **res})
    out = pd.DataFrame(rows)
    out['distinct_sample'] = ~out.duplicated(subset=['n', 'rho'])
    return out


# ------------------------------------------------------------------ model specification
def model_checks(main: pd.DataFrame, cfg: dict) -> dict:
    import statsmodels.formula.api as smf
    from statsmodels.stats.anova import anova_lm
    from statsmodels.miscmodels.ordinal_model import OrderedModel

    df = main.copy()
    df['gender'] = df['gender'].astype(str)
    df['education'] = df['education'].astype(str)
    base_f = 'ups_total ~ age + C(gender) + C(education)'
    lin_f = base_f + ' + ai_frequency'
    cat_f = base_f + ' + C(ai_frequency, Treatment(1))'
    base = smf.ols(base_f, data=df).fit()
    lin = smf.ols(lin_f, data=df).fit()
    cat = smf.ols(cat_f, data=df).fit()
    lin_hc3 = smf.ols(lin_f, data=df).fit(cov_type='HC3')
    cat_hc3 = smf.ols(cat_f, data=df).fit(cov_type='HC3')

    lvl = [f'C(ai_frequency, Treatment(1))[T.{k}]' for k in (2, 3, 4)]
    # Linearity restriction: b3 = 2*b2 and b4 = 3*b2 (equal steps between adjacent levels).
    linearity_hc3 = cat_hc3.wald_test(f'{lvl[1]} - 2*{lvl[0]} = 0, {lvl[2]} - 3*{lvl[0]} = 0',
                                      use_f=True, scalar=True)
    linearity_f = anova_lm(lin, cat)
    block_lin_hc3 = lin_hc3.wald_test('ai_frequency = 0', use_f=True, scalar=True)
    block_cat_hc3 = cat_hc3.wald_test(', '.join(f'{c} = 0' for c in lvl), use_f=True, scalar=True)
    step = cat_hc3.wald_test(f'{lvl[2]} - {lvl[1]} = 0', use_f=True, scalar=True)
    ci_cat = cat_hc3.conf_int()

    # Proportional-odds model: UPS total treated as an ordered outcome.
    exog = pd.get_dummies(df[['age', 'gender', 'education']], drop_first=True, dtype=float)
    exog_f = exog.assign(ai_frequency=df['ai_frequency'].astype(float))
    y = pd.Series(pd.Categorical(df['ups_total'], ordered=True))
    po0 = OrderedModel(y, exog, distr='logit').fit(method='bfgs', disp=False, maxiter=2000)
    po1 = OrderedModel(y, exog_f, distr='logit').fit(method='bfgs', disp=False, maxiter=2000)
    b = po1.params['ai_frequency']
    lo, hi = po1.conf_int().loc['ai_frequency']
    lr = 2 * (po1.llf - po0.llf)

    return {
        'covariate_coding': {'age': 'years, numeric (18 to 27 in the main sample)',
                             'gender': 'female (reference) / male',
                             'education': "bachelor's (reference) / master's",
                             'missing_values': 'none: rows with any missing analysed value fail the guardrails'},
        'linear_r2': float(lin.rsquared), 'categorical_r2': float(cat.rsquared),
        'categorical_delta_r2': float(cat.rsquared - base.rsquared),
        'categorical_level_effects_hc3': {
            k: {'b': float(cat_hc3.params[c]), 'ci95': [float(ci_cat.loc[c, 0]), float(ci_cat.loc[c, 1])]}
            for k, c in zip((2, 3, 4), lvl)},
        'linearity_test_classical_f': float(linearity_f['F'].iloc[1]),
        'linearity_test_classical_p': float(linearity_f['Pr(>F)'].iloc[1]),
        'linearity_test_hc3_f': float(linearity_hc3.statistic), 'linearity_test_hc3_p': float(linearity_hc3.pvalue),
        'linearity_df': [int(linearity_hc3.df_num), int(linearity_hc3.df_denom)],
        'exposure_block_linear_hc3_f': float(block_lin_hc3.statistic),
        'exposure_block_linear_hc3_p': float(block_lin_hc3.pvalue),
        'exposure_block_categorical_hc3_f': float(block_cat_hc3.statistic),
        'exposure_block_categorical_hc3_p': float(block_cat_hc3.pvalue),
        'daily_minus_few_per_week_b_hc3': float(cat_hc3.params[lvl[2]] - cat_hc3.params[lvl[1]]),
        'daily_minus_few_per_week_p_hc3': float(step.pvalue),
        'proportional_odds': {'log_odds_per_level': float(b), 'odds_ratio_per_level': float(np.exp(b)),
                              'or_ci95': [float(np.exp(lo)), float(np.exp(hi))],
                              'lr_chi2': float(lr), 'lr_p': float(stats.chi2.sf(lr, 1)),
                              'converged': bool(po1.mle_retvals.get('converged', True))},
    }


# ------------------------------------------------------------------ adjacent levels
def adjacent_contrasts(df: pd.DataFrame, levels: list[int], resamples: int, seed: int, sample: str) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for lo_level, hi_level in zip(levels[:-1], levels[1:]):
        a = df.loc[df['ai_frequency'] == hi_level, 'ups_total'].to_numpy(float)
        b = df.loc[df['ai_frequency'] == lo_level, 'ups_total'].to_numpy(float)
        ia = rng.integers(0, len(a), (resamples, len(a)))
        ib = rng.integers(0, len(b), (resamples, len(b)))
        diffs = np.median(a[ia], axis=1) - np.median(b[ib], axis=1)
        dlo, dhi = pdm.cliffs_delta_bootstrap(a, b, resamples, rng)
        rows.append({'sample': sample, 'higher_level': hi_level, 'lower_level': lo_level,
                     'n_higher': len(a), 'n_lower': len(b),
                     'median_difference': float(np.median(a) - np.median(b)),
                     'median_difference_ci_low': float(np.quantile(diffs, 0.025)),
                     'median_difference_ci_high': float(np.quantile(diffs, 0.975)),
                     'cliffs_delta': pdm.cliffs_delta(a, b), 'cliffs_delta_ci_low': dlo, 'cliffs_delta_ci_high': dhi,
                     'mann_whitney_p_two_sided': float(stats.mannwhitneyu(a, b, alternative='two-sided').pvalue)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ power
def sensitivity_power(n: int, rho: float, alpha: float = 0.05) -> float:
    """Two-sided power for H0: rho = 0 by the Fisher z approximation."""
    z = np.arctanh(rho) * np.sqrt(n - 3)
    crit = stats.norm.ppf(1 - alpha / 2)
    return float(stats.norm.sf(crit - z) + stats.norm.cdf(-crit - z))


def minimum_detectable_rho(n: int, power: float = 0.8, alpha: float = 0.05) -> float:
    z = (stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)) / np.sqrt(n - 3)
    return float(np.tanh(z))


def main(argv=None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--config', default='configs/research.yaml')
    args = parser.parse_args(argv)
    cfg = pdm.load_config(ROOT / args.config if not Path(args.config).is_absolute() else args.config)
    an = cfg['analysis']
    main_df = pd.read_csv(ROOT / cfg['processed']['main'])
    raw = pd.read_csv(ROOT / cfg['processed']['raw_coded'], keep_default_na=True)
    raw['exclusion_reason_b'] = raw['exclusion_reason_b'].fillna('')
    out_dir = ROOT / cfg['processed']['dir']

    multi = multiverse(raw, cfg)
    multi.to_csv(out_dir / 'robustness_multiverse.csv', index=False)
    distinct = multi[multi['distinct_sample']]
    adj = pd.concat([
        adjacent_contrasts(main_df, [1, 2, 3, 4], an['bootstrap_resamples'], cfg['seed'], 'main_cleaned_n285'),
        adjacent_contrasts(raw[raw['in_sensitivity_b']], [0, 1, 2, 3, 4], an['bootstrap_resamples'], cfg['seed'],
                           'sensitivity_b_raw_five_level')], ignore_index=True)
    adj.to_csv(out_dir / 'robustness_adjacent_levels.csv', index=False)

    result = {
        'sample_overlap': sample_overlap(main_df, raw),
        'multiverse': {'specifications': int(len(multi)), 'distinct_samples': int(len(distinct)),
                       'n_range': [int(distinct['n'].min()), int(distinct['n'].max())],
                       'rho_min': float(distinct['rho'].min()), 'rho_median': float(distinct['rho'].median()),
                       'rho_max': float(distinct['rho'].max()),
                       'share_ci_excludes_zero': float((distinct['ci_low'] > 0).mean())},
        'models': model_checks(main_df, cfg),
        'power': {'assumptions': 'two-sided, alpha = 0.05, Fisher z approximation, sensitivity (post hoc) analysis',
                  'n': int(len(main_df)), 'power_for_rho_0_17': sensitivity_power(len(main_df), 0.17),
                  'minimum_detectable_rho_80pct': minimum_detectable_rho(len(main_df))},
        'ups_alpha_sample': 'main sample, n = 285',
    }
    path = ROOT / 'reports' / 'robustness.json'
    path.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(f'wrote {path.relative_to(ROOT)}, robustness_multiverse.csv, robustness_adjacent_levels.csv')
    return result


if __name__ == '__main__':
    main()
