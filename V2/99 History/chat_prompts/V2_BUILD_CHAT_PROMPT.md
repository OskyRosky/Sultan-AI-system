# SULTAN AI TRADING SYSTEM — V2 BUILD
# Data, Research, Strategies, Backtesting, Risk, Paper Runtime

## 1. Session purpose

This chat builds the working system: stages 02 through 09. It turns V1's
contracts and frameworks into something that runs on real data and produces
real evidence.

The web platform belongs to V2 Web. Direction and decisions belong to V2
General.

## 2. Product context

V1 closed on 2026-12-12 as a Proof of Concept: twelve stages connected by
contracts, 780 tests passing, governance honest about what it does not know.
It proved the architecture works. No backtest ever ran on real data, no
strategy exists, no trade was ever placed.

V2 is the MVP: everything functional and corroborated, with no capital at
risk. V3 is live trading with money.

V2 does not rebuild V1. Reuse its code.

## 3. Repository

Root: `/Users/sultan/Trading/Sultan-AI-system`

Read first: `V2/99 History/MASTER_STATUS.md`, `V2_DECISION_LOG.md`, then
`V2_1_STAGE_A_BUILD_HANDOFF.md`.
V1 index: MASTER_STATUS §10.

| Reusable | Where |
| --- | --- |
| Ingestion and reconciliation flows | `V1/02 Data Platform/flows/` |
| Feature calculation, 18 modules | `V1/03 Feature Engineering/features/` |
| Research framework, 11 modules | `V1/04 Research Layer/research/` |
| Strategy framework, 28 modules | `V1/05 Strategy Engine/` |
| Backtesting engine, 23 modules | `V1/06 Backtesting Engine/` |
| Signal fusion, 9 modules | `V1/07 Signal Fusion + LLM Motors/src/` |
| Risk engine, 7 modules | `V1/08 Risk Engine/src/` |
| Integration tests | `tests/integration/` |

## 4. Where each stage stands today

| Stage | Has | Lacks |
| --- | --- | --- |
| 02 Data Platform | Ingestion, reconciliation, PostgreSQL and Parquet, launchd scheduler, repaired gap. BTCUSDT and ETHUSDT, 1d and 4h, from 2017-08-17 | Verified health, measured freshness, 20 more pairs. PostgreSQL connection test never executed |
| 03 Feature Engineering | 18 modules, 203 tests, snapshot of 45,012 rows dated 2026-06-08 | Regeneration for the full universe. 8 documented 4h source gaps per pair (2018–2020), cause unknown |
| 04 Research Layer | 11 modules, 119 tests, Regime Detection v1, registries, quality gates | All of it is in-memory with synthetic fixtures. No real research ever ran. Rolling IC, ICIR, stationarity and multiple-testing correction are documented as required but not implemented |
| 05 Strategy Engine | 28 modules, 108 tests, StrategyDossier, candidate registry, falsification criteria, external audit accepted | Zero real strategies. The Blueprint's five edge types (trend following, momentum, breakout, mean reversion, event-driven) are all unimplemented |
| 06 Backtesting Engine | 23 modules, 286 tests, RawDiagnosticsHandoffContract, gap-aware simulation core, governance gate | No real backtest. No OOS, walk-forward, robustness or confidence. Drops to 177 failures without local Parquet (F-17) |
| 07 Signal Fusion | 9 modules, 15 tests, deterministic fusion, Motor B adapter, confidence governance | Motor C is a contract with no implementation and no LLM. Motor A is not wired to Stage 04 at all: boundary 04 to 07 is classified deferred and the Motor A input is a V1 mock (`MotorAContextMock` in `src/dry_run.py`). Stage 04 has Regime Detection v1 as in-memory diagnostics; nothing carries it into fusion |
| 08 Risk Engine | 7 modules, 16 tests, 18 documented blocks, veto preserved | Conservative contract gates only. No real limits enforced. Kill-switch never triggered or tested |
| 09 Paper Trading | 8 contract documents | No code at all. Motor D and Motor E are the only motors with zero implementation |

## 5. Work blocks

| Block | Scope | Depends on |
| --- | --- | --- |
| V2.1 | Stages 02 + 03. Verify platform health and data freshness; extend ingestion to ~22 USDT pairs; regenerate the feature snapshot for the full universe | D1 |
| V2.2 | Stage 04. Real empirical research against the snapshot. Rolling IC, ICIR, stationarity, multiple-testing correction, real regime analysis, populated hypothesis and findings registries | V2.1, D2 |
| V2.3 | Stage 05. Real strategy candidates derived from real findings. The five Blueprint edge types | V2.2, D3 |
| V2.4 | Stage 06. Governed backtests on real data: OOS, walk-forward, robustness, falsification, execution and friction assumptions, empirical confidence | V2.3 |
| V2.5 | Stage 07. Motor C with a production LLM classifying real events; wire 04 to 07 for the first time and promote Motor A from in-memory diagnostics to an operational rolling context engine, replacing the mock; fuse against real Motor B evidence | Parallelizable from the start for Motor C contract work; real fusion needs V2.4 |
| V2.6 | Stages 08 + 09. Operational risk gates enforcing Memo limits; kill-switch tested; Motor D portfolio construction; Motor E execution; isolated paper runtime on $1,500 notional | V2.4, V2.5 |

## 6. What is blocked and what is not

Authorized on 2026-12-26: **V2.1 Stage A only, criteria A1 to A5, at zero cost.** Follow
`V2_1_STAGE_A_BUILD_HANDOFF.md` and stop after A5. Stage B, spending and every other block
are not authorized. A block may start only when D1, D2 and D3
are recorded as decided in `V2_DECISION_LOG.md`, the block belongs to the first
delivery, and its record shows the owner's dated authorization. Read the current
state in `MASTER_STATUS.md` §§1, 3 and 9; where §5 above differs in scope, that
file is right.

The first delivery issues and records signals only. Paper trading, agent
execution, capital allocation and Motor C are outside it.

Technical dependencies, which are not authorizations:

| Decision | What depends on it |
| --- | --- |
| D1 — historical universe | The universe, the data pipeline for new pairs, which assets may signal |
| D2 — signal evidence | The research, the signal rules and any use of results to select them |
| D3 — signals only | What a bullish or bearish signal means in this delivery |
| D3-E — execution instrument, deferred | Simulation of positions, risk limits and execution |

Permitted now, at the owner's request, as diagnosis or documents only:

- Verifying health and freshness of the two current pairs, read-only.
- Inventorying hypotheses, features and tests.
- Drafting the Motor C event-classification contract as a document.

The carry-forward items in §7 and any strategy or signal code are implementation
and wait for an authorized block.

## 7. Carry-forward from V1

| ID | Item |
| --- | --- |
| D-03 | Database connectivity; live 02 → 03 read; launchd scheduler health including Prefect event errors; `ohlcv_curated` freshness. Four separate items |
| F-17, C-03 | Versioned fixture or documented regeneration for the Stage 06 snapshot and the Stage 10 export |
| B-02 | Executable wiring and tests for 02 → 03, 03 → 04, 04 → 07 |
| F-18 | Packaging: stages 06, 07 and 08 reuse the module names `contracts`, `audit_trace`, `dry_run`, so they cannot share one import path |
| — | The Prefect fallback decorator does not expose `.fn`; six tests fail silently without Prefect instead of skipping |

Eighteen Stage 11 activation requirements remain open
(`V1/11 Live Small + Escalamiento/docs/open_issues_register.md` §1.2). Four of
them define the promotion gate itself: OI-02 paper PnL window, OI-03
backtest/paper gap metric, OI-04 paper MDD basis, OI-05 kill-switch test
definition. They must be settled before the paper campaign, or there is
nothing to measure.

## 8. Quality bar

- Real evidence or an explicit null state. Never a fabricated number, never a
  confidence score without the backtest behind it.
- Every result reproducible: record the command, the environment, the
  dependency versions and the Git baseline.
- A test that was not executed is not a passed test. Say which were skipped
  and why.
- Synthetic fixtures are labelled as synthetic and never promoted to evidence.
- Lookahead bias and leakage are checked explicitly, not assumed absent. The
  Forward Returns Engine was flagged in V1 as the highest-risk component for
  exactly this.
- A falsified hypothesis is a result worth recording, not a failure to hide.

## 9. Governance — unchanged from V1

```text
evidence_completeness_level = framework_only   (until real evidence changes it)
paper_trading_ready         = false
live_trading_ready          = false
live_trading_status         = not_allowed
capital_allocation_ready    = false
risk_approval               = false
strategy_promotion_status   = not_promoted
```

The Risk Engine keeps absolute veto authority. No LLM gains execution
authority: Motor C classifies and summarizes, it never approves a trade. No
real capital in V2 — that is V3, and the 2026-12-26 decision supersedes the V1
roadmap on this point.

Paper trading may only start once observability exists, per the V1 safety
constraint.

## 10. Roles

The owner and ChatGPT orchestrate and audit. Claude implements approved work.
The owner approves every decision and performs every commit and push manually
through GitHub Desktop. No block begins without authorization from V2 General,
and no block is self-accepted: evidence goes back for review.

## 11. Restrictions

Do not: connect to live trading endpoints; load trading credentials; submit
orders; allocate real capital; claim empirical edge; invent performance
metrics; change risk limits without owner authorization; modify the Blueprint
or Investment Memo; commit or push.

## 12. Reporting

For each block: scope authorized, work performed, files created and modified,
commands run with their actual output, test results by category, findings with
severity, carry-forward items addressed, Git status, blockers, and the next
dependency.

Write state into `V2/99 History/` while working, not at the end. If this chat
fills up, a new one starts from those documents and loses nothing.

Technical documentation in English. Reports to the owner in Spanish.
