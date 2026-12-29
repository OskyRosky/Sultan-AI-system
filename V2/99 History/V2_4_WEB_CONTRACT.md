# V2.4 — What the web will receive from the evaluation

- Design of 2026-12-29. **No table exists.** They are created in stage 7 of [the plan](V2_4_PLAN.md), and the functions for the web in V2.7, which has its own authorization.
- It follows W-1 to W-5 and the reserve of 2026 of [the scope of the web](V2_7_WEB.md).

## Principles

1. **The page calculates nothing.** Verdict, shares, intervals, sentences and warnings arrive finished. It only gives them format.
2. A figure never arrives alone: cases, interval, period, version and state come in the same row.
3. What is not published does not exist for the web: the answer is "not evaluated yet", the same whether nothing was calculated, it is being audited or it was withdrawn.
4. The tables only grow. A correction is another version, and the former one says which one replaces it.

## Tables, schema `evaluation`

It is apart from `market`. Nobody has permission on it but its owner and, to read, `sultan_web_owner`.

| Table | One row for | Fields |
| --- | --- | --- |
| `versions` | Each evaluation | `version`, `period` (development / 2026), `rule`, `from_utc`, `to_utc`, `run`, `commit`, `code_sha`, `snapshot_sha`, `cases_sha`, `result_sha`, `calculated_at`, `replaces`, `reason` |
| `publication` | Each change of state of a version | `version`, `at`, `state`, `by`, `words` |
| `comparisons` | Each of the four questions, by version | `timeframe`, `side`, `cases_high`, `cases_ordinary`, `estimate`, `low`, `high`, `verdict`, `reason`, `bands`, `weights`, `lost_draws`, `distance_left` (`C`), `label` of E-6, `conclusion` |
| `readings` | Development with 2026 | `development_version`, `reserve_version`, `timeframe`, `side`, `reading` of E-3, `sentence` |
| `shares` | Each cell of a description, and of the similar signals of E-4 | `kind`, `asset`, `timeframe`, `side`, `year`, `volume`, `band`, `group`, `total`, `open`, `excluded`, `complete`, `months`, first and last date, `hit`, `miss`, `unresolved` with their intervals, `enough` |
| `sensitivity` | Each check: without BTC and ETH, each asset out, one per candle, below 1.50 ATR | The fields of `comparisons` **without `verdict`** |
| `followup` | Each version of each new signal | `signal_id`, P, I, end of the window, D, `state`, `class`, `outcome`, `outcome_revised`, `marks`, `at`, `run`, `reason` |
| `limits` | Each limit that has to be read with the results | `version`, `order`, `text` |

**Every row of `comparisons`, `shares`, `sensitivity`, `limits` and `followup` has its `version`**, which has to exist in `versions`, and every answer of a function gives it. `followup` has its own versions: a new signal is not part of the evaluation of the past.

**`readings` has two, `development_version` and `reserve_version`.** It is given only if both are published and neither is withdrawn nor replaced. If one is withdrawn, the whole reading disappears at that moment, and not only its half. The sentence, the bands and the numbers of 2026 inside it follow the same rule, and `web.results()` answers as if 2026 had not been calculated.

- `verdict`: favorable, unfavorable or inconclusive. For 2026 it is always empty: it has a reading and not a verdict.
- `estimate`, `low` and `high`: points, with all their decimals. The page shows one.
- `hit + miss + unresolved = cases`, and `issued = open + excluded + complete`: the table refuses a row where they do not close.
- `conclusion`: what the page says. It is the verdict, or "none" if the comparison has a label of E-6. The verdict of a comparison with a label is never shown alone.
- `enough = false`: for the similar signals of E-4, the three shares are empty in the table itself, and not only hidden. In the other descriptions the shares are there, with their count and interval, and the page marks the small ones. Corrected on 2026-12-29, after ChatGPT's audit: the minimum had been applied to all of them.

## State of a version

| State | Who gives it | Does the web see it? |
| --- | --- | --- |
| Calculated | The run | No |
| Audited | ChatGPT's verdict, written with the owner's words | No |
| Published | **The owner**, with date and words | Yes |
| Withdrawn | The owner | No. The page says again "not evaluated yet", and the reason is in the record |

No process changes a state by itself. A version of 2026 needs also the opening of E-2.

## What the web asks for

Functions of the schema `web`, with the permissions of V2.7. All of them read published versions only.

| Function | Gives |
| --- | --- |
| `web.results()` | The four comparisons, their reading, the label and the limits |
| `web.result_detail(timeframe, side)` | Bands, weights, sensitivity checks and descriptions |
| `web.similar(asset, timeframe, side, candle)` | The sentence of E-4 for one visible signal, or "not enough similar signals". For one that is not visible, the answer of what does not exist |
| `web.followup()` | The sums of E-5 and their date, from 2027 |
| `web.provenance()` | Version, period, dates, rule, fingerprints and who published it |

| Answer | When |
| --- | --- |
| `not evaluated yet` | There is no published version |
| `not enough similar signals` | Fewer than 30, or than 12 months |
| `not available` | An error. Without its detail |

## What never leaves

- A result that is not published: neither in a view, a log, a notice nor a message of error. The runs write "ended" and a fingerprint, and never a figure.
- The outcome of one case or of one past signal. The web shows shares of groups, and the outcome of a signal only for those of the follow-up, from 2027.
- Something that tells whether an unpublished version exists.

## How it is tested

Each state and each empty value, with invented results; a sum that does not close; a version that is not published, asked for by each function and directly as the user of the web. For a reading, the nine combinations of the two versions: not published, published and withdrawn; only one of them gives it. A row without version, or with one that does not exist, is refused by the table. They belong to criteria 9, 11, 12 and 13 of V2.4 and to 8 and 9 of V2.7.
