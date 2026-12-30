# How each row of EXAMPLES.csv is judged

Every price is invented. One row is one signal.

| Column | Meaning |
| --- | --- |
| `published_utc` | Close of the candle of the signal, which is candle 0 |
| `close`, `invalidation`, `target` | Levels of the signal |
| `closes` | `k=price`: the close of candle `k`. Every other candle closes at `close`, which decides nothing |
| `missing`, `unconfirmed` | Candles that do not exist, and candles that wait for their second read |
| `now_utc` | The moment at which the row is judged |
| `state`, `outcome`, `decided_utc` | **The answer.** The last two are empty unless the state is `complete` |
| `why` | One sentence for a person |

1. **Candles.** `4h` candles last 4 hours and `1d` candles 24. Candle `k` closes `k` candles after `published_utc`.
2. **Window.** It has the candles that close after `published_utc` and up to 120 hours later, that moment included: 1 to 30 on `4h`, 1 to 5 on `1d`. Nothing outside it counts.
3. **State.**
   - `open`: the window has not ended at `now_utc`, or one of its candles is unconfirmed. This goes first, also if another one is missing.
   - `excluded`: it is not open, and one of its candles is missing.
   - `complete`: anything else. A window has ended when `now_utc` is its last close or later.
4. **Outcome**, looking at the closes in order. The first candle that decides ends it.
   - `hit`: a close reaches the target or goes beyond it. Exactly on the target is a hit.
   - `miss`: a close goes beyond the invalidation. **Exactly on it is not a miss**, and the row goes on.
   - `unresolved`: the window ends and neither happened.
   - Beyond means above the target and below the invalidation if `bullish`, and the contrary if `bearish`.
5. **`decided_utc`:** the close of the candle that decides. If `unresolved`, the end of the window.
