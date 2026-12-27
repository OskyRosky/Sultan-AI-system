# Brief: implement a chart-reading rule from its text

You receive one package: this brief, `RULE.md` and twelve input files. Write a program that applies the rule
to every candle and deliver its output. Your result will be compared with another program that already exists.
**The value of your work is that you have not seen that program.** Work only with this package: do not look for
the project's repository, its code, its results or its documents, and do not ask for them.

## Input

`input/<PAIR>_<timeframe>.csv`, for BTCUSDT, ETHUSDT, SOLUSDT, ADAUSDT, LINKUSDT and PEPEUSDT, on `4h` and `1d`.
Columns: `open_time_utc, open, high, low, close, volume`. One row per closed candle, oldest first; volume is in
coins. A candle that the exchange never had is simply absent: do not fill it.

## Output

One CSV per input, with the same name, one row per input candle and in the same order. Leave a cell empty when
the rule gives nothing.

| Column | Content |
| --- | --- |
| `open_time_utc` | Copied from the input |
| `condition` | `rising`, `falling`, `ranging` or `indeterminate`, at the close of the candle |
| `support_low`, `support_high` | Edges of the support zone that the rule uses for this candle |
| `resistance_low`, `resistance_high` | The same for resistance |
| `support_reaction` | `high volume` or `ordinary volume`, if there is a bullish reaction |
| `resistance_reaction` | The same, if there is a bearish reaction |
| `volume_ratio` | Only with a reaction: volume of the candle divided by the mean that the rule names |
| `support_distance`, `resistance_distance` | Only with a reaction on that side: from the close to the invalidation, divided by the ATR |

- Every column except the first stays empty while a candle has fewer than the 150 earlier candles that the rule
  requires. What happened in those candles still counts for the later ones.
- Zones are given for every candle that has one, with or without a reaction.
- Full precision, without rounding.
- No candle may use a later one. Check it: the output of the first N candles must not change when the rest are
  removed.

## If the text can be read in two ways

Choose one reading, write it down with the sentence that causes it, and go on. An ambiguity in the rule is a
result worth having. Do not try to guess what the other program does.

## Deliver

1. The twelve output files, in one ZIP named `V2_2_independent_output.zip`, without folders inside.
2. Your code.
3. The list of the readings that you chose, or "none".
4. This statement, if it is true: "I worked only with the package. I have not seen any code, result or other
   document of the project."

Do not calculate whether price later reached a target, nor any profit or loss.
