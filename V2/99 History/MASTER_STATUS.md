# Sultan AI Trading System — V2 Master Status

- Document revision: 0.93
- Created: 2026-12-26 (America/Costa_Rica)
- Phase: V2 — Minimum Viable Product. PLANNING IN PROGRESS (block V2.0,
  started 2026-12-26); IMPLEMENTATION: V2.1 in
  progress, V2.2 accepted and V2.3 in progress, all on 2026-12-27. V2.7 in
  progress since 2026-12-30: with his real public prices since 2026-12-31,
  and without real signals.
- Predecessor: V1 closed as Proof of Concept, owner acceptance 2026-12-12,
  closure commit `0795c67`. Full record in `V1/99 History/`.

This is the primary tracking reference for V2. Keep it current while work is
in progress, not only at the end. The V1 recovery of December 2026 cost two
days because state lived in conversations instead of the repository.

---

## 1. What V2 is

V1 proved the architecture works. V2 makes it work for real, with everything
verified, but without committing capital. V3 is live trading with money.

| Version | Goal | State |
| --- | --- | --- |
| V1 | Architecture, contracts, governance, honest blocked states | CLOSED 2026-12-12 |
| V2 | Everything functional and corroborated; paper trading real; no capital | V2.0 PLANNING IN PROGRESS; V2.1 AND V2.3 IN PROGRESS; V2.2 ACCEPTED |
| V3 | Live trading with real capital, scaling | FUTURE |

V2 does not rebuild V1. It matures what exists.

V2 has two start dates and they are not interchangeable. Planning started
2026-12-26, when the three V2 chats were opened. Implementation starts when
the first Build or Web block is authorized, which cannot happen before D1, D2
and D3 are decided. Deciding all three makes authorization possible; it does
not grant it. §3 separates the four conditions involved. Reporting "V2 in progress" without that distinction
overstates what exists, which is the failure mode this document exists to
prevent. This file is authoritative on V2 state: where a chat prompt or a
report disagrees with it, this file is right and the other is stale.

### First delivery

Confirmed by the owner on 2026-12-26. Real market data, visual market analysis,
and explained, timestamped bullish and bearish signals. The system identifies
rising, falling or ranging conditions, marks support and resistance zones, shows
the price action and volume evidence behind each signal, and can say "no
confirmed signal".

It covers two timeframes for every eligible asset, 4 hours and 1 day, each with its own
bullish, bearish and "no confirmed signal" states.

It issues and records signals only. A sell signal is a bearish or exit condition, not a
short or an order. Order execution belongs to V3 and needs separate owner
authorization. Paper trading, agent execution, capital
allocation and Motor C are outside it, and no later delivery is committed. V2 still commits
no real capital.

---

## 2. Where V2 ends

Decided by the owner on 2026-12-27 (finding P-01): V2 can close even if the strategy does not earn money,
provided that the system works and the measurement is honest: milestones 1 and 2 below. The first delivery
can close earlier, on its own acceptance criteria.

The Investment Memo promotion gate is unchanged and is not needed to close V2. It is the gate to real money,
in V3. Its five conditions, all simultaneously:

| # | Criterion | Threshold |
| --- | --- | --- |
| 1 | Positive paper PnL | 4 weeks |
| 2 | Executed trades | minimum 20 |
| 3 | Maximum drawdown in paper | below 15% |
| 4 | Backtest/paper gap | below 20% |
| 5 | Kill-switch | tested and working |

Source: `V1/01 Blueprint + Memo/Investment_Memo_Trading.docx` §7.2. The
Markdown summary `01_investment_memo.md` does not carry these criteria; cite
the .docx. `Blueprint_Maestro_Trading.docx` §7 adds further conditions
(validated Risk Engine, working audit log) recorded as OI-16.

Four of the five criteria are not yet measurable: OI-02 (paper PnL window),
OI-03 (backtest/paper gap metric), OI-04 (paper MDD basis) and OI-05
(kill-switch test definition) must be defined before the campaign runs, or
there is nothing to measure against.

### Five distinct milestones

The gate above mixes two different things: whether the software works, and
whether a strategy makes money. A strategy can lose money while the system
behaves perfectly. Keep them separate so the team can report "MVP verified,
strategy rejected" accurately.

| # | Milestone | Means |
| --- | --- | --- |
| 1 | MVP technically complete | Ingestion, research, evaluation, controls, web and traceability all work reproducibly |
| 2 | Strategy empirically evaluated | Each candidate has a reproducible result, falsification included |
| 3 | Paper campaign completed | The campaign ran and is documented; it may pass or fail the thresholds |
| 4 | Eligible to consider V3 | Memo and Blueprint criteria, risk evidence and open requirements assessed together |
| 5 | Real capital authorized | Explicit owner decision; prerequisites satisfied |

Milestones 1 and 2 are V2's own work. Milestone 3 runs in calendar time and
cannot be compressed: plan the build so the paper runtime is ready early
enough. Milestones 4 and 5 are the gate to V3.

---

## 3. Decisions that block the build

D1, D2 and D3 were decided on 2026-12-26, D3 for the first delivery only. That
authorizes no block. D3-E, the execution instrument, is deferred and does not block the first
delivery.

Each changes the scope of everything downstream. Record their resolution in
`V2_DECISION_LOG.md`. V2 General prepares each one — question, options,
consequences, recommendation — and the owner decides. A decision that is not
written down did not happen.

A fourth question, OI-06, does not block the build but must be answered before
Stage 09 runs: what status is recorded if the MVP works and the paper campaign
ends below the promotion-gate thresholds. Decided afterwards, the rule gets
written to fit the result. The expected answer is that milestones 1 to 3 can
be met while milestone 4 is refused, with `strategy_promotion_status` staying
`not_promoted` and the campaign documented as completed and failed.

What they block, precisely: the data pipeline (D1), the empirical research and
any use of its results to select strategies (D2), and strategy semantics,
simulation, risk limits and execution (D3).

Four conditions are recorded separately and none implies another:

| Condition | Meaning | State |
| --- | --- | --- |
| Planning open | V2.0 prepares decisions, scopes and criteria. It builds nothing and carries no implementation authorization. | Open since 2026-12-26 (§1) |
| Diagnostic work permitted | Verify health and freshness of the two current pairs, read-only; inventory hypotheses, features and tests; draft the Motor C event-classification contract as a document. Done at the owner's request and logged in the V2.0 record. It moves no block out of `Not started`. | Permitted |
| Technical dependency met | The inputs a block needs exist (§9). V2.1 depends technically on D1 only, met 2026-12-26; V2.7 can use fixtures and depends on none of the three. | Per block, §9 |
| Implementation authorized | The owner's dated go-ahead for one named block, in that block's record. Possible only after D1, D2 and D3 are all recorded as decided, and only for blocks inside the first delivery. | V2.1 (2026-12-26 and 27), V2.2 and V2.3 (2026-12-27), V2.7 steps 1 to 5 with invented data only (2026-12-30) |

The three decisions are recorded, so the owner may authorize a block of the first
delivery. On 2026-12-26 he authorized Stage A of V2.1, at zero cost, and nothing else.
Build stops after criterion A5 for his decision. "Parallelizable" in §4 and §9 describes technical
dependency, not authorization. The web work on fixtures is
implementation and waits, although nothing technical blocks it (owner decision,
2026-12-26).

A decision counts as recorded when its row in `V2_DECISION_LOG.md` reads
`DECIDED YYYY-MM-DD`. Keep the row; a missing row counts as undecided.

### D1 — Historical universe and survivorship bias: DECIDED 2026-12-26

The universe is reconstructed point in time. The list is reviewed on the first
Monday of each month and governs new entries; Memo §3.2 exclusions are checked
daily. Top 20 altcoins after removing stablecoins, wrapped tokens and assets
without a Binance USDT pair, plus BTC and ETH: 22 at most. CoinMarketCap
supplies historical rankings. Months without sufficient evidence are marked
unverified. Full text and rationale in `V2_DECISION_LOG.md`.

The universe and the daily exclusions decide which assets may signal. Treatment
of open positions is carried to execution planning. Return after an exclusion, cut-off
times, vacated places and tokenised assets are proposals O-1, O-2 and O-5 of the V2.1
record, not yet decided.

Still to verify in V2.1: that price history for delisted assets can be
obtained. If not, the historical period claimed must be shortened.

### D2 — Signal evidence: DECIDED 2026-12-26

Rule 1.0, frozen in `V2_D2_RULE_1_0.md`: what confirms and invalidates a signal on
4-hour and daily candles, when a broken trend stops signalling and how it recovers, and
how four comparisons between high and ordinary volume are judged over five days. It was
fixed before any signal outcome was inspected. A change is a new version. Exact wording
and rationale in `V2_DECISION_LOG.md`.

### D3 — Execution scope: DECIDED 2026-12-26 for the first delivery

The first delivery issues and records signals only. A bearish signal is
information; it opens no position.

D3-E, spot or derivatives for execution, is deferred to V3. The Investment Memo still
defines the universe as spot; derivatives would bring liquidation risk, funding
rates, another execution adapter and other risk limits, and would require
amending it. D3-E must be decided before any execution work.

---

## 4. Dependency sequence

From `V1/99 History/MASTER_STATUS.md` §9. The bottleneck is empirical evidence
for Motor B, and it cannot be approached directly.

| Order | Stage | Work | Depends on |
| --- | --- | --- | --- |
| 1 | 02 | Verify platform health, restore freshness, extend to 22 pairs | D1 |
| 2 | 03 | Regenerate feature snapshots for the full universe | 1 |
| 3 | 04 | Empirical research and statistical validation | 2, D2 |
| 4 | 05 | Real strategy candidates from research evidence | 3, D3 |
| 5 | 06 | Governed backtests, OOS, walk-forward, robustness | 4 |
| 6 | 07 | Integrate Motor A, B and C with validated evidence | 5 |
| 7 | 08 | Operational risk controls, tested kill-switch | 6 |
| 8 | 09 | Motor D, Motor E, paper runtime | 7 |
| 9 | 10 | Dashboard connected to real results, with methodology | parallel from 3 |

Parallelizable from the start: Motor C LLM implementation (Stage 07), and the
web work (Stage 10).

This sequence describes the full system. The first delivery uses only the blocks
marked `First` in §9.

Safety constraint inherited from V1: observability and monitoring must exist
BEFORE the paper runtime is activated.

---

## 5. Web deliverable

The owner's requirement, recorded 2026-12-26: the site must carry the
methodology, not only the numbers. Whoever opens it should see what is being
analyzed, why, and under what rules a long or short position would be opened.
For the first delivery this means the rules for bullish and bearish signals.

Required by the owner for the first delivery, 2026-12-26. Steps 1 to 5 of the block are
authorized since 2026-12-30, with invented data and disposable databases only:

- A 4h/1D selector on every asset view.
- Visible volume, with the reference each signal was compared with.
- Support and resistance zones, as they stood when the signal was issued.
- Signal markers with side, confirmation time and time zone, the rule and version that
  fired, and the invalidation level.
- The state of both timeframes side by side, and whether they agree: "1D: rising, no new
  signal. 4h: bullish support bounce confirmed by volume." The daily state comes from
  the last closed daily candle.
- "No confirmed signal" shown as a state, not as an empty space.

Design constraint: the site must read methodology from the same contracts and
documents that govern the system, not restate them. Duplicated methodology
drifts out of sync, as `MASTER_STATUS.md` and the stage records did in
December 2026.

Starting point: the Stage 10 V1 prototype (Next.js, React, TypeScript) in
`V1/10 Dashboard + Monitoreo/prototype/`, which already answers the ten
operational questions and marks the provenance of every value.

---

## 6. Carry-forward from V1

From `V1/99 History/V1_CLOSURE_D_DOCUMENTATION_AND_CLOSURE_PACKAGE.md` §11.

Technical:

| ID | Item |
| --- | --- |
| D-03 | Database connectivity; live 02 → 03 read; launchd scheduler health including Prefect event errors; `ohlcv_curated` data freshness |
| F-17, C-03 | Versioned fixture or documented regeneration for the Stage 06 snapshot and the Stage 10 export |
| B-02 | Executable wiring and tests for 02 → 03, 03 → 04, 04 → 07 |
| F-18 | Packaging to remove module-name collisions (`contracts`, `audit_trace`, `dry_run` repeat across stages 06, 07, 08) |
| C-01 | Re-run Stage 10 browser checks with Playwright's bundled Chromium; optionally add a favicon |
| — | Prefect fallback decorator does not expose `.fn`; a `pytest.importorskip` guard would make the dependency explicit |

Governance: eighteen Stage 11 future-activation requirements remain OPEN
(OI-01 to OI-11, OI-15, OI-16, OI-19, OI-21, OI-22, OI-23, OI-24). Full text in
`V1/11 Live Small + Escalamiento/docs/open_issues_register.md` §1.2. Several
must be resolved before the promotion gate can even be measured: OI-02 (paper
PnL window), OI-03 (backtest/paper gap metric), OI-04 (paper MDD basis) and
OI-05 (kill-switch test definition) define four of the five criteria in §2.

---

## 7. Governance flags

Every V1 flag carries into V2 unchanged until real evidence changes it.

```text
evidence_completeness_level = framework_only
confidence_status           = confidence_not_available
confidence_score            = null
paper_trading_ready         = false
live_trading_ready          = false
live_trading_status         = not_allowed
capital_allocation_ready    = false
risk_approval               = false
strategy_promotion_status   = not_promoted
```

V2 closure does not unlock V3. The Risk Engine keeps absolute veto authority.
No LLM gains execution authority.

Precedence: the V1 roadmap
(`V1/00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md`)
contemplated eventual live-small activation inside V2. The 2026-12-26 decision
supersedes it: all real capital belongs to V3.

---

## 8. Working model

Three chats, replacing the fourteen used in V1:

| Chat | Scope |
| --- | --- |
| General | Direction, decisions, orchestration |
| V2 Build | Stages 02 through 09: data, research, strategies, backtesting, risk, paper runtime |
| V2 Web | Stage 10: front end, visualization, methodology, monitoring |

Rule: each chat writes its state into this folder while working, not at the
end. A chat that fills up is replaced by a new one that starts from these
documents. Nothing of value lives only in a conversation.

Roles unchanged from V1: the owner and ChatGPT orchestrate and audit; Claude
executes; the owner performs every commit and push manually.

### Block cycle

Approved by the owner on 2026-12-26, as documented in rev 0.6. Every block moves through six phases:

| Phase | Who | What must be recorded |
| --- | --- | --- |
| Scoped | Claude (General) drafts; owner and ChatGPT review | Block record with scope and acceptance criteria |
| Authorized | Owner | Dated authorization in the block record, with D1, D2 and D3 decided |
| In progress | Claude (Build or Web) | Record updated while working |
| Delivered | Claude (Build or Web) | Every criterion `Done`, each linked to an existing evidence file |
| Audited | Owner and ChatGPT | A dated verdict covering every criterion, all `Verified` |
| Accepted | Owner | The owner's explicit, dated acceptance; then the manual commit |

V2.0 is a planning block. Its second step is `Opened`, not `Authorized`: §1
documents the opening and no authorization is claimed for it.

A rejected criterion puts the block in `Returned`. Claude corrects it, delivers
again and sets that criterion to `Pending` for a new verdict; the earlier
rejection stays in the audit record.

Claude drafts scope and criteria, executes authorized work and records the
actual verdicts. It never originates an authorization, a verdict or an
acceptance.

V2.1 has two stages. Its record has a row for Stage A, one for spending and one for
Stage B, each dated by the owner. Authorizing Stage A fills the first row and the
`Authorized` gate. The board then names what is still not authorized, and rejects any
Stage B work marked Done.

Each block has one record, flat in this folder, named `V2_<n>_<NAME>.md`, with
three tables: gates, acceptance criteria and audit record. It is created when
the block is scoped, not before.

`V2/STATUS_BOARD.html` is the visual view, generated from this file, the
decision log and the block records by `build_status_board.py`, which refuses to
generate a board that breaks the rules above. It checks what is written, not
who wrote it. `--check` fails if the sources changed or any byte of the board
was altered. Never edit the board by hand; the documents are right.

---

## 9. Block tracker

| Block | Work | Chat | Type | Delivery | Technical dependency | Phase | Waiting on | Record |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V2.0 | Architecture, roadmap, decisions D1–D3 | General | Planning | First | None | In progress | Owner: finding P-02. ChatGPT: audit of criterion 5 | [V2_0_PLANNING_AND_DECISIONS.md](V2_0_PLANNING_AND_DECISIONS.md) |
| V2.1 | Stages 02 + 03: data and features, 29 assets chosen by the owner | Build | Implementation | First | D1 | In progress | B6, B7 and B13: seven-day test until 2027-01-03 18:00 Costa Rica | [V2_1_DATA_AND_FEATURES.md](V2_1_DATA_AND_FEATURES.md) |
| V2.2 | Stage 04: research on structure, zones and volume | Build | Implementation | First | V2.1, D2 | Accepted | Nothing | [V2_2_STRUCTURE_ZONES_VOLUME.md](V2_2_STRUCTURE_ZONES_VOLUME.md) |
| V2.3 | Stage 05: bullish and bearish signal rules | Build | Implementation | First | V2.2, D3 | Returned | Window 3 of 48 hours, judged from 2027-01-01 10:42. S7, approved, from 2027-01-03 18:40 with the owner's authorization, and then one window of 48 hours shared with V2.4, until 2027-01-06 | [V2_3_SIGNALS.md](V2_3_SIGNALS.md) |
| V2.4 | Stage 06: historical measurement of signals | Build | Implementation | First | V2.3 | In progress | In pause until 2027-01-01: the second snapshot, in the owner's normal hours, and then his words for the opening. V2.3: the change of its engine, for the follow-up. A second computer, for criterion 14 | [V2_4_EVALUATION.md](V2_4_EVALUATION.md) |
| V2.5 | Stage 07: Motor C LLM | Build | Implementation | Outside | None to start; real fusion needs V2.4 | Not started | Not committed | — |
| V2.6 | Stages 08 + 09: risk and paper runtime | Build | Implementation | Outside | V2.4, V2.5, D3-E | Not started | Not committed | — |
| V2.7 | Stage 10: web with market view, signals and methodology | Web | Implementation | First | V2.3 for real data; V2.4 for its results | In progress | ChatGPT: review of the [last correction](WEB_PHASES/07_TECHNICAL_ANALYSIS/04_HISTORICAL_PRICES.md) of phase 7 of the web, Technical analysis. The owner: M-9, installing its function, that he has [authorized](2027-01-02_INDICATORS_SESSION_04.md); and acceptance of phase 7. Real signals: other words of his, not before 2027-01-06 | [V2_7_WEB.md](V2_7_WEB.md) |

`Outside` means outside the first delivery and not committed: such a block
cannot be authorized. The technical dependency column is not authorization.
Every implementation block also needs D1, D2 and D3 decided and its own dated
owner authorization (§3). V2.1, V2.2 and V2.3 have it, and V2.7 for steps 1 to 5 with invented data.

Requirement carried into the V2.1 scope (its criteria B4 to B7): for
every eligible asset, on 4-hour and daily candles, price and volume must be inspectable
for coverage (first and last candle, expected and present), freshness (age of the last
closed candle) and gaps (each missing interval, and candles with zero volume).

---

## 10. Where V1 material lives

Nothing from V1 is restated here. This is the index.

| Looking for | Read |
| --- | --- |
| Original vision, mandate, risk policy, promotion rules | `V1/01 Blueprint + Memo/Blueprint_Maestro_Trading.docx` and `Investment_Memo_Trading.docx` (frozen v1.1). The `.md` files in that folder are summaries and omit sections. |
| What each of the twelve stages built, with evidence | `V1/99 History/00 Inicio.md` through `11 Live Small + Escalamiento.md` |
| Overall V1 state, test counts, governance flags, integration matrix | `V1/99 History/MASTER_STATUS.md` rev 3.10 |
| Stage 05 external audit, its findings and remediation | `V1/99 History/V1_CLOSURE_A_STAGE05_AUDIT_REPORT.md` (original verdict) and `V1_CLOSURE_A_STAGE05_AUDIT_EVIDENCE.md` (remediation and acceptance) |
| Permanent integration tests and handoff coverage | `V1/99 History/V1_CLOSURE_B_INTEGRATION.md`; tests at `tests/integration/test_v1_handoff_06_07_08.py` (14) and `test_v1_handoff_04_05_status_vocabulary.py` (19) |
| Final regression results and environment | `V1/99 History/V1_CLOSURE_C_FINAL_REGRESSION.md` |
| Full V1 Closure Package, carry-forward, findings register | `V1/99 History/V1_CLOSURE_D_DOCUMENTATION_AND_CLOSURE_PACKAGE.md` |
| Final architectural audit | `V1/99 History/V1_CLOSURE_E_FINAL_ARCHITECTURAL_AUDIT.md` |
| Blow-by-blow record of the closure, Blocks A–F | `V1/99 History/V1_FINAL_VERIFICATION_AND_CLOSURE.md` |
| Every architectural decision through 2026-12-12 | `V1/00 Inicio/03_decision_log.md` |
| The eighteen open activation requirements | `V1/11 Live Small + Escalamiento/docs/open_issues_register.md` §1.2 |
| Reusable code: Stage 10 web prototype | `V1/10 Dashboard + Monitoreo/prototype/` |
| Reusable code: contracts, adapters, dry-runs | `V1/06 Backtesting Engine/`, `V1/07 Signal Fusion + LLM Motors/src/`, `V1/08 Risk Engine/src/` |

V1 is closed and its documents are historical. Correct them only to fix a
factual error, and record the correction in their revision history.

---

## 11. Revision history

| Rev | Date | Change |
| --- | --- | --- |
| 0.93 | 2027-01-02 | V2.7, phase 7, Technical analysis: the two corrections are favorable for ChatGPT, at 06:58. One defect more, made and not reviewed yet: an open page kept the prices, the USDT and the trades of a candle of more than 200 candles ago if they were corrected and no indicator changed. Now what it holds is compared with what there is, after each run of Build and a thousand more each minute, and only the thousand that changed are brought again. With the approved functions of reading, without changing SQL, PostgreSQL nor Build. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. |
| 0.92 | 2027-01-02 | Technical measures for the web: ChatGPT approves the function (M-7) and its installer (M-8), and the owner authorizes its installation (M-9). Ready, and not run yet on his Mac. 43 of 56 Verified, as before. |
| 0.91 | 2027-01-01 | V2.7: the owner formally accepts phase 6 of the web, Volume, at 16:36: "I formally accept Phase 6 — Volume." 7 of its 13 phases accepted. Phase 7, Technical analysis: two corrections of ChatGPT made and not reviewed yet. An open page knows by itself, in a minute at most, that the function of the measures was installed, taken away or changed, and then its values go. And measures of two calculations are never put together, whatever the date of the correction: P7-1 of Build. Solved in the page, **without changing the function that Build and ChatGPT approved.** The function is still not installed, and the operational view says "No disponible". He confirms the RSI in sight on opening. With his page open, what comes before and after the change of day of 00:00 UTC was seen on his Mac, and not the instant itself: of the ten tests of the price contract, 5 on his Mac, 3 in part and 2 only on a disposable server. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.90 | 2027-01-01 | Technical measures for the web: a last correction of the installer (M-8), whole receipts before verifying, made and not judged yet: 13 of 13. M-9 is not authorized. 43 of 56 Verified, as before. |
| 0.89 | 2027-01-01 | Technical measures for the web: ChatGPT is favorable to the function (M-7). Two corrections of its installer (M-8), the authorization and `verify`, made and not judged yet: 12 of 12. Its installation (M-9) is not authorized. 43 of 56 Verified, as before. |
| 0.88 | 2027-01-01 | Technical measures for the web: Build finds the function of Web right, 14 of 14 repeated, and prepares an installer apart from M-3, 11 of 11 on a disposable server. One minor defect of the page, P7-1, told to Web. Not judged by ChatGPT nor installed. The prices of M-3 are in his database since 2026-12-31, 20:49. 43 of 56 Verified, as before. |
| 0.87 | 2027-01-01 | V2.7: the owner formally accepts M-4, price of now, at 12:49: "I formally accept M-4." Phase 6, Volume: favorable in ChatGPT's audit, 26 of 26 and 232 of 232, with one minor correction, the order by volume digit by digit, made and not reviewed yet. Phase 7, Technical analysis, authorized at 12:49 and delivered: means, RSI, MACD, ATR and highest of 52 weeks, with the formulas of `indicators.py` and only of confirmed candles. **Its function, `web.price_indicators`, is prepared and not installed:** 14 of 14 on a disposable server, with 4,646,626 values equal to the source. It waits for the audit of Build and for other words of the owner, and until then the operational view says "No disponible". 8 of its 13 phases delivered, the last one without its real data; 6 accepted. Of the ten tests of the price contract, as before: 5 on his Mac, 2 in part and 3 only on a disposable server. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.86 | 2027-01-01 | V2.7: the owner formally accepts R-1, real prices in General, Market and the asset page, at 09:13, "within its real market data integration scope": "Production certification of all contractual tests remains separate." M-4: ChatGPT confirms the shared rest of Binance and finds a last case, made and not reviewed yet: a web that keeps a price of a moment ago does not give it while another web rests. Phase 6, Volume, authorized at 09:13 and delivered: coins, USDT or times its mean; the candles that reach 1.50 times the mean of Build, as a comparison and never as a signal; the place of each candle in the year before it; the ten biggest; sums of 7 and 30 days; and trades. Only confirmed candles. Checked with the 525,517 of the 58 series. Not reviewed nor accepted yet: 7 of its 13 phases delivered, 6 accepted. With his page open, the change of 4h candle at 16:00 UTC and the download of 10:10 were seen on his Mac: it keeps itself up to date. Of the ten tests of the price contract, as before: 5 on his Mac, 2 in part and 3 only on a disposable server. Phase 7, Technical analysis, proposed and not authorized. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.85 | 2027-01-01 | V2.7: the owner formally accepts phase 5 of the web, Candle charts, at 05:14: 6 of its 13 phases. M-4: ChatGPT confirms its correction and finds another one, made and not reviewed yet: with two webs, a short rest of Binance took the place of a longer one. R-1, authorized by the owner at 00:03 and at 05:14 and delivered: General, Market and the asset page show his real prices, volumes and changes for the 29 assets, in 4h and 1D, with the price of now of Binance apart and provisional. Condition, zones, signals and health have no real data, and say so. 6,148 candles of the 29, the last ones of each series, are the same in Binance and in the web, and the 525,517 of the history, the same as the files of Build. Of the ten tests of the price contract, 5 pass on his Mac, 2 in part and 3 only on a disposable server. ChatGPT is favorable to R-1, with two corrections made and not reviewed yet: number 6 with ten independent pages, and its evidence. Phase 6, Volume, proposed and not authorized. The acceptance of phase 5 "does not certify all production market-data contract tests". M-4 and R-1 are not accepted. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.84 | 2026-12-31 | V2.7: ChatGPT confirms the corrections of phase 5 and is favorable to M-4, price of now, with one correction, made and not reviewed yet: when a question to Binance fails there is no price of now, and a rest that Binance asks for is kept if the web is closed. Of the ten tests of the price contract, 5 pass on the owner's Mac, 2 in part and 3 only on a disposable server; revision 0.83 said 6 by mistake. Real prices in Market and in the asset page (R-1) proposed and not authorized. Neither phase 5 nor M-4 is accepted. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.83 | 2026-12-31 | V2.7: Precios históricos shows the owner's real prices, from his PostgreSQL, and the price of now of Binance, provisional (M-4). ChatGPT's audit of phase 5 is favorable, with three corrections, made and not reviewed yet: it keeps itself up to date, Spot and Perpetuo are never joined, and it runs on his Mac. Of the ten tests of the price contract, 6 pass on his Mac, one in part, and 3, 4, 5 and 7 only on a disposable server. Market, asset page, signals and health have no real data. Phases 5 and M-4 are not accepted; phase 6 is not authorized. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.82 | 2026-12-31 | Market data: ChatGPT approves the installer (M-5) and closes the audit of the implementation, M-1 to M-6. Pending, and not verified: the installation in the owner's database, that he runs, and the connection of the web. 43 of 56 Verified, as before. |
| 0.81 | 2026-12-31 | Market data: ChatGPT approves M-5.2 and M-5.3 of the installer. M-5.1 corrected: the way back looks at the identity of the database before anything; 18 of 18 tests, not judged yet. Nothing installed. 43 of 56 Verified, as before. |
| 0.80 | 2026-12-31 | Market data: ChatGPT approves the contract for the web (M-6). Installer (M-5) corrected in three points, ownership, cuts and the daily job, 14 of 14 tests, not judged again yet. Nothing installed. 43 of 56 Verified, as before. |
| 0.79 | 2026-12-31 | V2.7: the owner formally accepts phases 0 to 4 of the web, in design and functionality: "It does not certify real market data or any of the 12 official V2.7 criteria." Phase 5, Candle charts, authorized and delivered: whole history, date, exact figures, candle by candle, measure, logarithmic scale and full screen. The server of the web is ready for the prices of Build, and without connection until the owner installs them. Tested with the 525,517 real candles on a disposable server, which is not his database. Phase 6 proposed and not authorized. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.78 | 2026-12-31 | Market data: ChatGPT approves the data and its gaps (M-1) and the functions of prices (M-2). The owner authorizes their installation (M-3) and the price of now, labelled provisional (M-4). Installer and way back built and tested on a disposable server; not run on his Mac. Contract for the web complete. 43 of 56 Verified, as before. |
| 0.77 | 2026-12-31 | Market data: the whole history asked for again to Binance, 525,517 candles, all equal to the files; the 127 gaps do not exist in Binance. The owner separates the real prices from the certification of the signals: functions of prices built and tested apart, not audited nor installed. 43 of 56 Verified, as before. |
| 0.76 | 2026-12-31 | V2.7: ChatGPT's audit, relayed by the owner: phase 3 of the web without further corrections, and phase 4 favorable with one minor correction, made and not reviewed yet: a daily candle that had closed is not called available nor verified unless the producer says so. Both opened on his Mac at 17:50. Phase 5, Candle charts, proposed and not authorized. Neither phase is formally accepted. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.75 | 2026-12-31 | V2.7: ChatGPT's audit of phase 3 of the web, relayed by the owner: the design and the functionality are satisfactory, with three findings, corrected and not reviewed again yet. Phase 4, Asset view, authorized and delivered with invented data: one page for each of the 29 assets, with 4h and 1D together. Neither phase is formally accepted. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.74 | 2026-12-31 | V2.7: the owner accepts phases 0, 1 and 2 of the web, with the condition met on his Mac at 14:42. Phase 3, Market, authorized and delivered with invented data: map and table of the 29 assets, with order, filters and search. Phase 4 proposed and not authorized. Accepting a phase accepts none of the 12 criteria: the block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.73 | 2026-12-31 | V2.7: ChatGPT's audit of phases 1 and 2, relayed by the owner, is favorable, with two minor corrections that are made. Phase 0: the six criteria have their evidence, and none outstanding was found. State of the 13 phases in `WEB_PHASES/PHASE_STATUS.md`; phase 3, Market, proposed and not authorized. No phase is formally accepted. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.72 | 2026-12-31 | V2.7: phase 2, navigation and interaction, delivered with invented data: charts that zoom and move, the health of each of the 29 assets, the methodology of the whole system and the adjustments of the audit of phase 1. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.71 | 2026-12-31 | V2.7: the owner divides the web in phases, in `WEB_PHASES/`. Phase 0, analysis of V1, and phase 1, general design, delivered with invented data: the platform opens at `http://127.0.0.1:3001`. The block stays In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes. |
| 0.70 | 2026-12-30 | V2.7: the owner authorizes steps 1 to 5 with invented data and disposable databases, before V2.3 is accepted. Phase In progress; 0 of 12 delivered and 0 of 12 Verified. Nothing of Build changes: 43 of 56 Verified, as before. |
| 0.69 | 2026-12-30 | V2.3 and V2.4: ChatGPT approves E-A and E-B. The technical preparation of the shared 48 hours is closed, and nothing is installed: it waits for 2027-01-03 at 18:40 and the owner's words. 43 of 56 Verified, as before. |
| 0.68 | 2026-12-30 | V2.3 and V2.4: ChatGPT approves the evaluator of the follow-up, E-A. In the installation, E-B, nothing is touched if launchd does not confirm that the job is unloaded: corrected, not reviewed. 43 of 56 Verified, as before. |
| 0.67 | 2026-12-30 | V2.3 and V2.4: the two findings of ChatGPT on the shared 48 hours corrected: each run is judged by itself, and a return that fails leaves files, database and schedule together, or the job stopped. Not reviewed nor installed. 43 of 56 Verified, as before. |
| 0.66 | 2026-12-30 | V2.3 and V2.4: the evaluator of the follow-up and one installation of S7, the follow-up and the run of 9:05, with backup and way back, built and tested on copies. Not audited nor installed. 43 of 56 Verified, as before. |
| 0.65 | 2026-12-30 | V2.3: ChatGPT verifies the evaluator for window 3 and approves S7; one day after S7 is not enough, so one window of 48 hours is planned after it, shared with the follow-up of V2.4. 10 of 15 and 43 of 56 Verified, as before. |
| 0.64 | 2026-12-30 | V2.3: the two tests that failed corrected, and the answers to round 23 tried one by one and written. 273 of 273. Window 3 of 48 hours in progress. 10 of 15 Verified, as before; nothing of production changes. |
| 0.63 | 2026-12-30 | V2.4: ChatGPT approves `second_snapshot.py` for 2027-01-01. Block 4 in pause until then, 9 of 14; the owner goes on with Block 3. |
| 0.62 | 2026-12-30 | V2.4: ChatGPT finds that the second snapshot took its assets from a file that could change. Corrected by Claude, not audited: they come from the audited commit, and the opening looks at them again. 9 of 14 Verified, as before. |
| 0.61 | 2026-12-30 | ChatGPT's audit of session 04 of V2.4: criteria 2, 5, 7, 10 and 12 Verified, and the evaluation of 2017 to 2025. The follow-up, the publication and the integration, approved and not installed. Block 4: 9 of 14, 64.3%. Build: 43 of 56, 76.8%. |
| 0.60 | 2026-12-30 | V2.4: the run of 2017 to 2025 is made on the owner's Mac, once, and reproduced with the same bytes. No improvement shown by high volume: three inconclusive, one unfavorable. Criteria 2, 5, 7, 10 and 12 delivered with their evidence, and not audited. The check of distance is told in a first page, as E-7 asks. 4 of 14 Verified, as before. |
| 0.59 | 2026-12-30 | V2.4: the owner authorizes the run of 2017 to 2025, and the whole block with one master prompt. The two findings of P7 corrected; the second snapshot and the opening of 2026, and the follow-up as a step of the daily job, prepared and tested apart. The run waits for his commit. 4 of 14 Verified, as before. |
| 0.58 | 2026-12-30 | V2.4: the registration is approved by ChatGPT, commit `8215973`: P5, P9, P10 and H1 Verified. P7 pending for its stage. The authorization of 2017 to 2025 is proposed and not given. 4 of 14 Verified; Build, 38 of 56. |
| 0.57 | 2026-12-30 | Rule of the owner on documents: `99 History` keeps the way, session by session; `100 Final Reports` has one final report for each block, four in all, when it is finished and accepted. The two session reports of Block 4 moved to `99 History`. |
| 0.56 | 2026-12-30 | ChatGPT's audit of implementation 02 of V2.4: criterion 1 Verified. Block 4: 4 of 14, 28.6%. Build: 38 of 56, 67.9%. The correction of Git, Verified; the separation of P7, accepted. P5 and P10 wait only for a revocation that a later commit could undo: corrected by Claude, not audited. Registration made again. |
| 0.55 | 2026-12-30 | V2.4, by Claude, not audited: the authorization of a run is one structured record; a failure of Git is never an empty register; the follow-up, P7, leaves the registration, that was made again. 3 of 14 Verified, as before. |
| 0.54 | 2026-12-30 | Round 26 of V2.4, by Codex, one audit and no corrections: P5, P7 and P10 Rejected, for defects that were not those of round 25. 3 of 14 Verified, as before. |
| 0.53 | 2026-12-30 | Session 01 of V2.4, only of that block: rounds 24 and 25, by Codex. No criterion changes its verdict: 3 of 14 Verified. P9 Verified; P5, P7 and P10 Rejected twice, corrected after each one, and the last correction not audited. The registration was made again. Report of Codex: `2026-12-30_BLOCK_04_SESSION_01.md`. §12 is of the day before. |
| 0.52 | 2026-12-30 | Build paused by the owner on the evening of 2026-12-29. End of day in §12. Round 23, by Codex: no criterion changes its verdict; P2 of the registration of V2.4 Verified. |
| 0.51 | 2026-12-29 | Round 22, by Codex: no criterion changes its verdict; the views of the results of V2.4 Verified. Its findings corrected in the evaluator and in the code of V2.4; the moment of a load is told as a limit, measured. Registration made again without outcomes. |
| 0.50 | 2026-12-29 | Round 21, by Codex: the proposal for criterion 6 of V2.3 is right; the criterion is written as Verified when it is put in place. Its other findings corrected in the evaluator, in the proposal for the engine and in the code of V2.4; registration made again without outcomes. |
| 0.49 | 2026-12-29 | Round 20, by Codex: criterion 6 of V2.4 Verified, with the simulation made again by itself. Its findings corrected in the evaluator, in the proposal for the engine and in the code of V2.4; registration made again without outcomes. The proposal has now also what criterion 6 of V2.3 and the follow-up of V2.4 need. |
| 0.48 | 2026-12-29 | Round 19, by Codex: no criterion changes its verdict; criterion 6 of V2.3 Rejected again, and 1 and 6 of V2.4 not verified. Four of the ten points of the registration of V2.4 Verified. Its findings corrected in the evaluator, in the proposal for the engine and in the code of V2.4; registration made again without outcomes. The auditor has now a Python that repeats the simulation. |
| 0.47 | 2026-12-29 | Round 18, by Codex: criteria 3 and 14 of V2.3 and 3 of V2.4 Verified. Its findings corrected in the evaluator, in the tests and in the code of V2.4; registration, cases and simulation made again without outcomes. A second gap of the signal engine, on corrections in a row, goes in the same proposal, that waits for the owner. |
| 0.46 | 2026-12-29 | Round 17, by Codex: criterion 8 of V2.3 and criterion 4 of V2.4 Verified; the others that it judged Rejected or Not verified. Its findings corrected in the evaluator, in the tests and in the code of V2.4, and the registration made again. One defect of the signal engine, a warning that could be missing, stays with its correction proposed apart: it is a change of production. |
| 0.45 | 2026-12-29 | The orchestrator is closed by the owner with its audits not passed, and Build goes on without it. V2.4 brought into `V2/06 Evaluation`, with its registration made and no real outcome; four criteria delivered. V2.3: 13 of 15 delivered, with the tests repeated on a disposable PostgreSQL. One delivery for the audit of both. |
| 0.44 | 2026-12-29 | V2.4, version 2: the findings of ChatGPT's audit corrected, and the follow-up of new signals and the tables of results built and tested on a disposable PostgreSQL. V2.3: evaluator for the hours 9:00 to 20:30 proposed. Both wait for their audit, outside the repository. No real outcome calculated. |
| 0.43 | 2026-12-29 | V2.4: engines of outcomes and statistics, lock and test of E-6 built in an isolated workspace, with invented prices. E-6 accepted. No real outcome calculated; it waits for the audit of the registration. |
| 0.42 | 2026-12-29 | Directive of the owner: the work adapts to his hours, 9:00 to 20:30. V2.4 authorized for its blind implementation without waiting for V2.3. The second window of V2.3 will fail for the run of 7:10; its rule and another window wait for him. |
| 0.41 | 2026-12-29 | ChatGPT reviews the preparation of V2.4, commit `3e73b73`: the 30 examples and the weighted estimate reproduced. Four controls for the implementation written in its plan. The owner approves 9:05 in the place of 7:10, after both tests. |
| 0.40 | 2026-12-29 | The owner approves E-1 to E-7, W-1 to W-5, H-1 and the automatic evidence. V2.4: preparation authorized and done, without code; its implementation starts when he accepts V2.3, and stops at the audit of the registration. V2.7 keeps its own authorization. |
| 0.39 | 2026-12-29 | Follow-up of round 14 recorded: designs of E-5 and of the permissions on sequences Verified, and the estimand too. The 45 checks on PostgreSQL and the rates of the simulation are reported by Claude only. No other round for the scopes. One regression test added to criterion 13 of V2.4. |
| 0.38 | 2026-12-29 | Round 14 of ChatGPT: two minor adjustments in the scopes, done. New signals with their window still open (V2.4, E-5), and permissions on sequences (V2.7, W-1). What ChatGPT verified and what only Claude reports are written apart. Both blocks wait for the owner; neither is authorized. |
| 0.37 | 2026-12-29 | Round 13 of ChatGPT: cases, fingerprints and counts of V2.4 reproduced. Its four findings corrected: reference of the simulation, moments of a new signal, permissions of the web and reserve of 2026. One more check of distance proposed, E-7. Neither block is authorized. |
| 0.36 | 2026-12-29 | Round 12 of ChatGPT on the scopes of V2.4 and V2.7, commit `910f3d6`: 20 points corrected in one pass. Snapshot and cases of V2.4 fixed without outcomes, and its method tried with invented data. Neither block is authorized. |
| 0.35 | 2026-12-29 | V2.4 and V2.7 scoped, not authorized. V2.3: first window of 48 hours failed, another approved by the owner; round 11 of ChatGPT without further corrections. New hours of the owner's Mac. |
| 0.34 | 2026-12-27 | Round 10 of ChatGPT on V2.3, commit `1c5c6af`: one exception left in the evaluator of criterion 9, corrected. Final evidence on 2026-12-30 in the morning. |
| 0.33 | 2026-12-27 | Round 9 of ChatGPT on V2.3, commit `1ea4695`: evaluator of criterion 9 rejected for one more case, corrected after a review of all its conditions. The next audit is the final one. |
| 0.32 | 2026-12-27 | Round 8 of ChatGPT on V2.3, commit `4c230ff`: engine without changes and first run consistent; evaluator of criterion 9 rejected for two more cases, corrected. |
| 0.31 | 2026-12-27 | Round 7 of ChatGPT on V2.3, commit `3caaecd`: criterion 11 Verified, 9 Rejected for its evaluator, corrected; seven criteria wait for evidence. First run of the signals on the owner's Mac, 20:24. |
| 0.30 | 2026-12-27 | Round 6 of ChatGPT on V2.3, commit `7b1bc9f`: 6 criteria Verified, 3 Not verified, 6 Rejected. The six corrected; the calculation of the signals did not change. |
| 0.29 | 2026-12-27 | V2.3 built and tested: 11 of 15 criteria delivered. The other four wait for 48 hours of operation. |
| 0.28 | 2026-12-27 | Owner: A3 closed as partial evidence, V2.2 accepted with the new text of criterion 5, V2.3 authorized with S-1 to S-4. Formal row of Stage B filled; ten of its criteria Verified. |
| 0.27 | 2026-12-27 | Round 4 of ChatGPT recorded, commit `27bc92d`: B2, B4 and criterion 6 of V2.2 Verified. F-12 explained by the ATR, with a tested calculation. Scope of V2.3 refined: two conditions, daily context, corrections; 15 criteria. |
| 0.26 | 2026-12-27 | Round 3 of ChatGPT recorded, commit `18302c0`: scope and 7 of 9 criteria of V2.2 Verified, and eight of Stage B. B2 and B4 corrected. V2.3 scoped, not authorized. |
| 0.25 | 2026-12-27 | Round 2 of ChatGPT received in summary. F-07 and F-11 corrected; closure of A3 proposed to the owner, not approved; F-08 and F-09 deferred with D1's universe. Evidence of the other Stage B criteria prepared. Comparison with TradingView withdrawn by the owner. Phases unchanged. |
| 0.24 | 2026-12-27 | ChatGPT's first audit of Stage A and V2.2 recorded: A1, A4, A5 and V2.2 criteria 2 and 4 Verified; V2.2 Returned with criteria 1, 5, 7 and 8 rejected. Corrections delivered for a second audit. P-01 answered by the owner; B1 to B3 of V2.1 replaced. |
| 0.23 | 2026-12-27 | V2.2 scoped, authorized by the owner and in progress; its criteria wait for ChatGPT. V2.1 Stage B under way with the owner's 29 assets; seven-day test from 2026-12-27 18:00 Costa Rica. |
| 0.22 | 2026-12-27 | V2.1 A3: three rules proposed, not approved. With them the 20 places of the January review are settled and 7 altcoins pass the volume floor; without them, none is settled. A3 open. |
| 0.21 | 2026-12-27 | V2.1 A3: ranking of 2026-01-04 obtained on the free plan. Its tags are not historical (S-02), so no altcoin place is settled. A3 open. |
| 0.20 | 2026-12-27 | V2.1 Stage A: A1, A4 and A5 delivered with real Binance data, audit pending. A3 open. Interim working arrangement recorded in the decision log. |
| 0.19 | 2026-12-27 | Re-audit of the V2.1 tools: two findings in A3 and one in A4 corrected, waiting for re-audit. A2 Verified; A1, A3, A4 and A5 open. |
| 0.18 | 2026-12-27 | ChatGPT verified A2 of V2.1. Three audit findings on the Stage A tools corrected, waiting for re-audit. A1, A3, A4 and A5 open; no provider contacted. |
| 0.17 | 2026-12-27 | Build started V2.1 Stage A; phase In progress. A2 delivered; A1, A3, A4 and A5 open. Spending and Stage B not given. |
| 0.16 | 2026-12-26 | ChatGPT verified the corrected V2.1 scope (criterion 7); V2.0 back to In progress. The owner authorized Stage A of V2.1 only, at zero cost. Spending and Stage B not given. Build brief aligned. |
| 0.15 | 2026-12-26 | ChatGPT verified D2 (criterion 3) and rejected the first V2.1 scope (criterion 7). Scope corrected and resubmitted; V2.0 reads Returned until the re-audit. Stage A, spending and Stage B are authorized separately (§8). No block authorized. |
| 0.14 | 2026-12-26 | D2 decided by the owner as rule 1.0 and frozen in its own file. V2.1 scope and acceptance criteria drafted for review; phase Scoped. No block authorized. |
| 0.13 | 2026-12-26 | Owner clarification: both timeframes carry their own signals (§1). Web requirements for the first delivery detailed (§5) and data inspection carried into V2.1 (§9). Rev 0.12 had placed the buy and sell rules in V3; only order execution belongs there. D2 still open. No block authorized. |
| 0.12 | 2026-12-26 | Owner set two timeframes, 4 hours and 1 day, and placed order execution with its buy and sell rules in V3. Web requirement extended in §5. D2 still open. No block authorized. |
| 0.11 | 2026-12-26 | D2 restated in §3 for the first delivery, still open. Motor C outside the first delivery by explicit owner preference. Provisional visual approval recorded in the decision log. No block authorized. |
| 0.10 | 2026-12-26 | First delivery confirmed by the owner: signals only (§1). D3 decided for that scope; execution instrument deferred as D3-E. §9 marks which blocks belong to the first delivery. V2 closure left open (§2). Build brief §6 aligned. No block authorized. |
| 0.9 | 2026-12-26 | ChatGPT verified V2.0 criteria 1 and 2; findings A-04 to A-09 recorded. V2.1 wording corrected to "up to 22 pairs". D1 stands; its operating details await the owner. |
| 0.8 | 2026-12-26 | D1 decided by the owner and recorded. D2 is next. No block authorized; no block changed phase. |
| 0.7 | 2026-12-26 | Owner approved the block cycle (§8) and the rule that web implementation on fixtures waits for D1–D3 and explicit authorization (§3). Both recorded in the decision log. No block changed phase; D1, D2 and D3 remain open. |
| 0.6 | 2026-12-26 | Corrections from the owner and ChatGPT review of the block cycle. §3 separates planning, permitted diagnostics, technical dependency and implementation authorization. §8 states what each phase must record and how a rejection returns. §9 gains block type and labels dependencies as technical. Cycle still pending owner approval; no block changed phase. |
| 0.5 | 2026-12-26 | Block cycle proposed in §8, pending owner approval. §9 gains chat, dependencies, phase, who is awaited and block record; no block changed state. First block record created for V2.0. Visual board added, generated from these documents. |
| 0.4 | 2026-12-26 | Second audit round, findings raised by ChatGPT and verified against the repository. State contradiction resolved: planning start (V2.0, 2026-12-26) separated from implementation start, and this file declared authoritative over the chat prompts. V2.0 marked in progress. §3 reframed: V2 General prepares decisions, the owner decides. OI-06 opened: the status to record if the MVP works and the paper campaign fails, to be answered before Stage 09. Corrections also applied to the three chat prompts: Stage 05 test count 95 to 108 (the 95 are 2026-12-01, pre-remediation); Motor A restated as not wired to Stage 04 at all, boundary 04 to 07 deferred with a `MotorAContextMock` input, in place of the misleading "diagnostics, not a rolling engine"; per-decision blocking tabulated in Build §6; the Web fixtures rule split into demonstration and operational views; the role model stated identically in all three. |
| 0.3 | 2026-12-26 | Audit corrections. Promotion gate sourced to the .docx, not the .md summary; five milestones separated so technical completion is not conflated with campaign results; the four unmeasurable criteria named. §3 boundary between blocked and parallelizable work made explicit. Index paths corrected for stages 06-08, the second integration test added, the two audit reports distinguished. Precedence over the V1 roadmap on live capital recorded. Sections reordered. |
| 0.2 | 2026-12-26 | Index of V1 material added, in place of a separate handoff document. |
| 0.1 | 2026-12-26 | Created at the V1 → V2 transition. V1 carry-forward, dependency sequence, three blocking decisions, promotion gate adopted as the V2 acceptance criterion, working model. No V2 work started. |

---

---

## 12. End of day, 2026-12-29: Build paused

Paused by the owner. **Nothing is resumed until he authorizes it.** Written on 2026-12-30 at 8:50, because the application closed the night before, in the
middle of the last test run. That run was repeated once. Nothing was corrected after it.

### 12.1 Status

> **Now, 2026-12-30:** Block 4, 9 of 14 Verified, 64.3%. The four together, 43 of 56, 76.8%. The table below is of the end of 2026-12-29.

| Block | Delivered | Verified by the auditor | Verified | What is missing |
| --- | --- | --- | --- | --- |
| V2.1, data and features | 15 of 18 | 15 of 18 | 83% | B6, B7 and B13: the seven-day test ends on 2027-01-03 at 18:00 Costa Rica |
| V2.2, structure | 9 of 9 | 9 of 9 | 100% | Nothing: accepted |
| V2.3, signals (Block 3) | 13 of 15 | 10 of 15 | 67% | 6, 7 and 15: the change of the engine, that the owner authorizes. 9 and 10: 48 hours that pass, and an evaluator that the auditor accepts |
| V2.4, historical evaluation (Block 4) | 4 of 14 | 3 of 14 | 21% | 1: the auditor asks to see the cases made from the candles. The other ten: the audited registration, and then the real run, that the owner authorizes |
| The four together | 41 of 56 | 37 of 56 | 66% | V2.5 and V2.6 are outside the first delivery. V2.7, Web: 0 of 12, not authorized |

Delivered is the word of Claude. Verified is only of the auditor, Codex. The percentages count criteria, and not work.

Last audit, round 23, 2026-12-29 at 21:45. Its text is in `_local/archive/build-audit/`, outside Git.

| Block | Verified | Rejected |
| --- | --- | --- |
| 3 | None of 7 | Q7, E1, E2, E3, E5, E8, E9 |
| 4 | P2 | P5, P7, P10 |

With the rounds before, P1, P2, P3, P4, P6, P8 and P9 of the registration are Verified, and E4 and E7 of the evaluator. S6 is right in the proposal. E6 was not judged.

### 12.2 Where it stopped

- **Last thing finished:** the corrections of round 23 were written, in both blocks. The auditor has not seen them.
- **Exact point:** the last test run, 2026-12-30 at 8:47, ends in FAILED: 377 of 379 tests give what they have to. The two that do not are of Block 3. Those of Block 4 all pass.
- **The registration of V2.4 is out of date:** `gate.py` and `followup.py` changed after it. The lock is closed, as it has to be, and it was never opened.
- The answers to round 23 are not written in the handoffs, and `V2_CHATGPT_AUDIT.md` is still the one of round 23.

| Order | Severity | Pending |
| --- | --- | --- |
| 1 | High | `test_the_evidence_of_a_window_counts_a_correction_from_when_it_is_seen`, new: it does not show yet that E8 is corrected. Probable cause, not checked: its candle is older than the three days that the query reads |
| 2 | High | Register V2.4 again, with its evidence and its replay. No outcome is calculated |
| 3 | High | Audit of the corrections of E1, E2, E3, E5, E8, E9, P5, P7 and P10 |
| 4 | Medium | `test_each_limit_of_time`: a name that was taken away from the test is still used in it. It is of the test, and not of the evaluator |
| 5 | Medium | Take each new condition away on a copy, to see that a test notices it. Not done for those of round 23 |
| 6 | Medium | E6: the page of window 2, as failed. It can be written from 2026-12-30 at 9:40 |
| 7 | Owner | Q7: PostgreSQL does not tell a transaction the moment of its own end. Between that moment and the one written down there were 0 to 2 thousandths of a second when it was measured, and more if another session keeps a table. The auditor rejects it. Either it is accepted as a limit, or criteria 7 and 15 stay as they are |
| 8 | Owner | Criterion 1 of V2.4: he runs the replay in front of the auditor, or accepts it without that verdict |

Evidence: [audit handoff](V2_CHATGPT_AUDIT.md), [registration of V2.4](V2_4_REGISTRATION_HANDOFF.md), [tests of Block 3](V2_3_TEST_RUN.txt), [tests of Block 4](V2_4_TEST_RUN.txt),
[change proposed for the engine](V2_3_PROPOSAL_S7/README.md), [evaluator proposed](../../tools/orchestrator/jobs/v2_3_evaluator/source/AUDIT_HANDOFF.md), [replay](V2_4_REPLAY.md).

### 12.3 Resources

**Measured.** From the records of this session and of the audits.

| What | Block 3 | Block 4 | Both |
| --- | --- | --- | --- |
| Audits by Codex on 2026-12-29 | 7 | 7 | 14, rounds 17 to 23 |
| Corrections after them | 7 | 7 | The last one without its audit |
| Time of Codex | 28 min | 34 min | 62 min; two at once, so less by the clock |
| Tokens of Codex, in / of those, read again from its cache / out | 8.9 M / 8.2 M / 73 k | 12.9 M / 12.0 M / 91 k | 21.7 M / 20.2 M / 164 k |
| Time of Claude | Not separable | Not separable | 5.4 h of activity in the whole session, from 16:25 to 21:52, the orchestrator included. From the first of these audits to the end, 2 h 47 min |
| Tokens of Claude, out | Not separable | Not separable | 780 k in the whole session, until 21:52 |
| The whole test run | — | — | 2 min 41 s |

Allowance of Claude on 2026-12-30 at 8:48: 4% used of the five hours and 43% of the week, that begins again on 2027-01-02 at 10:00. Extra usage is off. **Allowance of Codex: not available,** its records do not say it.

**Estimated,** of the work of Claude and Codex, without the waiting for the owner nor for the calendar.

| What | Estimate |
| --- | --- |
| Block 3: the two tests, conditions, documents and one audit | 30 to 45 min |
| Block 3: put in the change and the evaluator, once authorized | 20 to 30 min |
| Block 3: the 48 hours | From the run of 10:10 of 2026-12-30 to 2027-01-01 at about 10:12, if nothing fails. Changing the engine in the middle spoils them |
| Block 4: registration, documents and one audit | 20 to 30 min |
| Block 4: the real run and its report, once authorized | Not estimated: it has never been done |

### 12.4 Order and budget for the next day

| Order | Task | Most time |
| --- | --- | --- |
| 1 | The owner authorizes going on, and decides Q7 | — |
| 2 | Page of window 2 | 10 min |
| 3 | The two tests of Block 3, and the conditions of round 23 | 25 min |
| 4 | Registration of V2.4, evidence and replay | 15 min |
| 5 | Answers to round 23 and one handoff for both blocks | 15 min |
| 6 | One audit of each block, both at once | 10 min |
| 7 | One correction, only of what gives a wrong result or opens the lock, and one last audit | 40 min |
| 8 | Report to the owner | 10 min |

- **Rounds: two audits and one correction for each block, and no more.** What is left then goes to the owner as a list: a defect to correct, or a limit to accept.
- **Audits by block,** with everything ready, all the tests passing and the registration made. Never on work half done.
- **Models:** Opus 5.6 for the corrections of the lock, the evaluator and the engine. Sonnet 5.6 for documents, tables and simple tests. Codex, the same model as until now, only for auditing.
- **A new session:** this one has its memory 90% full.
- **It stops** if a round verifies nothing new; if the same point is rejected twice for another rare case; if a task takes twice its time; at 60% of the five hours or 55% of the week of Claude; or if it needs the owner.
- **Why:** on 2026-12-29 each round found rarer cases. Rounds 21, 22 and 23 verified three points of 36 judged.

What goes on by itself: the collection of data, that ran on 2026-12-30 at 8:45 and ended well. Not touched: production, the scheduled job, rule 1.0. No real outcome was calculated. No commit nor push by Claude.
