# Signal rule 1.0: independent implementation

Run `python3 implementation.py` (standard library only) to write `output/`. Run `python3 checks.py` to repeat the checks.

## 1. Places where the text can be read in two ways

| # | Sentence that causes it | Reading chosen (alternative) |
| --- | --- | --- |
| R1 | "Everything except its own prices and volume is known before it opens. The condition also uses the close of `t`, for the broken-trend rule only." against the brief's "at the close of the candle" and the example "190 ... new high confirmed \| Falling" (column "Condition after its close") | Two states. Reactions on `t` are judged with pivots confirmed before `t` opens, plus the close of `t` for a break. The `condition` column is the state after the close of `t`, including a pivot that `t` confirms. (Alternative: the column shows the judging state.) The two differ on 10,134 of 114,207 rows with 150+ earlier candles, so check this first if `condition` differs. |
| R2 | "Both lower: falling. Otherwise ranging if each pair differs by at most 1 ATR" (ATR is "the 14 candles before `t`") | The after-close state of `t` uses the ATR of `t`. (Alternative: the ATR including `t`.) |
| R3 | "Allowed \| Bullish in rising or ranging; bearish in falling or ranging; none in indeterminate" | A reaction is written only if its side is allowed. So a break candle shows no reaction at all. (Alternative: report the price pattern whatever the condition.) |
| R4 | "A close strictly below that low ..., at `t` or at any candle since that pivot" with "confirmed by a candle that closes after the breaking close" | A new structure can find that its level was already crossed some candles earlier. The breaking close is that first crossing, so pivots confirmed after it already count for recovery. No earlier row is changed. (Alternative: the breaking close is the candle where it is noticed.) |
| R5 | "While broken, the condition stays indeterminate." | No new level or break is tracked while broken; the recovery clock never restarts. |
| R6 | "For each pivot low of the last 120 candles, the pivot lows within 0.25 ATR of it" | Both the anchor and the members are pivots at candles `t-120` to `t-1`, confirmed before `t` opens. |
| R7 | "Between two consecutive pivots of the group, at least one candle strictly between them closes at or above ..." and "The touch candles never supply that close" | One consecutive pair with such a close is enough (not every pair). Consecutive means consecutive in time among group members. "Touch candles" are the two pivot candles. |
| R8 | "ties go to the group built from the most recent pivot" | "Built from" is the anchor pivot of the group (not the newest member). |
| R9 | "Simple mean of the true range of the 14 candles before `t`" | The first candle of a file has no previous close, so its true range is high minus low. It only affects early history. |
| R10 | "For each pivot low ... At least two" against the example "Adding 48,200 between them gives 47,950 to 48,450" | Literal: every anchor makes its own group, including overlapping subsets. The three example lows therefore also give 47,850-48,350 and 48,050-48,550, and "Zone used" picks among all three. The example names only the middle anchor's zone. (Alternative: drop or merge groups contained in a larger one.) This can change zones and reactions. |
| R11 | "The previous close is not below the zone" | Previous close >= lower edge (mirror: <= upper edge). |
| R12 | "A low not above the lows of the three candles before and the three after it." | Literal: equal neighbouring lows are each a pivot, and each counts in "the last two". |
| R13 | "Zone used \| The qualifying zone nearest the previous close" | Any qualifying support zone can be chosen, even one above price (mirror for resistance). Zones are computed whatever the condition. |
| R14 | Section 7: "Spacing between signals, 5 days" | Not applied: the extract defines no spacing rule and no output column needs it. The same for the evaluation window and the target. |

Smaller conventions: fewer than two pivot highs or lows gives `indeterminate`. `volume_ratio` is filled once per row, for either side. `support_distance` is (close - support_low) / ATR and `resistance_distance` is (resistance_high - close) / ATR. Sums use `math.fsum`.

## 2. Checks run (all passed on the delivered code)

- **Later candles do not change earlier rows:** for each of the 12 series, the run on the first N candles equals the first N rows of the full run, for 28 or 29 values of N (very short, around 150, spread through the series, and near the end). This is a sample of N, not every N.
- Written files equal a fresh run; times and row order match the input; all cells are empty for the first 150 rows.
- Zone examples of the rule: the first two hold as written. The third holds for the middle group, and is chosen when the previous close is inside all three zones (see R10).
- Broken-trend example, replayed on synthetic candles built to match the table: rising at 179, indeterminate from 180, falling at the close of 190, indeterminate in between, rising at the close of 203.
- Input: times strictly increasing, no inconsistent OHLC. Missing candles (left unfilled): BTC 4h 8, ETH 4h 8, ADA 4h 7, LINK 4h 4. One zero-volume candle each in BTC 4h and ETH 4h.
- Nothing about what price did after a reaction was calculated.

## 3. Statement, tools and other information

"I worked only with the package. I have not seen any code, result or other document of the project."

This is true for code, output and document contents. It needs this disclosure, because some project information was placed in my context without my asking:

- Background copied from the session that started me: the user's messages about project status, including a roadmap saying V2.2 has 7 of 9 criteria verified with independent validation and an automatic run pending, a commit identifier, an audit round, and remarks on efficiency, a TradingView dependency, data collection and a frozen rule 1.0.
- A memory snapshot (user profile, preferences and the names and one-line descriptions of memory files; I read none of the files).
- The attached project's description and the names of three project documents (not opened).

None of it says how the rule is implemented or what it outputs, and I used none of it for the readings.

Tools used: Bash and Write, plus the hand-back of the final report. Python standard library only. No web, memory, project, computer, browser or agent tools. One check run exceeded the two-minute limit and was moved to the background by the harness; I stopped it and reran it in parallel. The harness stored its log under /tmp, which I did not open. It was also stopped by its own 110-second timeout.
