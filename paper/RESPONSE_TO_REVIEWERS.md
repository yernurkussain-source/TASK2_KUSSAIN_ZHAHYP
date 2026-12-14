# Response to Reviewers — Paper P576

**Title:** Academic Generative AI Use and Unintentional Procrastination: A Reproducible Secondary Analysis with a Benchmarked Bootstrap Pipeline

We thank both reviewers for their careful and constructive reports. We accepted almost all comments and made the changes below. Section, table and figure numbers refer to the **revised** paper (four pages). Every new number comes from code in the repository: `src/robustness.py` (sample overlap, multiverse, model specifications, adjacent levels, power) and `src/benchmark_extra.py` (supplementary benchmark), both run by `python src/run_pipeline.py`.

Numbering changes: old Table I (parameters) was removed and its content moved to Sec. II; old Table II became Table I; old Table III became Table II; old Fig. 3 was replaced by the full Table II.

---

## Reviewer 1 (Minor Revision)

### Major comments

**M1. Code and data availability statement is incomplete.**
*Response:* Fixed. Sec. IV-B now ends with the repository URL and the release tag `v2.0-final`, which contains the code, data derivatives, both raw benchmark logs and the validation record.

**M2. Sensitivity samples described as "independent".**
*Response:* Agreed. "Independently selected" was removed from the Abstract and the contributions. The Abstract now says "alternative selections of overlapping respondents". Sec. II-A reports the overlap: all 285 main records match a Sensitivity A record on every analysed item (283 also on age), and A ⊂ B. Sec. III-A states that the agreement "shows robustness to selection rules rather than replication".

**M3. Ordinal exposure treated as interval.**
*Response:* Done. Model M1 was refitted with frequency as a categorical factor (reference: monthly use). ΔR² = 0.093; level effects are 1.46, 3.26 and 3.05 points. The linearity restriction is not rejected (HC3 Wald F(2, 278) = 1.92, p = 0.15; classical F = 1.74, p = 0.18), so the linear model is kept as the main specification. A proportional-odds model also agrees: OR = 1.64 per level [1.34, 2.01] (Sec. II-B, Sec. III-B).

**M4. The comparison with Abbas et al. is not like-for-like.**
*Response:* Agreed. The dashed line was removed from Fig. 2, and Abbas et al. is no longer listed as a baseline. Sec. I now describes their design: a three-wave time-lagged survey of 494 students in Pakistan, an eight-item ChatGPT-usage scale, a four-item general procrastination measure, and PLS-SEM. Sec. III-D says the estimate "resembles … in direction and size" but is "not directly comparable". The word "agrees" was removed.

**M5. Descriptive and selection details are missing.**
*Response:* Done.
- Table I now gives n, median (IQR), the median difference with 95% CI, Cliff's δ and Holm p for every level, for both the main sample and Sensitivity B.
- Sec. II-A lists the Sensitivity A rules.
- Sec. II-B states the covariate coding (age in years; indicators for male gender and master's level) and that no analysed value is missing.

**M6. Claims beyond the design.**
*Response:*
- (a) "Robustly" was replaced by "consistently across sample selections" (Sec. IV-B).
- (b) The policy paragraph was shortened and rephrased as a hypothesis "for intervention studies rather than our finding" (Sec. III-D).
- (c) The claim that the plan was "fixed before estimation" was removed. Sec. IV-A now states that the analysis was not preregistered and that its parameters are versioned in the repository.
- (d) The third gap no longer concerns Kazakhstan. The last contribution is now "design requirements for testing the association in Kazakhstan" (Sec. I, Sec. III-D).

**M7. Weak benchmark baseline; B = 1,000.**
*Response:* Done. We added a supplementary benchmark at the analysis setting (n = 285, B = 10,000) with two stronger baselines: a lean loop using `rankdata` + `corrcoef`, and SciPy's vectorised `scipy.stats.bootstrap` (Sec. II-C, Table II). Results:
- the original loop is 7.73 times slower than our version;
- the lean loop is 4.89 times slower;
- SciPy's routine needs 21% less time than ours;
- all four return the same interval.

We report this honestly: the gain comes from vectorisation, which established libraries already provide (Sec. III-C). Sec. III-D was shortened, and old Fig. 3 was removed.

### Minor comments

- **m1.** Table II now reports all six workloads.
- **m2.** Sec. III-C explains the run accounting: 6 × 30 = 180 timed repetitions, of which 25 received an invalid batch (realised rate 13.9% against a nominal 10%), leaving 155 valid pairs.
- **m3.** The Fig. 2 caption states that row 5 (standardised β) is a different statistic, shown for size comparison only. The 0.31/0.309 line was removed.
- **m4.** Old Fig. 3 was removed. Table II gives medians with 95% CIs instead.
- **m5.** The association is now consistently called "moderate": between the "typical" and "relatively large" benchmarks of Gignac and Szodorai, while explaining only about 8% of the variance (Abstract, Sec. III-D, Sec. IV-B).
- **m6.** Sec. II-B states that the asymptotic p-value is approximate under ties and that the permutation p-value is the reference.
- **m7.** Sec. III gives the full environment of both machines. These are cloud virtual machines whose CPU reports only "Intel Xeon Processor @ 2.80 GHz" or "@ 2.30 GHz"; the paper also gives vCPUs, RAM, kernel/OS and Python version.
- **m8.** Reference [7] now has page numbers (145–155) and a DOI. The dataset reference [9] now has its DOI URL.

---

## Reviewer 2 (Major Revision)

### Major comments

**M1. Reference group and range restriction.**
*Response:*
- The Abstract and Sec. III-B now name the **monthly-use** reference group explicitly. Sec. II-A states that the cleaned file contains no rarely-or-never users. The authors' selection therefore did restrict the exposure range.
- Table I adds per-level n, median (IQR) and median differences with 95% CIs.
- We kept the main sample as primary for two reasons. First, it is the data authors' documented file, and our scores match theirs in all 300 records. Second, Sensitivity B depends on our own selection rules. Sensitivity B, which includes the rarely-or-never users, is reported in full in Table I and Fig. 2, and its contrasts are larger (δ = 0.51 and 0.54).

**M2. Robustness claim overstated; Sensitivity A rules not given.**
*Response:*
- The wording was changed (see R1-M2) and the overlap is reported.
- Sec. II-A lists the exact Sensitivity A rules.
- As suggested, we added a multiverse analysis. Five contestable rules (higher-secondary level, contradictory answers, non-academic use, rarely-or-never use, ambiguous age) give 32 specifications and 20 distinct samples (n = 301–355). Across them, ρ = 0.25–0.31 and every 95% CI excludes zero (Sec. II-A, Sec. III-A, Fig. 2 row 4).

**M3. Abbas et al. is not a valid baseline.**
*Response:* Agreed. See R1-M4. It was removed from the baselines and from Fig. 2, and "agrees" was removed.

**M4. Modelling choices.**
*Response:*
- (a) The rationale was corrected. HC3 is now justified as a conservative default for a bounded, discrete outcome, not by non-normality. The text notes that non-normality matters little at n = 285 (Sec. II-B, Sec. III-B).
- (b) Categorical-exposure and proportional-odds models were added (see R1-M3).
- (c) The exposure is now tested with an HC3 Wald test (linear: F = 27.3, p = 3.5 × 10⁻⁷; categorical: F = 9.5, p = 5.2 × 10⁻⁶), consistent with the HC3 coefficients.
- (d) The Abstract now says "rank-based primary analysis".

**M5. Interpretation beyond the evidence.**
*Response:*
- (a) One a priori benchmark (Gignac and Szodorai) is used throughout, with the single label "moderate".
- (b) A direct adjacent contrast was added. Daily users did not score above few-times-a-week users: Δ median −0.5 [−2.5, 2.0], δ = −0.04 [−0.23, 0.15]; in the categorical model, daily − few/week = −0.21, p = 0.78. The text now says the data are "consistent with a plateau, but too imprecise to confirm one".
- (c) The policy paragraph is now a one-sentence hypothesis.
- (d) "Implies" was replaced by "leaves open that".

**M6. Measurement and construct validity.**
*Response:* Sec. II-A now:
- quotes the frequency question and its five options;
- states the UPS response format, and that item number, direction and four-point format match the published one-factor scale;
- states that α = 0.89 was computed in the main sample.

Sec. IV-A adds the questionnaire context: the survey was collected to study academic dishonesty, which may add social-desirability bias. The item header prefixes are listed in `docs/DATA_DICTIONARY.md` and `src/process_data.py`. A full item table did not fit the four-page limit.

**M7. Kazakhstan framing and thin related work.**
*Response:*
- The "no study" statement now says that our search "was not systematic" (Sec. I).
- Kazakhstan was removed from the gaps and reduced to design requirements in Sec. III-D: a validated Kazakh or Russian UPS, enough low-use respondents, and the minimum detectable ρ.
- The background was broadened with a meta-analysis of problematic Internet use and procrastination (r ≈ 0.40). We also note that such measures capture dependence, not frequency.

**M8. Weak benchmark baseline; unprofiled; extrapolated.**
*Response:*
- (a) A lean loop and SciPy's `bootstrap` were added (see R1-M7). We did not add a compiled or parallel version. SciPy's vectorised routine already reaches the speed of ours, which answers the question of whether the speed-up reflects a straw-man baseline.
- (b) The loop was profiled with cProfile: 90% of its time is spent in `spearmanr`, of which 53% is ranking and 38% is checks, p-value and call overhead (Sec. III-C).
- (c) The identity of the estimates is now described as "a correctness check, as identical indices make equal estimates expected".
- (d) The benchmark now runs at B = 10,000, and the "under a second" statement was removed.

**M9. Benchmark reporting and error injection.**
*Response:*
- The run accounting is explained (see R1-m2), and d = 1 is described as "a test of the guardrails" (Sec. II-C).
- Table II reports all six workloads with 95% CIs of the medians. The full dispersion for every workload (SD, p25, p75, p95, p99, IQR flags) is in `data/processed/pipeline_latency_summary.csv`.
- Threading and timer settings are reported. The main benchmark used default BLAS threads and `time.perf_counter_ns` around the call only, without garbage-collection control. The supplementary benchmark fixed one BLAS thread and ran garbage collection before every call (Sec. II-C, Sec. III).

**M10. Reproducibility claims cannot be verified.**
*Response:*
- The repository link and release tag were added (see R1-M1).
- The "fixed before estimation" claim was removed (see R1-M6c).
- Test coverage is now reported. Nine new unit tests were added (39 in total), and they cover 89% of the statements in the guardrail functions, measured with coverage.py (Sec. II-C).

### Minor comments

- **m1.** The section outline sentence was rephrased.
- **m2.** The loss is now denoted Q, so it no longer clashes with the median latency L̃.
- **m3.** The pipeline metric points were renamed P1–P6, so they no longer clash with models M0/M1.
- **m4.** Citations were added for the Mann–Whitney test, Shapiro–Wilk, Breusch–Pagan, the permutation p-value (Phipson and Smyth), SciPy, pandas and statsmodels, and for the δ thresholds (Vargha and Delaney).
- **m5.** The permutation p-value is now written as p_perm ≤ 1/(B + 1) = 1.0 × 10⁻⁴.
- **m6.** The old Table II was replaced by Table I, with clear column headers and the Sensitivity B contrasts. The Abbas row (which had no p-value) was removed. The mismatch was a rounding effect: the unrounded values are 0.0855 − 0.0041 = 0.0814. The text now reports R² from 0.004 to 0.086 without a separately rounded ΔR².
- **m7.** Old Fig. 3 was replaced by Table II, which gives all six speed-ups and uses "median".
- **m8.** Fig. 2 no longer mixes an external β. Its caption separates the statistics, and in-plot labels were enlarged to 7 pt.
- **m9.** "Three- to 28-fold" and "experimental envelope" were removed. The paper uses 3.3–27.8 consistently.
- **m10.** The power statement now gives its assumptions (two-sided α = 0.05, Fisher z) and is labelled a sensitivity analysis. The minimum detectable ρ at 80% power is 0.17.
- **m11.** DOIs or URLs were added (see R1-m8).
