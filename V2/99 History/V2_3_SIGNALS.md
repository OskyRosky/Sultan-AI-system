# V2.3 — Bullish and bearish signals

- Chat: Build
- Type: Implementation
- Status: scope for review by ChatGPT and the owner. **Not authorized. Nothing is built**
- Phase: see `MASTER_STATUS.md` §9 (the only place where the phase is recorded)
- Rule: [rule 1.0](V2_D2_RULE_1_0.md), frozen: section 1, the "Screen" row of section 2 and the labels of section 7

## Purpose

Turn the reactions of V2.2 into signals: issue them at the close of the candle, explain them, keep them for ever, and
say "no confirmed signal" when there is none. For the owner's 29 assets, on 4-hour and daily candles.

**A signal is information.** It opens no position, places no order and promises no probability.

**Out of scope:** what price did after a signal, hits, misses, returns and the comparison of volumes (V2.4); the web
(V2.7); orders, sizes and capital (V3); any new threshold; messages to a phone or by mail.

## What it receives

| Input | Source |
| --- | --- |
| Condition, zones, reactions, volume ratio, distance | `market.structure_final` **only**: definitive candles (F-07). The table underneath is never read |
| Close, volume and time of the candle; labels of little volume | `market.candles` and `market.reading` |
| The owner's list | `market.assets` |

## Method

| Step | Rule |
| --- | --- |
| Confirmed signal | A reaction with high volume. Support gives bullish, resistance bearish |
| No confirmed signal | Everything else, ordinary volume included, with its reason |
| Condition shown | Rule 1.0 has two for each candle: the one that judges it, already stored, and the one after its close, with the pivot that the candle confirms (finding F-12). The signal uses the first. "How the market is now" and the daily context use the second, which this block stores next to it |
| Silence | An issued signal silences the same asset, timeframe and side for 120 hours by the clock. At exactly 120 hours the next one is issued. Ordinary volume silences nothing. A silenced one is stored, naming the signal that silenced it, and does not restart the count |
| Levels | Invalidation: far edge of the zone. Target: the same distance on the other side of the close. They are levels of the rule, not a forecast |
| Daily context of a 4h signal | The last daily candle closed at or before the publication, with its condition after the close. Agree, disagree or no daily direction. It never creates or blocks a signal |
| Times | `published_at` is the close of the candle, as the rule says. `issued_at` is when the system wrote it. The difference is shown |
| Origin | `live` if the candle closed after the activation of this block; `historical` if before. Never mixed in a count |
| Correction by Binance | A signal is never edited or deleted. If it no longer holds it is marked withdrawn, with date and reason; if one appears, it is issued with its real `issued_at` |
| Explanation | Text built from the stored fields: condition, zone and touches, volume against its mean, levels, daily context, warnings. In English |
| Probability | Always "not yet estimated" until V2.4 |

Warnings on the signal: little volume, volume unverified, perpetual contract (Monero), issued late.

## What the data already says

Counted with the frozen reference on the owner's candles up to 2026-12-27 12:00 UTC. No outcome was computed. The list was
chosen in 2026, so these counts carry survivorship bias and support no claim about the mandate.

| Signals after the silence | 4h bullish | 4h bearish | 1D bullish | 1D bearish |
| --- | --- | --- | --- | --- |
| BTC and ETH before 2026, as approved with rule 1.0 | 111 | 115 | 15 | 11 |
| 29 assets, before 2026 | 1,176 | 1,106 | 195 | 161 |
| 29 assets, all | 1,409 | 1,312 | 229 | 179 |

- Since 1 October 2026: 80 on 4h and 11 on 1D, about one a day among the 29 assets.
- 88 candles, 78 on 4h and 10 on 1D, issue a bullish **and** a bearish signal at once, in ranging markets where the candle
  touches both zones. See decision S-1.

## Decisions for the owner

The proposal applies if he approves it. None changes rule 1.0.

| ID | Question | Proposal | Why |
| --- | --- | --- | --- |
| S-1 | A candle that gives both signals at once | Issue both, as the rule says, with the warning "both sides". If it is the daily candle, the context of a 4h signal reads "no daily direction" | The rule silences only the same side. For the daily label its text does not foresee two; the reference takes the first of the two, by order of the code |
| S-2 | Signals of the night, while the Mac is off | Issue them when it wakes, with the delay and the warning "issued late" if it is more than 30 minutes | Same limit as the seven-day test. Nothing is lost and nobody is misled |
| S-3 | First day of the live record | The first run after the installation. Everything before it is historical | A history calculated today must not look as if it had been issued then |

Already decided: assets with little volume may signal, with a visible warning and measured apart (2026-12-27).

## Implementation sequence

| Step | Result | Check before going on |
| --- | --- | --- |
| 1. Examples | Twelve cases worked by hand from the text of the rule: both sides, 116, 120 and 124 hours, silenced, ordinary, both at once, the three labels, correction | Written before the code |
| 2. Calculation | The condition after the close, added to `structure.py` without changing any stored value; and `market/signals.py`: signals, silence, levels, context. No database | Examples, equality with the frozen reference, and `check_structure.py` with no difference |
| 3. Record | Tables `market.signals` and `market.signal_events`, to which rows are only added; view `market.signals_now`, one row per asset and timeframe | Tests on a disposable PostgreSQL |
| 4. Daily job | New last step of `update_market.py`, after the data is saved and verified | Installed between two runs. A failure here cannot stop or alter the candles |
| 5. Live | 48 hours of normal runs | Evidence from the owner's database |
| 6. Audit | ChatGPT, then the owner's acceptance | — |

The seven-day test goes on in parallel. It measures when candles become final, which happens before step 4, and its code
is not touched.

## Gates

Dated entries only. `By` names who gave the gate, not who typed it.

| Gate | Date | By | Statement |
| --- | --- | --- | --- |
| Scoped | 2026-12-27 | Claude (Build) | Scope drafted at the owner's request; pending ChatGPT's and the owner's review |
| Authorized | — | — | Not given |
| Delivered | — | — | Not given |
| Accepted | — | — | Not given |

## Acceptance criteria

`Delivery` is Open or Done; Done needs a link to an existing evidence file. `Audit` is Pending, Verified
or Rejected and must match the audit record. All are mandatory.

| # | Criterion | Evidence | Delivery | Audit |
| --- | --- | --- | --- | --- |
| 1 | On the candles of the 29 assets and both timeframes, the issued signals equal those of the frozen reference in candle, side, zone, volume ratio and distance. For BTC and ETH before 2026 they are 111 and 115 on 4h, and 15 and 11 on 1D | — | Open | Pending |
| 2 | Silence of 120 hours by asset, timeframe and side, exact at the limit. The opposite side, the other timeframe and ordinary volume silence nothing. Every reaction with high volume is either issued or silenced, and a silenced one names the signal that silenced it | — | Open | Pending |
| 3 | Every signal carries side, asset, market, timeframe, publication and issue times, condition, zone, volume and its reference, invalidation, target, rule version and explanation. An independent calculation from the candle and the zone gives the same levels, and the text says nothing that the fields do not | — | Open | Pending |
| 4 | No later candle is used. Recomputed at dates fixed in advance without the later candles, the signals up to each date are identical, daily context included; the test catches deliberate leaks | — | Open | Pending |
| 5 | Only definitive candles give signals. With a candle not confirmed, its own or an earlier one, nothing is issued until it is. The code reads no structure except `market.structure_final`, and a test fails if that changes | — | Open | Pending |
| 6 | The record only grows: editing or deleting a signal is refused by the database. A correction withdraws or adds, with date and reason. Running twice, or two at once, duplicates nothing. Live and historical are never mixed | — | Open | Pending |
| 7 | The condition after the close equals the frozen reference on dates fixed in advance and on every signal of 4h, for its daily context; the values verified in V2.2 do not change. Labels are right in every case of the examples: the three of the daily context, both sides at once, little volume, volume unverified, perpetual contract and issued late | — | Open | Pending |
| 8 | Each of the 58 series always shows one state: bullish, bearish, both, or no confirmed signal with its reason, among them silenced, ordinary volume, condition that does not allow it, no reaction, not enough history and no definitive candle | — | Open | Pending |
| 9 | Live for at least 48 hours: every run of the job treats every new definitive candle, and each signal is issued in the same run in which its candle becomes definitive. If no signal appears, that is said, and the complete path is shown on a disposable database with real candles | — | Open | Pending |
| 10 | The collection is not affected: 29 assets up to date in every run, and a deliberate failure of the new step leaves candles, confirmations and structure as they were and is noticed | — | Open | Pending |
| 11 | One report with the counts per asset, timeframe, side and year: issued, silenced and withdrawn; with and without little volume; Monero apart; and the notice of survivorship bias, without any claim about the mandate | — | Open | Pending |
| 12 | No hit, miss, target reached, return or probability is computed, 2026 included. No order, no spending. Rule 1.0, V1 and the governance flags unchanged | — | Open | Pending |

## Audit record

One row per verdict. `Criteria` is a number, a list (1, 3) or All. `Verdict` is Verified or Rejected. The
latest row for a criterion applies.

| Date | Auditor | Criteria | Verdict | Notes |
| --- | --- | --- | --- | --- |

## Owner acceptance

Not given.
