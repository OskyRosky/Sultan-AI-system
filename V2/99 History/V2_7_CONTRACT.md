# V2.7 — Contract of Market and Asset

- Written by Claude (Web) on 2026-12-30. Step 1 of [V2_7_WEB.md](V2_7_WEB.md), which governs. Not audited.
- Code: `V2/10 Web/database/web.sql` and `roles.sql`. If this page and the code differ, it is an error of this page.
- **Nothing of it exists in the owner's database.** It has only been created on disposable servers, with invented data.

## What the server of the web can ask

| Function | Gives | Rows |
| --- | --- | --- |
| `web.market(pair)` | State of the data, condition, zones, volume and signal of the last candle | One for each asset and timeframe, always; 58 without a pair |
| `web.signals(pair, timeframe, current)` | Visible signals with the levels of their first issuance, and the revised ones beside them | Those that can be seen, and no count of the others |
| `web.candles(pair, timeframe, until, count)` | Prices, volume and its mean. No signal, reaction, zone nor level | 1 to 500; anything else, none |
| `web.status()` | Clock, last runs, and what is reserved | One |

`web._visible()` is the only filter, `web._gate()` the only lock and `web.clock()` the only clock. `sultan_web` cannot execute any of the three.

## Market, and the head of Asset

| On the screen | Field of `web.market` | Origin in the engine | Rounding | If it is missing, old or not available |
| --- | --- | --- | --- | --- |
| State of the data | `data_state`, `behind`, `last_closed_at` | Last candle calculated against the last one that closed, by `web.clock()` | Whole candles | Always there: next table |
| Condition | `condition` | `structure_final.condition_after`, the market after that close | Word | With `enough_history` false: "fewer than 150 earlier candles". Otherwise nothing, with the state of the data |
| Signal of the candle | `candle_signal` | A visible one, `issued`, on that candle | Word and shape | `none`: "Sin señal confirmada nueva en esta vela", the same for all, never with the reason of the engine |
| Price | `close` | `candles.close` | R1 | Empty, with the state of the data |
| Volume, mean, ratio | `volume`, `volume_mean`, `volume_ratio` | `candles.volume_base`; `indicators_final.volume_prev_mean_20`, `volume_prev_ratio_20` | R2, R3 | "Sin volumen de referencia" |
| Zones, with the date of the candle | `support_*`, `resistance_*`, `closed_at` | `structure_final` of that candle | R1 | "Sin zona cerca" |
| Last signal | First row of `web.signals` that is not silenced | Below | — | "Sin señal confirmada en 5 días", the same for all |

| `data_state` | When | What is shown |
| --- | --- | --- |
| `current` | The last candle that closed is calculated and can be verified | The figures |
| `waiting` | One is not read yet | The former figures, dimmed, and the hour of the new one |
| `old` | Two or more | The same, and how many |
| `old, only its date` | Its last candle closed 120 hours ago or more | The date and nothing else |
| `no definitive reading` | `unread_reason`: `second read`, `structure`, `signals` or `clock` | The reason. No condition, price nor zone |
| No answer, an error, or 5 seconds | Known by the server and not by the database | "Sin conexión", never the detail, and what was on the screen loses its label of current. **To be built in step 3** |

## A signal

| On the screen | Field of `web.signals` | Rounding | If it is missing |
| --- | --- | --- | --- |
| Can it be shown | `can_be_shown` | — | False: "Esta señal no se puede mostrar", and every other field is empty |
| Side | `side` | Word and shape | — |
| State, verification | `state`, `verification`; `doubt` says which part | Two labels, in words | A pair of words that is not in the closed list: it cannot be shown |
| Hour | `published_at`, `candle`, `window_end` | Minute, in Costa Rica and in UTC | A date that is not the close of its candle: hidden |
| Zone, close, invalidation, target, distance | Those of its first issuance | R1; distance, two decimals | Never issued: those of its first decision |
| Volume | `volume`, `volume_mean`, `volume_ratio` | R2, R3 | — |
| Revised levels | `revised_*`, with `revised_at` | R1 | Empty: not revised |
| Daily context | `daily_context`, `daily_candle` | Word | "No aplica" on 1D. `unavailable`: "no disponible" |
| Its reason | `daily_reason` | Word | Empty: only the label. The page does not say why |
| Warnings | `volume_note`, `both_sides`, `late`, `corrected` | Words | — |
| Origin, rule | `origin`, `rule` | Word | — |
| Drawn on the chart | `on_chart` | — | False: told in words and not drawn |
| Probability | None | — | "Probabilidad aún no estimada" |

## Chart

| On the screen | Field of `web.candles` | Missing |
| --- | --- | --- |
| Candle and volume | `open`, `high`, `low`, `close`, `volume` | — |
| Mean of the 20 before | `volume_mean` | The line is cut and never joined |
| Gap | `missing_before` | Empty places with their number |
| Without second read | `final` false | Drawn, with its label |

The zones of the last closed candle begin where they were known and are not drawn over earlier candles.

| Rounding | Rule |
| --- | --- |
| R1, price | Two decimals from 1,000 on; five significant figures below |
| R2, volume | One decimal, in thousands, millions or billions |
| R3, ratio | Two decimals, **cut and not rounded**: 1.499 is never read as 1.50, which is the limit of the rule |

## Where it is stricter than the scope, and where something does not fit

| Matter | What was found | What was done |
| --- | --- | --- |
| Source of the state | The scope names `signals_now` and `signals_today`. `signals.sql` drops both when its text changes, as with S7: a permission on them would be lost that day | The functions call `signals_shown`, of which `signals_today` is only a name, and make again the question of `signals_now`. A test compares the 58 series |
| **The opening of 2026** | **The scope says that V2.4 writes one record and that the function reads it. As built, V2.4 writes `V2_4_OPENING.json` in Git and nothing in PostgreSQL. The same with its registration** | `web.records` receives them, and is empty. **Who copies them there, and how it is checked, has to be decided before the real connection.** Until then, closed |
| Reason of the daily context | Taking the reason away only when it names a hidden signal would tell that there is one | It is taken away for every signal whose daily candle is out of its 120 hours, whether it names one or not |
| Text of the engine | `explanation`, `reason` and `warnings` can name other signals | They are not given. The page writes its sentences with the fields |
| Compiling of queries (`jit`) | It took 3 to 4 seconds of the 5 allowed | Off in these functions |
| V2.4: design and built | `from_utc`, `to_utc`, `limits.order` are `first_moment`, `last_moment`, `limits.n`; `readings` without `sentence`; `followup` without `version`; intervals of the shares in `detail` | For step 6. The one that is built wins. Block 4 is not touched |

## What of criteria 8 and 9 is tried, and what is not

| Criterion | Tried, on disposable servers | Not tried |
| --- | --- | --- |
| 8 | The four functions give the same answers with the hidden signals and without them: every asset and timeframe, ranges of 1 candle to 500, addresses of hidden ones, of none and badly written; one second around the 120 hours; series stopped for 119 and 121 hours; clock behind; silenced and daily context that name a hidden one; unknown and empty values; each fault of the opening; a valid opening | The pages, their addresses, the detail of a signal, the list with its filters, Data and Results: they do not exist. The bytes that a browser receives. The hour of the answers |
| 9 | Effective privileges by catalogue; attempts with the read-only setting off, all with `42501`; every sequence before and after; functions, owner, `search_path` and `PUBLIC`; false temporary tables; a function of the user in the query; permissions of the others before and after; S7 put in after the web | The owner's server, its version and what `PUBLIC` has there. `pg_hba.conf`, the password and the other databases. That the page opens only on his Mac. Secrets in what the browser receives |

**No criterion is delivered by this page.** 8 and 9 stay Open until the rest is there.
