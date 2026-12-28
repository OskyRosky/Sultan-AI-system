# V2.2 criterion 5 — Second implementation: result and its limits

Prepared by Claude (Build) on 2026-12-27. **The criterion is not claimed as met.** The owner asked for an isolated session
instead of another chat, and said that without guaranteed isolation the criterion stays pending.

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

The condition after the close was compared with the frozen reference on 288 sampled candles: 287 equal. The other, PEPE 4h of
2023-07-30 08:00, is an exact tie: two lows that differ by 1 ATR, where the last decimal of the computer decides.

## Finding F-12, by Build

`market.structure.condition` is right for reactions and signals, and its description is not precise: it is not the condition
after the close. Two consequences, none on a reaction:

- `market.reading` can show the condition one candle late, when that candle confirms a pivot: about 9% of the candles.
- The daily context of a 4h signal (rule, section 7) needs the condition **after** the close, as the reference does.

It is not corrected here, because it would touch verified results. The scope of [V2.3](V2_3_SIGNALS.md) stores the second
condition next to the first and uses each one where it belongs.

## Alternative for the owner's approval

Keep the test and say what it is. New text of criterion 5:

> A second implementation, written from the text of rule 1.0 by a separate session of another model, which received no code
> or result of the project, gives the same conditions, zones and reactions on six assets fixed in advance. What it received is
> declared, and its isolation is by instruction, not guaranteed. Every difference is explained; an unexplained one fails.

If he approves, ChatGPT decides whether this evidence meets it. If not, the criterion stays pending until a person or a
session without access to the project writes another one from the same package.
