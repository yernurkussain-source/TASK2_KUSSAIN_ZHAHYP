"""Tests for the data-quality guardrails and for the analyses added after peer review."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import benchmark_extra  # noqa: E402
import process_data as pdp  # noqa: E402
import robustness  # noqa: E402

CFG = pdp.load_config('configs/research.yaml')
MAIN = pd.read_csv(pdp.ROOT / CFG['processed']['main'])
RAW = pd.read_csv(pdp.ROOT / CFG['processed']['raw_coded'])


class SurveyGuardrailTests(unittest.TestCase):
    def test_committed_main_sample_passes(self):
        out = pdp.survey_guardrails(MAIN)
        self.assertEqual(out['n'], 285)
        self.assertEqual(out['computed_vs_supplied_total_mismatches'], 0)

    def _assert_fails(self, frame, name):
        with self.assertRaisesRegex(ValueError, name):
            pdp.survey_guardrails(frame)

    def test_each_defect_stops_the_analysis(self):
        dup = MAIN.copy()
        dup.loc[1, 'record_id'] = dup.loc[0, 'record_id']
        self._assert_fails(dup, 'duplicate_record_ids')
        bad = MAIN.copy()
        bad.loc[0, 'ups_1'] = 5
        self._assert_fails(bad, 'invalid_required_values')
        missing = MAIN.copy().astype({'ups_2': float})
        missing.loc[0, 'ups_2'] = np.nan
        self._assert_fails(missing, 'missing_ups_items')
        mismatch = MAIN.copy()
        mismatch.loc[0, 'supplied_ups_total'] += 1
        self._assert_fails(mismatch, 'computed_vs_supplied_total_mismatches')
        constant = MAIN.copy()
        constant['ai_frequency'] = 3
        self._assert_fails(constant, 'constant_variable')


class HeaderTests(unittest.TestCase):
    def _frame(self):
        cols = [f'col{i}' for i in range(41)]
        for pos, prefix in pdp.COLUMNS.values():
            cols[pos] = prefix + ' ...'
        for pos, prefix in zip(pdp.UPS_POSITIONS, pdp.UPS_PREFIXES):
            cols[pos] = prefix + ' ...'
        return pd.DataFrame(columns=cols)

    def test_expected_layout_passes(self):
        pdp._check_headers(self._frame())

    def test_shifted_column_is_rejected(self):
        frame = self._frame()
        cols = list(frame.columns)
        cols[2], cols[3] = cols[3], cols[2]  # age and gender swapped
        with self.assertRaisesRegex(ValueError, 'Unexpected header for age'):
            pdp._check_headers(pd.DataFrame(columns=cols))


class AgreementTests(unittest.TestCase):
    def test_mismatch_is_counted(self):
        rows = []
        for impl, rho in (('baseline_loop', 0.3), ('vectorized', 0.3 + 1e-6)):
            rows.append({'status': 'ok', 'n_records': 50, 'rep': 0, 'implementation': impl,
                         'rho': rho, 'ci_low': 0.1, 'ci_high': 0.5})
        out = pdp.estimate_agreement(pd.DataFrame(rows))
        self.assertEqual(out['mismatches_over_1e-9'], 1)
        self.assertEqual(out['paired_runs_compared'], 1)


class RobustnessTests(unittest.TestCase):
    def test_power_by_fisher_z(self):
        self.assertAlmostEqual(robustness.sensitivity_power(285, 0.17), 0.82, places=2)
        self.assertAlmostEqual(robustness.minimum_detectable_rho(285), 0.165, places=3)

    def test_main_sample_is_contained_in_sensitivity_samples(self):
        out = robustness.sample_overlap(MAIN, RAW)
        self.assertEqual(out['main_matched_in_a_ignoring_age'], 285)
        self.assertTrue(out['a_subset_of_b'])

    def test_adjacent_contrast_signs(self):
        df = pd.DataFrame({'ai_frequency': [1] * 20 + [2] * 20, 'ups_total': [8] * 20 + [12] * 20})
        out = robustness.adjacent_contrasts(df, [1, 2], 500, 1, 'toy')
        self.assertEqual(out.loc[0, 'median_difference'], 4)
        self.assertEqual(out.loc[0, 'cliffs_delta'], 1.0)


class ExtraBenchmarkTests(unittest.TestCase):
    def test_all_implementations_give_the_same_interval(self):
        x = MAIN['ai_frequency'].to_numpy()[:80]
        y = MAIN['ups_total'].to_numpy()[:80]
        seed = 7
        ref = pdp.spearman_bootstrap(x, y, 500, seed)['ci95_percentile_bootstrap']
        np.testing.assert_allclose(benchmark_extra.lean_loop(x, y, 500, seed), ref, atol=1e-12)
        np.testing.assert_allclose(benchmark_extra.scipy_bootstrap(x, y, 500, seed), ref, atol=1e-12)


if __name__ == '__main__':
    unittest.main()
