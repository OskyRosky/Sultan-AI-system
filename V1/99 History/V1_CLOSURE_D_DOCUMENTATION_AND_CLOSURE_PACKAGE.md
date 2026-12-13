# Block D — Documentation Reconciliation and V1 Closure Package

- Document revision: 0.6
- Date: 2026-12-12 (America/Costa_Rica)
- Executor: Claude (technical executor)
- Reviewers: Oscar (owner) and ChatGPT (auditor)
- Status: Block D ACCEPTED by the owner on 2026-12-12 after ChatGPT's review of the corrected package. Block E (final architectural audit) authorized. Formal V1 acceptance pending (Block E, then Block F owner acceptance). V1 is NOT formally closed.
- Status (rev 0.5): Block E accepted; V1 formally accepted by the owner on 2026-12-12 (America/Costa_Rica) as a Proof of Concept. Closure commit pending (owner).
- Status history: rev 0.1 proposed; rev 0.2 correction pass; rev 0.3 audit report stored, ready for review; rev 0.4 accepted.

Sultan AI Trading System V1 is a Proof of Concept. Its closure establishes
architectural and technical feasibility only. It does not establish empirical
trading edge, profitability, statistical validation, production readiness, or
any authorization to paper trade, trade live or allocate capital.

Provenance labels used below: EXEC = executed by Claude in this closure
process; AUDIT = ChatGPT independent review; HIST = historical result recorded
before 2026-12-12 and not re-executed.

## 1. Baseline

| Item | Value |
| --- | --- |
| Branch | `main` |
| HEAD at Block D start | `f5a5f4c90caea8ae851aeb4ec563f69bde77231e` (2026-12-12 18:45 -0600), working tree clean except `?? .claude/settings.local.json` (owner tooling) |
| Code baseline of the accepted regression | identical to `6ac751c` (Block C §1) |
| Block D scope | documentation and evidence only; no application code, contract, test or frozen document changed |

## 2. Status of the twelve stages

| Stage | Closure artifact or exception | V1 status | Executable verification (Block C, EXEC) |
| --- | --- | --- | --- |
| 00 Inicio | Exception by design: governance stage stays open while the decision log receives entries (`99 History/00 Inicio.md` §10, §14) | foundation complete | n/a |
| 01 Blueprint + Memo | Frozen v1.1 documents; no closure artifact needed | complete, frozen | n/a |
| 02 Data Platform | `02 Data Platform/docs/99_data_platform_v1_closure.md` | closed V1 | no offline suite; PostgreSQL script NOT EXECUTED (D-03) |
| 03 Feature Engineering | `03 Feature Engineering/docs/99_feature_engineering_v1_closure.md` | closed | 203 passed |
| 04 Research Layer | `04 Research Layer/docs/11_research_closure.md` | closed as framework | 119 passed |
| 05 Strategy Engine | `05 Strategy Engine/docs/35_strategy_engine_framework_closure.md` + accepted external audit (Block A) | framework complete, external audit accepted 2026-12-12 | 108 passed |
| 06 Backtesting Engine | `06 Backtesting Engine/docs/06B_CLOSURE_PACKAGE.md` | closed as 06B | 286 passed (177 need local Parquet, F-17) |
| 07 Signal Fusion + LLM Motors | `07 Signal Fusion + LLM Motors/docs/99_signal_fusion_llm_motors_closure.md` | closed, framework + dry-run | 15 passed |
| 08 Risk Engine | `08 Risk Engine/docs/99_risk_engine_closure.md` | closed, framework + dry-run | 16 passed |
| 09 Paper Trading | `09 Paper Trading/docs/99_paper_trading_closure.md` | closed, non-operational | no code |
| 10 Dashboard + Monitoreo | `10 Dashboard + Monitoreo/docs/99_dashboard_monitoring_closure.md` | closed, non-operational + accepted local prototype | typecheck, build pass; browser 126/127 (C-01) |
| 11 Live Small + Escalamiento | `11 Live Small + Escalamiento/docs/99_live_small_scaling_closure.md` | closed by owner acceptance 2026-12-05, blocked documentary architecture | QG-01 to QG-11 re-checked, all pass |

No Stage 12 exists; numbering 00–11 unchanged.

## 3. Stage 05 external audit (Block A)

- Evidence and remediation: `V1_CLOSURE_A_STAGE05_AUDIT_EVIDENCE.md` (package §0–§7; remediation §9; acceptance §10).
- Auditor: ChatGPT (AUDIT). Findings A-01 to A-04. A-01 to A-03 corrected with 17 tests, each negative test shown failing on a pre-fix copy (EXEC). A-04 manual complexity rubric in `05 Strategy Engine/docs/09_strategy_quality_gates.md`.
- Owner acceptance: 2026-12-12, after ChatGPT's review of the remediation.
- Original auditor report: STORED unchanged at `99 History/V1_CLOSURE_A_STAGE05_AUDIT_REPORT.md` on 2026-12-12, copied from the owner-identified source `/Users/sultan/Documents/Codex/2026-12-12/new-chat/outputs/V1_CLOSURE_A_STAGE05_AUDIT_REPORT.md` (read-only access). SHA-256 of source and destination: `5384300033d3b37c35a1c4d248467df217195e9b2761540c00aca8645c5e32b9`, equal to the reviewed original; byte comparison identical (8750 bytes). Traceability follow-up closed.
- Original audit verdict (auditor's record, unchanged): the audit was performed and the Stage 05 final audit requirement was NOT yet satisfied for closure, pending correction and verification of findings A-01 to A-04. The remediation (evidence §9) and the owner's acceptance after ChatGPT's review of that remediation (evidence §10) are later, separate records.
- F-19: V1 dossiers keep `dossier_prepared_pending_final_audit` as their artifact-level contract state. In V1 this state permits the verified synthetic 05 → 06 contract handoff, subject to the Stage 06 intake checks (including the Stage 05 validator added in A-03) and the non-operational governance state (§4). Audit acceptance does not authorize empirical evaluation or operational use. Identifier, code, contracts and validators unchanged (`99 History/05 Strategy Engine.md` §10, rev 1.4).

## 4. Handoffs (Block B, accepted)

Executable (EXEC, Block B; re-run in Block C):

| Boundary | Classification | Test evidence |
| --- | --- | --- |
| 06 → 07 → 08 | covered, permanent | `tests/integration/test_v1_handoff_06_07_08.py` — 14 passed; mutation check 5/5 detected (HIST, Block B rev 0.4) |
| 04 → 05 | covered, permanent (added) | `tests/integration/test_v1_handoff_04_05_status_vocabulary.py` — 19 passed; 4/4 mismatches detected |
| 05 → 06 | covered | Stage 06 dossier adapter tests — 26 passed, including the Stage 05 validator at intake (A-03); needs local Parquet |
| 03 → 06 | covered | Stage 06 loader, manifest, package tests; needs local Parquet |
| 02 → 03 | deferred to V2 | needs PostgreSQL (D-03); static column contract verified |
| 03 → 04 | deferred to V2 | no executable wiring in V1 |
| 04 → 07 | deferred to V2 | Motor A input is a V1 mock |

Documentary (verified on both sides, Block B §4.3): 08 → 09 `handoff_to_09 = blocked`; 09 → 10 `handoff_to_10 = documentary_only`; 10 → 11 `handoff_to_11 = documentary_only`. No operational adapter exists.

## 5. Regression summary (Block C, accepted)

Source: `V1_CLOSURE_C_FINAL_REGRESSION.md`. Python 3.11.9 with `poetry.lock` versions. Categories are not summed.

| Category | Result |
| --- | --- |
| Python stage suites (EXEC) | 03: 203, 04: 119, 05: 108, 06: 286, 07: 15, 08: 16 passed; 0 failed, 0 errors, 0 skipped |
| Python integration suites (EXEC) | 04 → 05: 19, 06 → 07 → 08: 14 passed |
| Stage 02 PostgreSQL script | NOT EXECUTED (D-03) |
| Stage 10 typecheck / build (EXEC) | pass / pass |
| Stage 10 browser checks (EXEC) | 126/127 with system Google Chrome; failure: `/favicon.ico` 404 (C-01). Run with Playwright's bundled Chromium: UNVERIFIED |
| Stage 11 documentary gates (EXEC re-check) | QG-01 to QG-11 pass |
| Repository governance checks (EXEC) | pass (§7) |
| Historical baseline (HIST) | 730 Python tests passed on 2026-12-01; Stage 10 127/127 browser checks in the 10.C authoring workspace |

Exceptions and local fixtures:

| ID | Dependency | Fingerprints / instructions | Clean checkout reproduces |
| --- | --- | --- | --- |
| F-17 | Four Stage 03 feature Parquet files declared by `03 Feature Engineering/manifests/feature_snapshot_technical_v1_1_0_0_20260608_163510.json`, under `data/features/technical_v1/1.0.0/{BTCUSDT,ETHUSDT}/{1d,4h}/features_5faf4e40-0087-4a63-95fe-03e9d11a3271.parquet` (git-ignored) | Paths, SHA-256 and sizes: `V1_CLOSURE_C_FINAL_REGRESSION.md` §6. Generation: Stage 03 feature flow (`03 Feature Engineering/flows/`), which reads Stage 02 PostgreSQL | Stage 03, 04, 05, 07, 08 suites and both integration suites in full; Stage 06 109 of 286 |
| C-03 | Stage 10 OHLCV export under `10 Dashboard + Monitoreo/prototype/public/data/ohlcv/` (5 JSON files, git-ignored), used by the `/history` view and its browser checks | Generation: `python3 "10 Dashboard + Monitoreo/prototype/scripts/export_ohlcv.py"` from the repository root, reading Stage 02 curated Parquet (`prototype/README.md` "Setup and launch"). Combined fingerprint of the 46 tested prototype files incl. the export: `0d03e53c34cea153` (Block C §4.2) | Typecheck and build; the `/history` view shows an explicit empty state without the export (README); browser checks on `/history` not run without it |

## 6. Findings and disposition register

Dispositions: CORRECTED (Block D documentation change), RESOLVED (earlier block), ACCEPTED LIMITATION, CARRIED TO V2, OPEN.

| ID | Finding | Disposition | Evidence / change |
| --- | --- | --- | --- |
| F-01 | Baseline references | RESOLVED | tracker §2 |
| F-02 | Stage 05 audit unevidenced | RESOLVED (Block A) | Three separate records: (1) original audit report with verdict "requirement not yet satisfied pending A-01 to A-04", archived unchanged at `99 History/V1_CLOSURE_A_STAGE05_AUDIT_REPORT.md`, SHA-256 `5384300033d3b37c35a1c4d248467df217195e9b2761540c00aca8645c5e32b9` verified; (2) remediation, `V1_CLOSURE_A_STAGE05_AUDIT_EVIDENCE.md` §9; (3) owner acceptance after ChatGPT review, same file §10 (§3) |
| F-03 | No permanent 06 → 07 → 08 test | RESOLVED (Block B) | §4 |
| F-04 | MASTER_STATUS §8 understated coverage | CORRECTED | MASTER_STATUS §8.0 added, §8.1 historical |
| F-05 | MASTER_STATUS §6 Stage 11 documentary "no" | CORRECTED | MASTER_STATUS §6 row 11 |
| F-06 | MASTER_STATUS §8 "Stage 10 does not exist" | CORRECTED | MASTER_STATUS §8.1 closing paragraph |
| F-07 | Stage 10 record: Stage 11 "not started" | CORRECTED | `10 Dashboard + Monitoreo.md` §12, §15 (rev 1.6) |
| F-08 | Stage 11 record §8 "None", §9 "No commits"; obsolete §3, §6 | CORRECTED | `11 Live Small + Escalamiento.md` §3, §6, §8, §9 (rev 1.8) |
| F-09 | Stage 00 record count 17; OI-26 table break | CORRECTED | `00 Inicio.md` (rev 1.3) states 20 entries; `00 Inicio/03_decision_log.md` blank line removed (20 rows render as one table) |
| F-10 / D-B6 | Stage 02 scheduler and freshness wording | CORRECTED | `02 Data Platform.md` §10, §11, §13 (rev 1.3); MASTER_STATUS §6, §11 Uncertainty 4. Observed logs separated from scheduler health, database connectivity / live read, and data freshness |
| F-11 | README and backlog stale | CORRECTED | `README.md`, `backlog.md` (Spanish, historical text preserved) |
| F-12 | Stage 05 contradictory closure statements | CORRECTED | `05 Strategy Engine.md` §10 (rev 1.3): three meanings of closure |
| F-13 / OI-13 / D-02 | Missing `V1_STAGE_STATUS_AND_CLOSURE_PLAN.md` | RESOLVED (owner agreed 2026-12-12) | `MASTER_STATUS.md` and `V1_FINAL_VERIFICATION_AND_CLOSURE.md` satisfy the tracking need; no duplicate document (§8) |
| F-14 / OI-18 | Stage 09 attributes the $1,500 paper notional to the Blueprint | CORRECTED (erratum recorded; closed Stage 09 doc unchanged) | `09 Paper Trading.md` §11 (rev 1.3); re-check: Blueprint `.docx` 0 occurrences, Memo 9 |
| F-15 / OI-27 | Blueprint footer "Versión 1.0 \| Marzo 2026" vs v1.1 | ACCEPTED LIMITATION (recorded; frozen document unchanged) | `01 Blueprint + Memo.md` §11 (rev 1.2); effect cosmetic, no citation depends on it |
| F-16 / D-05 | Empty `V1/`, `V2/`, `V3/`; tracked `Claude outputs/Stage10_10C_delivery.zip` | RESOLVED (owner agreed 2026-12-12): retained; closure evidence does not depend on them | §8; nothing deleted or moved |
| F-17 | Stage 06 needs four local Parquet | ACCEPTED LIMITATION, CARRIED TO V2 | §5 |
| F-18 | Stages 06/07/08 share top-level module names | CARRIED TO V2 (packaging) | Block B §7 |
| F-19 | Dossier state name after accepted audit | CORRECTED (rev 0.2 wording: V1 permits the verified synthetic 05 → 06 handoff under intake validation and non-operational governance; identifier preserved) | `05 Strategy Engine.md` §10 (rev 1.4) |
| C-01 | Browser 126/127, favicon 404 | ACCEPTED (Block C) | bundled-Chromium run UNVERIFIED; adding a favicon is a V2 cosmetic item |
| C-02 | `griffecli` needs `colorama` (lock marks it Windows-only) | ACCEPTED LIMITATION | Block C §3 |
| C-03 | Stage 10 OHLCV export is local | ACCEPTED LIMITATION, CARRIED TO V2 | §5 |
| B-01 | Prefect required for Stage 03 orchestration tests | RESOLVED (lock-pinned env) | Block C P03 |
| B-02 | 02 → 03, 03 → 04, 04 → 07 not executable in V1 | CARRIED TO V2 | §4 |
| D-03 | PostgreSQL items | CARRIED TO V2, four items separately | §10 |
| OI-26 | Decision log table break | CORRECTED | see F-09 |
| F-20 | Decisions after 2026-12-05 not yet in `00 Inicio/03_decision_log.md` (Stage 11 acceptance; V1 closure Blocks A–C; D-01 to D-05) | RESOLVED in Block F (2026-12-12): nine entries added with original dates and the marker `[registrada en el decision log 2026-12-12]` | `00 Inicio.md` §11; each entry keeps its original decision date separate from the date of entry |
| H-items | Recovery findings H01–H10 | RESOLVED (H03 on 2026-12-12) | MASTER_STATUS §2 |

Remaining Stage 11 items: the four issues transferred to the global audit
(OI-13, OI-18, OI-26, OI-27; definitions read from
`11 Live Small + Escalamiento/docs/open_issues_register.md` rows and §1.2) are
dispositioned above. P11: the four transferred Stage 11 issues were reviewed and dispositioned
above; no separate P11 register or mapping was identified in the repository. The eighteen future-activation requirements
stay OPEN and are carried forward unchanged (§10).

## 7. Governance state and architecture invariants

Governance flags (MASTER_STATUS §7, unchanged; verified in Block C §4.4):

```text
evidence_completeness_level        = framework_only
confidence_status                  = confidence_not_available
confidence_score                   = null
paper_trading_eligibility          = blocked
paper_trading_ready                = false
paper_trading_status               = not_started
handoff_to_09                      = blocked
stage_09_operational_start_allowed = false
handoff_to_10                      = documentary_only
stage_10_operational_start_allowed = false
handoff_to_11                      = documentary_only
stage_11_operational_start_allowed = false
live_trading_ready                 = false
live_trading_status                = not_allowed
capital_allocation_ready           = false
risk_approval                      = false
strategy_promotion_status          = not_promoted
```

Source-specific blocking vocabulary is preserved (`live_trading_status =
blocked` in Stages 07, 08, 11 docs; `paper_trading_status = blocked` in Stage
07); none is permissive.

Five analytical motors (MASTER_STATUS §3):

| Motor | Role | V1 state |
| --- | --- | --- |
| A | Macro / regime context | Stage 04 Regime Detection v1 diagnostics; Stage 07 context contract with mock input |
| B | Technical / systematic | Executable framework across 04, 05, 06 with synthetic/fictitious inputs; no empirical evidence |
| C | LLM / event classification | Contract only; no LLM call; no execution authority |
| D | Portfolio construction | Contract only (Stage 09) |
| E | Execution | Contract only (Stage 09); no order code |

Three transversal layers: data quality and lineage (Stage 02/03 validation,
manifests, Stage 06 manifest validator); model governance and experiment
tracking (Stage 04/05 registries, quality gates, dossier); audit, replay and
traceability (Stage 07/08 audit traces, Stage 10 audit/replay surface
contract, deterministic IDs verified in Block B).

Invariant checks (EXEC):

- Risk Engine veto: `test_risk_engine_veto_holds_against_optimistic_upstream_claims` passes — Stage 08 stays `blocked` with `risk_approval = false` when the upstream package claims readiness.
- No LLM execution authority: no LLM client import, no order-submission call and no trading credential in non-test code (Block C §4.4); `.env.example` keeps live and paper trading disabled with empty keys.
- No operational functionality introduced by V1 closure: closure changes were limited to validators (Block A), tests (Blocks A, B) and documentation.

PoC closure is not empirical validation: no real backtest, OOS, walk-forward,
robustness test, empirical confidence or strategy promotion exists.

## 8. Owner decisions (recorded 2026-12-12)

D-02 / OI-13 (definition from register: "`99 History/V1_STAGE_STATUS_AND_CLOSURE_PLAN.md`
does not exist anywhere in the repository; the Stage 11 master prompt lists it
'if available'. Either create it during the global V1 Closure Package or drop
it from the requirements"). Coverage today: `99 History/MASTER_STATUS.md` holds
project-wide stage status (§5, §6, §8, §10, §13), and
`99 History/V1_FINAL_VERIFICATION_AND_CLOSURE.md` holds the closure plan,
tracker, decisions and findings. DISPOSITION (owner agreed 2026-12-12): these two documents satisfy OI-13; no
duplicate status-plan document is created.

D-05. Facts: `V1/`, `V2/`, `V3/` are empty directories created 2026-12-05,
not tracked by Git (Git does not track empty directories) and not referenced by
any record. `Claude outputs/Stage10_10C_delivery.zip` (SHA-256 `843a8f099dc5`,
69 entries under `10 Dashboard + Monitoreo/` and `_10C_history_updates/`) is
tracked since `db7d3fd` (2026-12-05) and is a Stage 10.C delivery archive, not
a closure artifact. Impact on closure: none; no evidence depends on them.
DISPOSITION (owner agreed 2026-12-12): both are retained as they are; closure
evidence does not depend on them. Nothing was deleted, moved or reorganized.

F-20 (assigned to Block F). Decision-log entries for decisions after
2026-12-05 will be added in Block F. Each entry keeps its original decision
date in the Fecha column; the date it is entered in the log is marked
separately, following the existing `[documentada retrospectivamente ...]`
convention. F-20 stays open until the entries exist.

## 9. Evidence index

| Document | Content |
| --- | --- |
| `99 History/MASTER_STATUS.md` (rev 3.6) | Primary project status |
| `99 History/V1_FINAL_VERIFICATION_AND_CLOSURE.md` | Closure tracker, decisions, findings register |
| `99 History/V1_CLOSURE_A_STAGE05_AUDIT_REPORT.md` | Original Stage 05 audit report by ChatGPT, stored unchanged (SHA-256 `5384300033d3b37c35a1c4d248467df217195e9b2761540c00aca8645c5e32b9`) |
| `99 History/V1_CLOSURE_A_STAGE05_AUDIT_EVIDENCE.md` | Block A evidence, remediation and acceptance |
| `99 History/V1_CLOSURE_B_INTEGRATION.md` | Block B |
| `99 History/V1_CLOSURE_C_FINAL_REGRESSION.md` | Block C |
| `99 History/V1_CLOSURE_D_DOCUMENTATION_AND_CLOSURE_PACKAGE.md` | This package |
| `99 History/00 Inicio.md` … `11 Live Small + Escalamiento.md` | Stage records (00, 01, 02, 05, 09, 10, 11 updated in Block D) |
| `00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md` | V1/V2 boundary |
| `11 Live Small + Escalamiento/docs/open_issues_register.md` | 27 issues; 18 future-activation requirements |
| `tests/integration/` | Permanent integration tests |

## 10. Reproduction instructions

From the repository root, with Python 3.11.9 and the `poetry.lock` packages
(Block C §3 lists the method), each suite in its own process:

Commands updated for the V1 archive layout (§16):

```bash
export PYTHONDONTWRITEBYTECODE=1
for s in "V1/03 Feature Engineering" "V1/04 Research Layer" "V1/05 Strategy Engine" \
         "V1/06 Backtesting Engine" "V1/07 Signal Fusion + LLM Motors" "V1/08 Risk Engine"; do
  (cd "$s" && python -m pytest tests -q -p no:cacheprovider)
done
python -m pytest tests/integration/test_v1_handoff_04_05_status_vocabulary.py -q -p no:cacheprovider
python -m pytest tests/integration/test_v1_handoff_06_07_08.py -q -p no:cacheprovider
cd "V1/10 Dashboard + Monitoreo/prototype" && npm ci && npm run typecheck && npm run build
npm run start   # then, with Playwright Chromium: python3 -I qa/browser_check.py http://localhost:3000 /tmp/stage10-qa
```

Stage 06 requires the four Parquet files in §5; the `/history` browser checks
require the OHLCV export. PostgreSQL checks require separate authorization.

## 11. V2 carry-forward

- D-03, four separate items: database connectivity; live 02 → 03 read; launchd scheduler health (including Prefect event errors); data freshness of `ohlcv_curated`.
- F-17 and C-03: versioned test fixture or documented regeneration for the Stage 06 snapshot and the Stage 10 export.
- B-02: executable wiring and tests for 02 → 03, 03 → 04, 04 → 07.
- F-18: packaging to remove module-name collisions.
- C-01: re-run Stage 10 browser checks with Playwright's bundled Chromium; optionally add a favicon.
- Eighteen Stage 11 future-activation requirements, OPEN: OI-01 live-small capital discrepancy; OI-02 paper PnL window; OI-03 backtest/paper gap metric; OI-04 paper MDD basis; OI-05 kill-switch test definition; OI-06 scaling gate definition; OI-07 scaling increments; OI-08 per-trade limit revisions; OI-09 absolute vs percentage limits; OI-10 downgrade, rollback and reactivation; OI-11 governance-state terminology; OI-15 leverage wording; OI-16 Blueprint §7 vs Memo §7.2 gate sets; OI-19 live-scaled capital basis; OI-21 live-side isolation; OI-22 Stage 08 coverage of Memo limits; OI-23 Memo commitment signature; OI-24 kill-switch, circuit-breaker and deactivation assignment.
- MASTER_STATUS §9 dependency sequence (empirical evidence for Motor B first).

## 12. Acceptance checklist for Block E

Block E authorized on 2026-12-12 with Block D acceptance. Baseline to audit: `V1_FINAL_VERIFICATION_AND_CLOSURE.md` §6.8. Result: Block E accepted on 2026-12-12 (`V1_CLOSURE_E_FINAL_ARCHITECTURAL_AUDIT.md`).

- [ ] All twelve stages exist with a closure artifact or justified exception (§2).
- [ ] Stage 05 external audit accepted; original report stored and hash-verified (§3).
- [ ] Required executable handoffs verified; documentary handoffs classified (§4).
- [ ] Regression evidence complete with exceptions named (§5).
- [ ] Five motors and three transversal layers correctly represented (§7).
- [ ] Risk Engine veto and absence of LLM execution authority verified (§7).
- [ ] No unauthorized operational functionality (§7).
- [ ] Every material finding resolved or dispositioned; D-02 and D-05 resolved; F-20 entries added in Block F (§6, §8).
- [ ] No unsupported readiness or profitability claim in the records.
- [ ] Historical records, this package, the tracker and MASTER_STATUS agree.

## 13. V2 entry conditions

V2 planning may start only after: Blocks D and E accepted; owner acceptance of
V1 (Block F) recorded with date and commit. V1 closure authorizes V2 planning
and subsequently approved development only. It does not authorize paper
trading, live trading or capital allocation; each requires its own
empirical, operational, promotion and risk prerequisites plus explicit human
authorization, which is necessary but not sufficient.

## 14. Claims not verified in Block D

- Scheduler health, database connectivity, the live 02 → 03 read and data freshness (D-03).
- Stage 10 browser checks under Playwright's bundled Chromium (C-01).
- Whether any "P11" item exists outside the four transferred Stage 11 issues: no separate register or mapping was identified (§6).

## 16. V1 archive relocation (2026-12-12, Block F)

Authorized by the owner with formal V1 acceptance. The directories
`00 Inicio` … `11 Live Small + Escalamiento` and `99 History` were moved
unchanged into `V1/` (20,054 files; names and contents preserved). Shared
resources stay at the repository root: `data/`, `tests/`, `scripts/`,
`configs/`, `pyproject.toml`, `poetry.lock`. A root symlink
`02 Data Platform -> V1/02 Data Platform` keeps the absolute path used by the
owner's two LaunchAgents (`com.sultan.ohlcv.reconciliation.morning/.evening`);
no LaunchAgent or external service was changed.

Path paragraphs elsewhere in this package and in the closure evidence
describe the audited snapshot `9173af2` (pre-relocation layout) and are kept
as written; read stage paths as relative to `V1/` from now on.

Path adjustments made to preserve behaviour (no logic change):

| File (new path) | Change |
| --- | --- |
| `V1/02 Data Platform/flows/config.py` | default `PROJECT_ROOT` = repository root (`parents[1]` of the stage dir) |
| `V1/03 Feature Engineering/features/config.py` | `PROJECT_ROOT` = repository root; `STAGES_ROOT` for the Stage 02 `.env` |
| `V1/06 Backtesting Engine/loaders/feature_snapshot_loader.py` | default repository root `parents[3]`; default schema from the stages root |
| `V1/06 Backtesting Engine/tests/test_feature_snapshot_loader.py` | Parquet fixtures copied from the repository root |
| `tests/integration/test_v1_handoff_04_05_status_vocabulary.py`, `tests/integration/test_v1_handoff_06_07_08.py` | `V1_ROOT` for stage folders |
| `V1/02 Data Platform/scripts/run_ohlcv_reconciliation.sh` | log dir and flow path under `V1/` |
| `V1/10 Dashboard + Monitoreo/prototype/scripts/export_ohlcv.py` | output dir under `V1/` |
| `check_sultan_stack.sh` | stage presence checked under `V1/` |
| `.gitignore` | reconciliation-log rule moved to `V1/02 Data Platform/logs/ohlcv_reconciliation/*` |

Verification after the move (EXEC, Python 3.11.9 `poetry.lock` stack):
integration 04 → 05 19 and 06 → 07 → 08 14 passed; root `pytest` 33 passed;
Stage 03 203, 04 119, 05 108, 06 286, 07 15, 08 16 passed. Stage 02 config via
the root symlink, Stage 03 config and the Stage 06 loader default all resolve
`data/` at the repository root. Ignore rules verified for `.env`, reconciliation
logs, `node_modules`, `.next`, the OHLCV export and `data/`. Stage 05 audit
report SHA-256 unchanged. Not verified: an actual launchd run after the move
(next scheduled run 2026-12-13 10:05 America/Costa_Rica) and Stage 10
`npm run build` at the new path (the generated `.next` must be rebuilt).

## 15. Revision history

| Rev | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-12 | V1 Closure Package proposed; documentation reconciled in Block D. |
| 0.6 | 2026-12-12 | V1 archive relocation recorded (§16); reproduction commands updated for `V1/`. |
| 0.5 | 2026-12-12 | Block F: Block E accepted; V1 formally accepted as a Proof of Concept; F-20 resolved. |
| 0.4 | 2026-12-12 | Block D accepted by the owner after ChatGPT's review of the corrected package; Block E authorized. F-02 row records the archived, hash-verified report separately from remediation and acceptance. C-01, D-03, F-17 dispositions unchanged; F-20 open, assigned to Block F. |
| 0.3 | 2026-12-12 | Original Stage 05 audit report stored unchanged at `99 History/V1_CLOSURE_A_STAGE05_AUDIT_REPORT.md` (SHA-256 verified); §3 traceability wording replaced with the actual result; evidence index and Block E checklist updated. |
| 0.2 | 2026-12-12 | Correction pass (auditor corrections agreed by the owner): F-19 dossier wording corrected (§3, §6); D-02 and D-05 recorded as resolved, F-20 assigned to Block F, P11 statement (§6, §8); tracker current sections aligned. Package remains ready for review. |
