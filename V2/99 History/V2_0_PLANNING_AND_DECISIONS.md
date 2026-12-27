# V2.0 — Planning and Decisions

- Chat: General
- Type: Planning
- Phase: see `MASTER_STATUS.md` §9 (the only place where the phase is recorded)

## Scope

Decide what V2 builds and under which rules, before any implementation starts.
Out of scope: product code, governance flag changes, edits to the Blueprint or
Investment Memo.

## Gates

Dated entries only. `By` names who gave the gate, not who typed it.

| Gate | Date | By | Statement |
| --- | --- | --- | --- |
| Opened | 2026-12-26 | Documented in MASTER_STATUS §1 | Planning opened. Not an implementation authorization. |
| Scoped | 2026-12-26 | Claude (General) | Scope and criteria drafted; pending owner and ChatGPT review. |
| Delivered | — | — | Not given |
| Accepted | — | — | Not given |

## Acceptance criteria

`Delivery` is Open or Done; Done needs a link to an existing evidence file.
`Audit` is Pending, Verified or Rejected and must match the audit record.

| # | Criterion | Evidence | Delivery | Audit |
| --- | --- | --- | --- | --- |
| 1 | Options papers for D1, D2 and D3 checked against the repository | [D1 paper](V2_D1_HISTORICAL_UNIVERSE_OPTIONS.md), [D2 paper](V2_D2_MULTIPLE_TESTING_OPTIONS.md), [D3 paper](V2_D3_INSTRUMENT_MANDATE_OPTIONS.md); addenda of 2026-12-26 | Done | Verified |
| 2 | D1 decided by the owner and recorded | [Decision log](V2_DECISION_LOG.md), 2026-12-26 | Done | Verified |
| 3 | D2 decided by the owner and recorded | [Decision log](V2_DECISION_LOG.md), 2026-12-26; [rule 1.0](V2_D2_RULE_1_0.md) | Done | Verified |
| 4 | D3 decided by the owner and recorded | [Decision log](V2_DECISION_LOG.md), 2026-12-26: first delivery is signals only; execution instrument deferred as D3-E | Done | Verified |
| 5 | V2 end condition made unambiguous (finding P-01) | [Decision log](V2_DECISION_LOG.md), 2026-12-27; `MASTER_STATUS.md` §2 | Done | Pending |
| 6 | Duplicate OI-06 identifier resolved (finding P-02) | — | Open | Pending |
| 7 | V2.1 scope and acceptance criteria written | [V2.1 record](V2_1_DATA_AND_FEATURES.md), corrected 2026-12-26 | Done | Verified |

Criterion 7 was rejected on the first V2.1 draft and verified on the corrected scope. Both
verdicts stay in the audit record. Criteria 5 and 6 are still open.

## Findings

| ID | Severity | Finding | State |
| --- | --- | --- | --- |
| P-01 | High | MASTER_STATUS §2 and the decision log say V2 ends when all five gate conditions hold. The milestones and OI-06 expect a working MVP with a failed campaign to be reportable. As written, V2 could not close if the strategy loses. Since 2026-12-26 the first delivery may close on its own; the closure of V2 as a whole was undecided until 2026-12-27, when the owner answered it. | Answered by the owner, 2026-12-27; audit pending |
| P-02 | Medium | OI-06 already exists in the Stage 11 register as "Scaling gate definition" and is open. The V2 question on failed campaigns reuses the same ID. | Open |
| P-03 | Medium | D2 is worded as "before or after" in MASTER_STATUS and the log. The decision also needs method, hypothesis family and acceptance rule. | Corrected in rev 0.11; D2 decided 2026-12-26 |
| P-04 | Low | The feature snapshot ends 2026-06-07 (1d) and 2026-06-08 (4h). Curated BTC and ETH candles were current on 2026-12-26, but the Prefect event error persists. PostgreSQL was not tested. | Open, V2.1 |
| P-05 | Medium | MASTER_STATUS §1 barred any block before D1–D3 while §3 let web work on fixtures start. Rev 0.6 applied §1. | Resolved: owner approved the rule 2026-12-26; Web brief aligned |
| A-01 | High | Review by the owner and ChatGPT: planning opening, technical dependency and authorization were not distinguished. | Corrected in rev 0.6; cycle approved by the owner 2026-12-26 |
| A-02 | High | Same review: the generator accepted `Delivered` with open criteria, and `Accepted` without audit record or owner acceptance. | Corrected; cycle approved by the owner 2026-12-26 |
| A-03 | Medium | Same review: no links to evidence, and `--check` missed edits to the visible board. | Corrected; cycle approved by the owner 2026-12-26 |
| A-04 | High | ChatGPT audit of D1: the effect of a daily exclusion on an open position, and when the asset may return, are not defined. | Open positions carried to execution planning by the owner 2026-12-26. Return rule: V2.1 record, O-1 |
| A-05 | High | Same audit: cut-off time, time zone and effective execution time are not fixed, for the monthly list and for exclusions. Risk of using future information in signals. | Open: V2.1 record, O-2 |
| A-06 | Medium | Same audit: V2.1 said "22 pairs" where D1 sets a maximum; D1 does not say whether a place freed after the cut-off stays empty; tokenised assets appear in the options paper and not in the decision. | Wording corrected in rev 0.9; the other two points open: V2.1 record, O-1 and O-5 |
| A-07 | Medium | Same audit: delisted price history, instrument identity when a ticker is reused, and data retention terms are unverified. The USD 95 cost is an estimate. | Open, V2.1 scope |
| A-08 | Medium | Same audit: Build prompt §6 lists carry-forward work and strategy logic as able to start; MASTER_STATUS §§1 and 3 require D1–D3 and a dated authorization. | Corrected 2026-12-26 at the owner's request |
| A-09 | Low | Same audit: LUNA shows hidden exposure to a fall, not a portfolio loss. Results should be labelled as evaluations of the V2 universe approved by the owner, which differs from the Memo text in selection and source. | Open: V2.1 record, O-6 |
| A-10 | High | ChatGPT review of D2: adjacent equal lows or highs can count as two reactions, and the text said "within 0.5 ATR" while the script groups within 0.25 ATR of a reference. Confirmed. | Correction proposed in the D2 paper, accepted with rule 1.0, 2026-12-26 |
| A-11 | High | Same review: every mixed structure is labelled ranging, expanding ones included. Confirmed. | Correction proposed, accepted with rule 1.0, 2026-12-26 |
| A-12 | High | Same review: no minimum improvement and no rule for favorable, unfavorable or inconclusive. | Criterion proposed, accepted with rule 1.0, 2026-12-26 |
| A-13 | Medium | Same review: publication after the close, cases still under observation, and development windows crossing into 2026 must be explicit. | Rules proposed, accepted with rule 1.0, 2026-12-26 |
| P-06 | High | Claude: high-volume cases close farther from the zone (median 0.94 and 1.05 ATR against 0.76 and 0.73), so their target is farther too. A plain comparison would mix volume with distance. | Adjustment proposed, accepted with rule 1.0, 2026-12-26 |
| P-07 | Medium | Claude: in the diagnostic, an ordinary-volume case silences a confirmed signal on the same side for five days. | Corrected: separate spacing for screen and comparison, pending re-review |
| A-14 | High | Owner and ChatGPT review: the two-touch check accepted the touch candles' own closes, so adjacent touches could pass. Confirmed. | Corrected in the diagnostic with regression checks, pending re-review |
| A-15 | High | Same review: distance bands, weights and sparse groups were not specified. | Specified in rule 1.0-draft §4, accepted with rule 1.0, 2026-12-26 |
| P-08 | Medium | Claude: 74 of 226 historical four-hour screen alerts (108 of 306 before the P-09 correction) are not research cases, because they follow another reaction within five days. The comparison does not measure them directly. | Disclosed, accepted with rule 1.0, 2026-12-26 |
| P-09 | High | Claude: the condition could still read rising or falling after price had closed beyond the last confirmed low or high. First reported as 42 of 193 four-hour alerts issued with the trend and 4 of 22 daily; that count left out the close of the signal candle itself. Counting it, 61 of 193 and 5 of 22. | Corrected at the owner's request, 2026-12-26: broken-trend and recovery rule in the D2 paper §1, included in the approved rule 1.0 |
| P-10 | Medium | Claude: with BTC and ETH alone, both daily comparisons are inconclusive by rule (11 bullish and 10 bearish high-volume cases after the P-09 correction; 14 each before). | Disclosed, accepted with rule 1.0, 2026-12-26 |
| A-16 | High | ChatGPT audit of the V2.1 draft: O-3 did not say which volume the floor uses. V1's `volume` is base volume; the traded quote amount is not stored. | Corrected in the V2.1 record: definitions, A4; scope verified in the re-audit of 2026-12-26 |
| A-17 | High | Same audit: criterion 6 did not say how an early reading differs from a final candle, and criterion 10 mixed reproducing V1 with checking corrected data. | Corrected: definitions, B4, B9, B10; scope verified in the re-audit of 2026-12-26 |
| A-18 | High | Same audit: Stage A had no concrete pilot, no monthly review, no list of what to verify and no explicit stop. | Corrected: A1 to A5; scope verified in the re-audit of 2026-12-26 |
| A-19 | Medium | Same audit: O-1, O-2 and O-4 to O-7 lacked effect, timetable and deadline, and the freshness test lacked a denominator. | Corrected: owner decisions, B6, B7; scope verified in the re-audit of 2026-12-26 |
| P-11 | High | Claude: two 4-hour candles per asset (2026-05-10 20:00 and 2026-05-11 00:00) were never read after closing, and the D2 diagnostic picks repeated versions by file name, so it reads five wrong candles per asset in May 2026. The D2 counts end in 2025 and are not affected. | Open: V2.1, B4 |
| P-12 | High | Claude: CoinMarketCap's published terms require destroying all content when a plan ends. The D1 paper assumed one paid month could be enough. | Open: V2.1, A2; affects the cost of D1 |
| P-13 | High | Claude: if past spread, supply concentration and regulatory notices cannot be recovered, no past date would be fully eligible, BTC and ETH included. | Open: measured in V2.1, A3 |

## Audit record

One row per verdict. `Criteria` is a number, a list (1, 3) or All. `Verdict` is
Verified or Rejected. The latest row for a criterion applies.

| Date | Auditor | Criteria | Verdict | Notes |
| --- | --- | --- | --- | --- |
| 2026-12-26 | ChatGPT | 1, 2 | Verified | Relayed by the owner. Read-only audit; the board matched its sources. Findings A-04 to A-09. |
| 2026-12-26 | ChatGPT | 4 | Verified | Relayed by the owner. Covers D3 for the first delivery: timestamped signals only, execution instrument deferred as D3-E. Findings A-10 to A-13 concern D2. |
| 2026-12-26 | ChatGPT | 3 | Verified | Relayed by the owner. The frozen D2 section matches commit `7dd0a7f` byte for byte, the diagnostic fingerprint matches, and the decision log contains the exact approved wording. |
| 2026-12-26 | ChatGPT | 7 | Rejected | Relayed by the owner. On the submitted V2.1 draft, in commit `53bf7f6`. Findings A-16 to A-19. |
| 2026-12-26 | ChatGPT | 7 | Verified | Relayed by the owner. Re-audit of the corrected V2.1 scope, in commit `f82b887`. The earlier rejection stays above. |
