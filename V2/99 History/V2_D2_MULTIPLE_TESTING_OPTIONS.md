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

---

## First-delivery signal proposal — 2026-12-26 (V2 General)

OPEN, for owner decision. Narrows option A to the confirmed first delivery. The
owner first reviews an example signal on screen, then decides D2.

| Element | Bullish, at support | Bearish, at resistance |
| --- | --- | --- |
| Market condition | Rising or ranging | Falling or ranging |
| Zone | At least two confirmed lows close together (within 0.5 ATR, last 120 candles) | Same, with highs |
| Price confirmation | A 4h candle touches the zone and closes above it | Touches the zone and closes below it |
| Volume confirmation | At least 1.5 times the mean of the previous 20 candles | Same |
| Invalidation | A 4h close below the zone | A 4h close above the zone |
| Target | As far from the signal close as the invalidation level | Same |

- A turning point counts only after three later candles close, so no zone uses
  future information. Condition: last two confirmed highs and lows both higher
  (rising), both lower (falling), otherwise ranging.
- Outcome within 30 candles (5 days), measured on closes: Hit if the target
  comes first, Miss if invalidation comes first, Unresolved if neither does.
- One case per asset and direction every 30 candles.
- Volume test: compare the share of hits, over all cases, between cases with
  high volume and otherwise identical cases with normal volume. Normal-volume
  cases are recorded for comparison and shown as "no confirmed signal".
- Two registered tests, bullish and bearish, with Holm correction. Rules are
  fixed before any outcome is seen; every variant tried is counted.
- Development data end 2025-12-31. January to December 2026 stays untouched and
  is opened once, after the rules are frozen. New live signals follow.

Cases available, BTC and ETH 4h, 2017-08 to 2025-12, counted from the curated
data without computing any outcome:

| Direction | High volume | Normal volume |
| --- | --- | --- |
| Bullish | 172 | 344 |
| Bearish | 157 | 355 |

To detect 60% against 50% with 80% power, about 466 independent cases per group
are needed (202 for 65% against 50%). Two assets are not enough, and assets that
move together count as fewer independent cases. The thresholds above are a
starting proposal, not values shown to work.

---

## Proposed revision after review — 2026-12-26 (V2 General)

OPEN, for owner decision. Where this section differs from the proposal above, this
one is the current proposal. Visual: [V2_D2_SIGNAL_VISUAL.html](V2_D2_SIGNAL_VISUAL.html),
synthetic candles.

### Signal rule

| Point | Current diagnostic | Proposed change |
| --- | --- | --- |
| Two reactions | Any two confirmed pivots, adjacent equal ones included | Between them, a 4h candle must close at least 1 ATR away from the zone |
| Zone | Pivots within 0.25 ATR of a reference pivot; 0.5 ATR tall, centred between the lowest and highest of the group | Unchanged; the earlier text "within 0.5 ATR" was wrong |
| Which zone | The first one, from the most recent pivot, that the signal candle touches | The one nearest the previous close, fixed before the signal candle opens |
| Condition | Rising, falling, and everything else ranging | Mixed structures split: ranging if the last two highs differ by at most 1 ATR and so do the last two lows; otherwise indeterminate |
| Indeterminate | Did not exist | Never issues a confirmed signal |
| Five-day silence | Any case on the same side starts it | Only a confirmed signal silences the screen; the comparison still counts the first case only |

The last row is not implemented in the diagnostic. A signal is published after its
4h candle closes, never before.

Worked example, ATR 1,000. The radius is 250 and the zone is 500 tall. Lows at
48,000 and 48,200 give the midpoint 48,100 and the zone 47,850 to 48,350. Lows at
48,000 and 48,400 give no zone, because they are 400 apart. With a third low at
48,200, all three group around it and the zone is 47,950 to 48,450.

### Eligible cases, BTC and ETH 4h, 2017-08 to 2025-12, no outcomes computed

| Rule | Bullish, high / ordinary | Bearish, high / ordinary |
| --- | --- | --- |
| Current diagnostic (published) | 172 / 344 | 157 / 355 |
| Proposed rule | 97 / 232 | 101 / 234 |

Four cases under the current rule and three under the proposed one have a five-day
window that crosses into 2026; they are excluded from development. The proposed thresholds were set once and not tuned.

### Evaluation

- Five days (30 candles) is the window for judging a signal after it is issued.
- States: under observation while the window is open and no boundary is reached;
  Hit; Miss; Unresolved when the window ends with neither. A case enters the
  comparison only when its whole window has ended, even if it resolved earlier.
- Development: cases whose window ends by 2025-12-31. The rest of 2025's late cases
  are dropped, not moved to 2026.
- Primary measure, bullish and bearish separately: share of all cases that reach the
  target first, high volume minus ordinary volume, compared within three bands of
  distance to the invalidation level (in ATR). The bands are fixed before outcomes
  are seen. This keeps volume apart from distance (finding P-06).
- Minimum improvement worth pursuing: 10 percentage points. With target and
  invalidation at equal distance, about 1.5% of price here, 10 points of misses
  turned into hits are worth about 0.3% per case; 5 points, about 0.15%. Round-trip
  costs are assumed near 0.2% and were not measured.
- Uncertainty: one 97.5% interval per direction, so both hold together at 95%,
  obtained by resampling whole calendar months with all assets together. This
  replaces the Holm step above with an equivalent safeguard that is easier to read.

| Result, per direction | Rule |
| --- | --- |
| Favorable | The whole interval is above 0 and the estimate is at least 10 points |
| Unfavorable | The whole interval is below 10 points |
| Inconclusive | Anything else |

A favorable result is then checked once on 2026. It is reported as consistent only
if the estimate there is also above 0; 2026 alone is too short to prove it. Volume
helping does not show that the signals are profitable. Until then the screen says
"probability not yet estimated".

With the proposed counts, and assuming independent cases, BTC and ETH alone could
reliably detect only differences near 19 points. More assets help, less than their
number suggests, because they move together.

### Recommended wording

> D2: the first delivery tests one price, zone and volume rule on 4h candles, as
> revised on 2026-12-26. All rules, distance bands and thresholds are frozen before
> any outcome is seen. Bullish and bearish signals are judged separately over five
> days by the difference in hits between high and ordinary volume, with a 10-point
> minimum and 97.5% intervals. 2026 stays reserved and is opened once. Every variant
> tried is recorded. An inconclusive or unfavorable result is a valid result.
