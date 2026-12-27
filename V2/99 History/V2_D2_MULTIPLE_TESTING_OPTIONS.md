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

SUPERSEDED by "Rule 1.0-draft" below; kept as the record of the first proposal and
of the published counts. Do not implement from this section.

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

## Rule 1.0-draft — 2026-12-26 (V2 General)

OPEN, for owner decision. This section stands alone and replaces every signal rule
above. Visual: [V2_D2_SIGNAL_VISUAL.html](V2_D2_SIGNAL_VISUAL.html), synthetic
candles. Implementation: [diagnostic_d2_signal_rules.py](diagnostic_d2_signal_rules.py).

Thresholds may be revised. Any change made after signal outcomes are inspected is
recorded as a new rule version, with its own number and its own evaluation.

| Already decided by the owner, in `V2_DECISION_LOG.md` | Proposed here, waiting for D2 |
| --- | --- |
| Universe and daily exclusions (D1) | Everything in sections 1 to 5 and 7, with its numbers |
| 4-hour and daily candles for every eligible asset | Five-day evaluation, bands, intervals and the 10-point threshold |
| Signals only; orders belong to V3 (D3) | How agreement between the two timeframes is labelled |

The rule is the same on 4-hour and daily candles. Each asset and timeframe is
processed on its own, with its own candles, zones, volumes and signals.

### 1. Signal rule

Written for support; resistance is the mirror image (highs for lows, above for
below). Candle `t` is the one being judged. Everything except its own prices and
volume is known before it opens. The condition also uses the close of `t`, for the
broken-trend rule only. Lengths are counted in available candles of the same
timeframe; missing candles are not filled. At least 150 earlier candles are required.

| Element | Definition |
| --- | --- |
| ATR | Simple mean of the true range of the 14 candles before `t` |
| Pivot low | A low not above the lows of the three candles before and the three after it. Usable once those three later candles have closed |
| Condition | Compare the last two pivot highs and the last two pivot lows. Both higher: rising. Both lower: falling. Otherwise ranging if each pair differs by at most 1 ATR; if not, indeterminate. Then apply the broken-trend rule below |
| Allowed | Bullish in rising or ranging; bearish in falling or ranging; none in indeterminate |
| Group | For each pivot low of the last 120 candles, the pivot lows within 0.25 ATR of it, itself included. At least two |
| Zone | From the lowest to the highest low of the group; if shorter than 0.5 ATR, 0.5 ATR tall around their midpoint |
| Two touches | Between two consecutive pivots of the group, at least one candle strictly between them closes at or above the zone's upper edge plus 1 ATR. The touch candles never supply that close |
| Zone used | The qualifying zone nearest the previous close (distance 0 if inside); ties go to the group built from the most recent pivot |
| Reaction | The previous close is not below the zone, the low of `t` reaches the upper edge or lower, and `t` closes above the upper edge |
| High volume | Volume of `t` at least 1.5 times the mean of the 20 candles before it, same asset and timeframe. Anything less is ordinary |
| Invalidation, target | Invalidation is the zone's lower edge. The target is as far above the close of `t` as the invalidation is below it |

A reaction with high volume is a confirmed signal, published when `t` closes. With
ordinary volume the screen says "no confirmed signal". A bullish signal reads as a buy
condition and a bearish one as a sell condition, bearish or exit. Neither opens a
position, opens a short or places an order.

Candle boundaries are UTC. Four-hour candles open at 00, 04, 08, 12, 16 and 20 hours;
daily candles open at 00:00 and close at the next 00:00.

Zone example, ATR 1,000: lows at 48,000 and 48,200 give 47,850 to 48,350. Lows at
48,000 and 48,400 give no zone. Adding 48,200 between them gives 47,950 to 48,450.

#### Broken trend and recovery

Applied after the comparison of pivots, separately on each asset and timeframe.

1. Level. In a rising structure, the last pivot low confirmed before candle `t` opens.
   In a falling one, the last pivot high.
2. Break. A close strictly below that low (or strictly above that high), at `t` or at any
   candle since that pivot, makes the condition indeterminate. A wick, or a close exactly
   on the level, does not.
3. Timing. The break takes effect at the close that makes it, before deciding whether to
   publish. That candle publishes no confirmed signal, on either side.
4. While broken, the condition stays indeterminate. Closing back across the level
   changes nothing.
5. Recovery needs one new pivot high and one new pivot low, in any order, each confirmed
   by a candle that closes after the breaking close. A pivot is known only when the third
   candle after it closes. When the second of the two is known, the ordinary comparison
   applies again, starting with the next candle's signals.
6. The result may be rising, falling, ranging or indeterminate, as the last two highs and
   the last two lows say. After a broken rise the first new low is normally lower than
   the broken one, so rising usually needs a further higher low and higher high.
7. The recovered trend has its own level and can break in turn.

The break is remembered, so conditions are computed forward from the asset's first
available candle. No later candle is ever used.

Example, 4-hour candles, last confirmed low 50,000, rising. Candle numbers as in the
visual's source.

| Candle | What happens | Condition after its close |
| --- | --- | --- |
| 179 | Closes at 50,400 | Rising |
| 180 | Low 48,050, closes at 48,900 | Indeterminate; its bullish signal is not published |
| 183 | Closes back above 50,000. It is also the third candle after 180: new low confirmed | Indeterminate, the new high is missing |
| 184 to 186 | Keep closing above 50,000 | Indeterminate |
| 187 | High of 51,650 | Indeterminate, not confirmed yet |
| 190 | Third candle after it: new high confirmed | Falling: 51,650 is below the previous high and 48,050 below the previous low |
| 203 | A higher low and a higher high are now confirmed; in between it read indeterminate, with a higher low and a lower high | Rising again |

### 2. Two purposes, two spacing rules

Both apply per asset, timeframe and side, by clock time between candles. A 4-hour
signal never silences a daily one, nor the reverse.

| Purpose | Rule |
| --- | --- |
| Screen | An alert silences further alerts for five days (120 hours). Ordinary-volume reactions never silence anything |
| Comparison | The first reaction, of either volume, is a case. Later reactions within 120 hours are left out and do not restart the count |

Checked on a synthetic sequence, and on its mirror image at resistance:

| Published (UTC) | Volume | Screen | Comparison |
| --- | --- | --- | --- |
| 10 Mar 16:00 | 1.1 times, ordinary | No confirmed signal | Included |
| 12 Mar 08:00 | 1.8 times, high | Alert | Left out |

### 3. Outcome of a case

The window is the five calendar days after publication: the 30 candles after `t` on 4
hours, the 5 after it on daily. Only closes count.

- Hit: a close reaches the target or beyond, before any close beyond the invalidation.
- Miss: a close goes beyond the invalidation first. A close exactly on it is not a miss.
- Unresolved: every candle of the window closed and neither happened.
- Under observation: the window is still open and neither happened yet.

A case enters the comparison only when its whole window has closed, even if it
resolved earlier. It is excluded if any candle of the window is missing; the number
excluded is reported.

Development uses cases whose window ends by 2026-01-01 00:00 UTC. Cases published in
2025 whose window ends later belong to neither period.

### 4. Volume comparison

Four comparisons: 4-hour bullish, 4-hour bearish, daily bullish and daily bearish. All
assets are pooled within each; the two timeframes are never pooled together.

1. Distance is the gap between the close of `t` and the invalidation, in ATR. Bands:
   near, below 0.70; middle, from 0.70 to below 1.00; far, 1.00 or more. A value on
   a boundary goes to the farther band.
2. Count cases per band and volume group. If either group has fewer than 10 in a
   band, merge that band with the adjacent one that has fewer cases in total, ties
   going to the nearer band. Repeat from the nearest band until none is short. If one
   band is left, the result is inconclusive: volume can no longer be told apart from
   distance.
3. In each band, take hits divided by all cases, unresolved included, for high minus
   ordinary volume.
4. Average the bands, weighting each by its share of the high-volume cases. That is
   the estimated improvement, in percentage points.
5. Interval: list every calendar month (UTC, month in which `t` opens) from the first
   case to the last, empty months included. Draw that many months with replacement,
   10,000 times, taking all cases of each drawn month together. Recompute steps 3 and
   4 with the bands and weights of the original sample. The interval runs from the
   0.625% to the 99.375% quantile. Generator: NumPy `default_rng(20261226)`,
   `integers(0, months, size=(10000, months))`, linear quantiles, restarted for each
   comparison.
6. A draw with an empty group in any band is discarded. If more than 5% are
   discarded, the result is inconclusive.

Each interval covers 98.75%: the 5% allowed in total is split among the four
comparisons, so all four hold together at about 95% whatever their dependence. The four
are always counted, even when daily evidence is too sparse to give a result. This
replaces the 97.5% intervals written for two comparisons; the price is that the 4-hour
intervals become somewhat wider.

Worked example with invented numbers:

| Band | High: hits of cases | Ordinary: hits of cases | Difference | Weight |
| --- | --- | --- | --- | --- |
| Near | 10 of 20 | 40 of 100 | 10 points | 0.20 |
| Middle | 18 of 30 | 36 of 80 | 15 points | 0.30 |
| Far | 25 of 50 | 24 of 60 | 10 points | 0.50 |

Estimate: 2.0 + 4.5 + 5.0 = 11.5 points.

How the boundaries were chosen: the terciles of the distance over the 649 four-hour
development cases of the pre-correction baseline are 0.68 and 1.00 ATR, rounded to 0.70
and 1.00. The 523 cases after the correction give the same 0.68 and 1.00, and the
boundaries were not changed. The 110 daily cases give 0.69 and 0.92; the same boundaries are kept for
both, because distance is already measured in each timeframe's own ATR. Distance is known when the signal is issued; no outcome was used. They stay
fixed when assets are added.

### 5. Reading the result

| Result, per comparison | Rule |
| --- | --- |
| Favorable | The estimate is at least 10 points and the whole interval is above 0 |
| Unfavorable | The whole interval is below 10 points |
| Inconclusive | Anything else |

- Favorable supports that high volume improves the share of hits. How much remains
  uncertain: the true improvement may be below 10 points.
- The 10 points are a research decision about which improvement is worth pursuing.
  They do not come from evidence.
- Nothing here establishes profitability. The 0.2% round-trip cost mentioned earlier
  is an assumption and plays no part in the result.
- Until a result exists, the screen says "probability not yet estimated".

2026 is reserved for the first evaluation of this signal's outcomes on data outside
development. It is opened once, with the rule frozen, using cases published from
2026-01-01. A favorable development result is called consistent only if the 2026
estimate is also above 0. Disclosure: on 2026-12-26 Claude computed the BTC and ETH
daily return correlation (0.80) on data running to 2026-06-07. It is not a signal
outcome, but the period is not entirely unseen.

### 6. Eligible cases, BTC and ETH, 2017-08 to 2025-12

No hit, miss or return was computed. "Before" is the pre-correction baseline: this same
rule without the broken-trend correction, as in commit `cbefea3`. "After" is the current
proposal. "Final" removes cases whose window crosses into 2026 or misses a candle.

#### Research cases

| | Bullish high | Bullish ordinary | Bearish high | Bearish ordinary |
| --- | --- | --- | --- | --- |
| 4h before, all | 98 | 228 | 101 | 233 |
| 4h before, window ends in 2025 | 98 | 227 | 99 | 233 |
| 4h before, final | 98 | 222 | 96 | 233 |
| 4h removed / added, all | 31 / 4 | 51 / 15 | 26 / 7 | 66 / 21 |
| 4h removed / added, final | 31 / 4 | 51 / 15 | 24 / 7 | 66 / 20 |
| **4h after, all** | 71 | 192 | 82 | 188 |
| 4h after, window ends in 2025 | 71 | 191 | 81 | 187 |
| **4h after, final** | 71 | 186 | 79 | 187 |
| 1D before | 14 | 71 | 14 | 45 |
| 1D removed / added | 3 / 0 | 15 / 1 | 4 / 0 | 13 / 0 |
| **1D after** | 11 | 57 | 10 | 32 |

#### Screen alerts

| | 4h bullish | 4h bearish | 1D bullish | 1D bearish |
| --- | --- | --- | --- | --- |
| Before, all | 148 | 158 | 20 | 15 |
| Before, final | 146 | 153 | 20 | 15 |
| Removed / added, all | 38 / 1 | 46 / 3 | 5 / 0 | 4 / 0 |
| Removed / added, final | 38 / 1 | 44 / 3 | 5 / 0 | 4 / 0 |
| **After, all** | 111 | 115 | 15 | 11 |
| After, window ends in 2025 | 110 | 114 | 15 | 11 |
| **After, final** | 109 | 112 | 15 | 11 |

On daily candles no window crosses into 2026 and no candle is missing, so "all" and
"final" are equal.

- Removed four-hour alerts, 84: in 61 the trend's own level was already broken at the
  close of the signal candle; 23 came while waiting for recovery after an earlier break,
  18 of them in a structure that would otherwise read ranging. Daily, 9: 5 and 4.
- Added: the correction never creates a reaction. Every added case or alert was already a
  reaction before, silenced by an earlier one within five days that is now gone. For the
  same reason 10 four-hour research cases leave although they are still reactions: an
  added case now silences them.
- After the correction, 152 of the 226 four-hour alerts are research cases; 74 follow
  another reaction within five days and are not measured by the comparison (P-08). One
  high-volume research case is silenced on screen. Daily: 21 of 26, and 5.

Share of candles by condition, 4h before and after: rising 31% and 25%, falling 27% and
21%, ranging 12% and 10%, indeterminate 30% and 44%. Daily indeterminate: 27% and 42%.

#### Evidence available

Cases per band after the correction and both exclusions, near, middle and far, high /
ordinary. 4h bullish: 13/80, 19/60, 39/46. 4h bearish: 14/86, 16/63, 49/38. No band
needs merging. If cases were independent, BTC and ETH alone could reliably detect
differences of about 25 points (bullish) and 26 points (bearish), against 21 and 22
before. An inconclusive result is the likeliest one until more assets are added, and
assets that move together add less than their number.

1D bullish: 0/25, 6/22, 5/10. 1D bearish: 0/15, 4/11, 6/6. All bands merge into one, so
**both daily comparisons are inconclusive by rule with BTC and ETH alone**. That is a
lack of evidence, not evidence against daily signals.

#### Earlier steps, historical

Four-hour research cases, all, high / ordinary:

| Rule added, cumulative | Bullish | Bearish |
| --- | --- | --- |
| Published diagnostic | 172 / 344 | 157 / 355 |
| Two separate touches, touch candles excluded | 154 / 321 | 139 / 327 |
| Mixed structures split into ranging and indeterminate | 117 / 233 | 108 / 247 |
| One zone, fixed before the candle opens (pre-correction baseline) | 98 / 228 | 101 / 233 |
| Broken trend is indeterminate (current) | 71 / 192 | 82 / 188 |

### 7. Two timeframes

What is counted in candles describes the shape of the chart and scales with the
timeframe. What is counted in elapsed time describes the question asked of a signal and
is the same for both.

| Parameter | Counted in | 4 hours | 1 day |
| --- | --- | --- | --- |
| Pivot confirmation, 3 | Candles | 12 hours | 3 days |
| ATR, 14 | Candles | 2.3 days | 14 days |
| Volume mean, 20 | Candles | 3.3 days | 20 days |
| Zone history, 120 | Candles | 20 days | 120 days |
| Earlier history required, 150 | Candles | 25 days | 150 days |
| Evaluation window, 5 days | Elapsed time | 30 candles | 5 candles |
| Spacing between signals, 5 days | Elapsed time | 30 candles | 5 candles |

Recommended default: the same candle counts and the same five days on both. It is the
simplest choice, needs no separate tuning for daily candles and was made before any
outcome was seen. Its weak point is that five daily closes leave little room to reach a
target, so more daily cases may end unresolved. They count as cases, not as hits.

Daily context beside a 4-hour signal uses the last daily candle closed at or before the
moment the 4-hour signal is published. The day still open is never used.

| Label on screen | When |
| --- | --- |
| Agree | The daily direction is the same as the 4-hour signal |
| Disagree | It is the opposite |
| No daily direction | The daily condition is ranging or indeterminate and there is no new daily signal |

The daily direction is that of a signal issued by that last daily candle; otherwise
rising counts as bullish and falling as bearish. The label informs the reader. It never
creates, confirms or blocks a signal, and it is not part of the evaluation. Example:
"1D: rising, no new signal. 4h: bullish support bounce confirmed by volume. They agree."

### 8. Recommended wording

> D2 is decided as rule 1.0, defined in sections 1 to 5 and 7 of "Rule 1.0-draft" in the
> D2 paper. On 4-hour and daily candles, a signal is a price reaction at support or
> resistance confirmed at the close by volume of at least 1.5 times the mean of the
> previous 20 candles. A trend whose last confirmed low, or high in a falling trend, is
> broken by a close becomes indeterminate at that close and publishes no signal; it can
> be classified again only after a new pivot high and a new pivot low are both confirmed
> after the break, as defined under "Broken trend and recovery". Each signal is judged
> over the five days after publication. Four comparisons, 4-hour and daily, bullish and
> bearish, are reported separately, high against ordinary volume, within fixed distance
> bands. A result is favorable when the estimated improvement is at least 10 percentage
> points and its 98.75% interval lies above zero. This is evidence of improvement, not
> of its exact size or of profitability. Where cases are too few the result is
> inconclusive, and the signal is shown with its probability not yet estimated. 2026 is
> reserved for the first evaluation of this signal's outcomes outside development. The
> parameters may be revised; any change after outcomes are inspected is a new rule
> version. Signals place no orders. This decision authorizes no block.

---

## Outcome — 2026-12-26

DECIDED by the owner as rule 1.0, with the wording above. The frozen reference is
[V2_D2_RULE_1_0.md](V2_D2_RULE_1_0.md). The words draft and OPEN above record the state
when this paper was reviewed.
