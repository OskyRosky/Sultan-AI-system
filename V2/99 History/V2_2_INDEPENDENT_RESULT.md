# V2.2 criterion 5 — Second implementation: result and its limits

Prepared by Claude (Build) on 2026-12-27. The owner asked for an isolated session
instead of another chat. Isolation could not be guaranteed, and on that basis he changed the text of the criterion and accepted it the same day.

## Was the author isolated?

**Not with a guarantee.** A separate session of another Claude model (Sonnet; Build is Opus) wrote it on 2026-12-27.

| Question | Answer |
| --- | --- |
| Conversation of Build | It did not receive it, but the tool copied into its context the owner's messages on the state of the project, names of memory files and names of three documents. Declared by the author. None says how the rule is coded or what it gives |
| Technical material | Only the package `V2_2_clean_room.zip`, SHA-256 `605e9f48…`, in a separate machine without the repository |
| Could it have opened something else? | Yes. The limit was an instruction, not a barrier: the tools were within its reach. A technical barrier was tried and the environment did not allow it |
| What it says it used | The package, a terminal and Python without libraries. It declares that it opened nothing else. Build has not seen a complete log of its actions |
| Another weakness | Both models come from the same company and may share a way of reading a text |

Code and readings, as delivered: [implementation](../02%20Data%20Platform/independent/implementation.py) and
[readings](../02%20Data%20Platform/independent/READINGS.md). It was written before Build compared anything, and was not changed.

## Result

Six assets, two timeframes, 114,207 candles with enough history. `independent.py compare` and `explain`:

| Column | Rows that differ |
| --- | --- |
| Support and resistance zones | 0 |
| Reactions, both sides | 0 |
| Volume ratio and both distances | 0 |
| Condition that judges the candle | 0 |
| Column `condition` as delivered | 10,134, explained below |

**The difference is one of moment.** Rule 1.0 has two conditions for a candle: the one that judges it, with the pivots known
before it opens, and the one after its close, which adds the pivot that the candle itself confirms. `structure.py` stores the
first. The author delivered the second, which is what the brief of Build asked for ("at the close of the candle") and what
the example of the rule shows for candle 190. His program follows both: the first is equal in every row, and the
two moments differ in exactly those 10,134.

**His condition after the close is wrong in 568 candles, because of the ATR.** ChatGPT found it in round 4; the first version of this page
blamed a decimal in one candle and was wrong. After the close of `t`, the next candle to judge is `t + 1`, and its ATR is that of the 14
candles before it, `t` included. The reference does that, with `s.atr[t - 1]` for the state of position `t`. His program calculates the
ATR of the candles before `t` once (line 132) and uses it again after the close (line 190). It is his reading R2, declared.

| Condition after the close, 114,207 candles | Differ |
| --- | --- |
| His, against the calculation with the same ATR as his | 0 |
| His, against the calculation with the updated ATR | 568 |
| Updated ATR, against the frozen reference: those 568 and 30 more of each series | 0 of 926 |

With the updated ATR, the two moments of a candle differ in 10,598 rows, not 10,134. PEPE 4h of 2023-07-30 08:00 is one of the 568: its lows
differ by 0.03 millionths; the ATR before the candle is 0.0307 and the updated one 0.0300. There the updated ATR is also an exact tie, which the
reference resolves as indeterminate by its last decimal. That is a detail of one candle, not the cause.

His program is kept as he delivered it, SHA-256 `bdaa9084…`. The right calculation is `market/condition_after.py`, with
`test_condition_after.py`; the test fails if the older ATR is used. Repeat with `independent.py explain`.

## Finding F-12, by Build

`market.structure.condition` is right for reactions and signals, and its description is not precise: it is not the condition
after the close. Two consequences, none on a reaction:

- `market.reading` can show the condition one candle late, when that candle confirms a pivot: about 9% of the candles.
- The daily context of a 4h signal (rule, section 7) needs the condition **after** the close, as the reference does.

The calculation of the second condition is ready and tested, apart from `structure.py`, which has no change. The daily job does not use it yet:
storing it and showing it belong to [V2.3](V2_3_SIGNALS.md).

## Decision of the owner, 2026-12-27

He approved the new text of criterion 5, "acknowledging that isolation was not guaranteed". The result may be quoted as a second
implementation that agrees, never as an isolated or fully independent one.
