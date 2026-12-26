# D2 — When may a research result influence strategy selection?

Prepared 2026-12-26 for owner decision. OPEN. V2.0 planning.

Stage 04 closed as a framework. Multiple-testing correction remains unimplemented. MASTER_STATUS §3 records 432+ tests for two pairs. The final V2 family size depends on the registered selection procedure.

| Option | Cost and schedule | Evidence supported | Claim or action ruled out |
| --- | --- | --- | --- |
| A. Preregister and implement Holm before empirical selection | Moderate upfront statistical design and validation. Adjustment itself is inexpensive. Earliest auditable selection after one planned run. | Strong family-wise error control with valid input p-values, including under dependence among hypotheses. | Selecting an unadjusted winner or promoting a failed test on these data. Large families can leave modest real effects undetected. |
| B. Preregister Benjamini–Yekutieli at 5% before research | Similar setup. More candidates may require independent confirmation, with no guaranteed gain in yield. | Controls the expected false discovery proportion under general dependence. Suitable for a discovery shortlist. | A 5% bound on the probability of any false discovery, or a strategy decision based on the shortlist alone. |
| C. Explore first, implement confirmatory correction later | Fastest descriptive output. A second, locked evaluation requires untouched data and may require waiting for new observations. | Hypothesis generation now, confirmatory evidence only after a prospectively specified independent evaluation. | Using the first run to advance strategies or converting an adaptively selected winner into independent evidence by adjusting only the winners. |

**Recommend A.** Stage 05 consumes selected evidence, so the first decision should protect the whole intake against even one false positive. Define one family as every eligible test that could earn a place in that intake, across assets, features, horizons, timeframes, regimes, directions and parameter variants actually searched. Count a preregistered pooled test once if it alone drives selection. If individual pairs can win separately, count their tests too. Preserve all attempts, missing tests and exclusions, with no shrinking the denominator after seeing results.

Before opening outcomes, register each null, unit of analysis, primary metric, direction, minimum meaningful effect, common time splits, and inference procedure valid for serial dependence and overlapping returns. Keep market dates aligned across pairs in resampling. Validate type-I error on suitable null data. Freeze the family and splits, including the untouched chronological holdout. Proposed Stage 04 screen: Holm-adjusted p ≤ 0.05, expected direction and prespecified material effect. For multiple surviving claims assessed on the holdout, define a separate confirmatory family and apply Holm there too. Require the prespecified direction and effect there, and record failures. A pass earns human review for Stage 05. Stage 06 still owes governed cost-aware OOS, walk-forward and robustness evidence. Reserve distinct data for any later test labelled untouched. A zero-candidate intake is valid.

Project references: V2 MASTER_STATUS §§3–4; V1/04 Research Layer/docs/11_research_closure.md, “Remaining Risks” and “Readiness Criteria For 05 Strategy Engine”. Statistical reference: [R stats documentation for p.adjust](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/p.adjust.html).

---

## Verification addendum — 2026-12-26 (V2 General)

Added after checking the paper against the repository and public provider pages.
Text above is unchanged. Decision state: OPEN.

1. **The 432 is reproducible:** 27 features x 4 horizons x 2 timeframes x 2 pairs.
   At 22 pairs it is 4,752 before regimes, directions or parameter variants. At an
   uncorrected 5% level, about 238 would pass by chance if no effect existed.
2. **Holm on the full grid would detect almost nothing.** Approximate rank
   correlation (IC) needed for 80% power, two-sided, using the strictest Holm step,
   3,217 daily bars and non-overlapping windows:

   | Family | h=3 days | h=5 days | h=10 days |
   | --- | --- | --- | --- |
   | 4,752 tests | 0.16 | 0.20 | 0.29 |
   | 12 tests | 0.11 | 0.15 | 0.20 |

   Stage 04 calls an IC below 0.03 "weak". Independence is assumed; altcoins have
   shorter histories, so real power is lower. Overlapping windows recover a little.
3. **More pairs add little independent evidence.** BTC/ETH daily log-return
   correlation is 0.80 (3,216 days). If that held across 20 assets, a pooled
   directional test would carry about 1.2 assets' worth of information.
   Cross-sectional tests (relative momentum) are less affected.
4. **Half the default grid is shorter than the mandate.** Horizons are 1, 3, 5 and 10
   bars. On 4h that is 4 to 40 hours; Memo §4.1 sets 2 to 10 days.
5. **The current gate does not enforce correction.** `research_quality.py` only checks
   that `multiple_testing_control` is non-empty; its test passes with "documented".
   V2 acceptance should require the computed adjusted p-value and family size.
6. **Refined recommendation: option A with a small family.** Register a short list of
   hypotheses (proposed ceiling 12) tied to the Memo §4.2 edges and mandate horizons.
   Holm applies to that list. The full grid may run as description only and cannot
   feed Stage 05 on the same data. Variants tried in Stage 06 must be counted too.
7. No feature-to-forward-return statistic was computed for this addendum.
