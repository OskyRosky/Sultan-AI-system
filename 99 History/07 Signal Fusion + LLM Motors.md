# 07 Signal Fusion + LLM Motors — Historical Record

- Stage: `07 Signal Fusion + LLM Motors`
- Document revision: 1.2
- Reconciled on: 2026-12-01 (America/Costa_Rica)
- Execution timestamp: 2026-12-02 UTC
- Verification method: direct read-only inspection plus test execution

## 1. Original objective and Blueprint alignment

Blueprint Capa 6 (Validacion y Signal Fusion). The formal bridge between the
Motor B output of Stage 06 and the Risk Engine of Stage 08. Produces fused
signal candidates, never trade approvals.

## 2. Scope and responsibilities

15 blocks, 00 through 14: Stage Charter, Input Contract Layer, Motor B
Adapter, Motor A Context Layer + Regime Strategy Activation Rules, Motor C
Event/LLM Classifier Contract, LLM Safety, Signal Candidate Normalization,
Bull/Bear Debate Layer, Deterministic Signal Fusion Engine, Confidence
Status and Aggregation Policy, Downstream Eligibility and Risk Handoff,
Audit/Traceability/Replay, Mock and Dry-Run Fixtures, Quality Gates, Stage
Closure.

## 3. Historical development summary

This stage did not exist in the original scaffold. It was inserted on
2026-05-31 during the repository cleanup, when it was identified that the
Blueprint requires an intermediate fusion phase between backtesting and the
Risk Engine. Without it, the Risk Engine would be vetoing raw Motor B
signals instead of fused multi-motor signals.

Structure validated across several iterations, with four corrections applied
before construction. A minimal executable dry-run was added later in V1.
22 commits, 2026-05-31 to 2026-06-21.

## 4. Major architectural decisions

Four corrections applied to the proposed structure before building:

1. Signal Candidate Normalization moved ahead of the Bull/Bear Debate Layer.
   Debate agents need normalized inputs to argue over.
2. `regime_strategy_activation_rules` added to Block 03, defining which
   Motor B strategy families activate, degrade or block per regime.
3. An explicit base weights table added to Block 03, replacing an undefined
   weight production mechanism.
4. An explicit deterministic confidence aggregation rule added to Block 09,
   replacing three loosely named confidence concepts.

Further architectural points:

- Motor A, Motor B and Motor C are parallel independent inputs converging on
  Signal Candidate Normalization. Motor A was built before Motor C for
  pragmatic reasons only (Regime Detection v1 already existed in Stage 04),
  not because of a technical dependency.
- Event precedence rules in Block 08: a high or critical Motor C event can
  modulate, degrade or suspend Motor A regime weights. A bullish regime does
  not override a critical event.
- Fusion is deterministic and traceable; no ML ensemble in V1.
- LLM output is metadata and evidence, never execution authority.

## 5. Implemented components and relevant files

Counting definition: implementation modules are `.py` files excluding `test_*.py`; test files are `test_*.py`; documents are `.md`. `__pycache__` is excluded throughout.

9 implementation modules, 3 test files, 16 documents. 12 `.py` files in total.

| Path | Purpose |
| --- | --- |
| `src/contracts.py` | Contract dataclasses |
| `src/motor_b_adapter.py` | `RawDiagnosticsHandoffContract` adapter |
| `src/normalizer.py` | Signal candidate normalization |
| `src/fusion_engine.py` | Deterministic fusion |
| `src/confidence_governance.py` | Confidence aggregation policy |
| `src/risk_handoff.py` | `RiskHandoffPackage` construction |
| `src/audit_trace.py` | Audit trace and stable hashing |
| `src/dry_run.py` | Minimal executable dry-run |
| `docs/14_motor_b_raw_diagnostics_adapter_contract.md` | Adapter contract |
| `docs/99_signal_fusion_llm_motors_closure.md` | Stage closure |

## 6. Inputs, outputs, dependencies, handoff contracts

- Inputs: Motor B Output Contract and `RawDiagnosticsHandoffContract` from
  Stage 06; regime context from Stage 04; future Motor A and Motor C inputs.
- Outputs: `NormalizedSignalCandidate`, `DebateSummary`,
  `FusedSignalCandidate`, `ConfidenceGovernanceResult`,
  `RiskHandoffPackage`, `Stage07AuditTrace`.
- Consumer: `08 Risk Engine`.

## 7. Testing history and current verification results

Executed 2026-12-01:

```text
15 passed
```

This matches the historical record of 15 passing tests exactly. Tests cover
the Motor B raw diagnostics adapter, the Stage 07 dry-run, and governance
preservation. All inputs are synthetic and labeled `synthetic_dry_run_only`.


### Cross-stage contract integration check (finding H10)

An ephemeral executable contract integration check was run on 2026-12-01
outside the repository, reading repository code only and writing nothing. It
built a Stage 06 `RawDiagnosticsHandoffContract` from the Stage 06 synthetic
test fixture, fed it to the Stage 07 adapter and dry-run, and fed the
resulting Stage 07 `RiskHandoffPackage` to the Stage 08 intake.

What this is. A verification that the contracts fit and that blocked states
propagate across real code paths, using artifacts generated from synthetic
fixtures. The artifacts are structurally genuine: each was produced by the
owning stage's own constructor, not hand-written.

What this is NOT. It is not empirical trading evidence. No market data, no
real backtest, no real strategy parameters and no real performance were
involved at any step. `evidence_completeness_level` stayed `framework_only`
throughout, which is exactly why every gate returned blocked.

| Step | Result |
| --- | --- |
| Stage 06 produced | `RawDiagnosticsHandoffContract` id `raw-handoff-5f313d01d02fb577` |
| Stage 07 adapter | `adapter_status = accepted_for_dry_run_only`, `source_artifact_type = RawDiagnosticsHandoffContract` |
| Stage 07 produced | `RiskHandoffPackage` id `risk-handoff-package-72f4d1ee28e33fee`, `risk_handoff_status = blocked` |
| Stage 08 intake | ACCEPTED the real Stage 07 package |
| Stage 08 decided | `risk_decision_status = blocked`, `handoff_to_09 = blocked`, `stage_09_operational_start_allowed = False` |

The contracts fit, and the blocked state propagates correctly across the three
stages.

Important qualification: no such integration test exists inside the
repository, and this check was ephemeral. Each stage's own tests build their
inputs locally. Stage 07's `default_mock_payload()` and Stage 08's
`default_stage07_risk_handoff_payload()` construct inputs from literals rather
than from the upstream stage. A permanent, version-controlled integration test
for 06 → 07 → 08 is registered as a V1 Closure Package verification item.

## 8. Audit history and resolved findings

The 2026-06-21 Claude Code audit found Stage 07 to be documentation only,
with zero Python. That audit predates the dry-run, which was added
afterwards. This reconciliation confirms 9 executable modules and 15 passing
tests.

The same audit raised a Minor finding: Stage 07 referenced the Motor B
Output Contract but not the `RawDiagnosticsHandoffContract` that Stage 06
actually produces. RESOLVED. `docs/14_motor_b_raw_diagnostics_adapter_contract.md`
and `src/motor_b_adapter.py` now document and implement that mapping, with a
dedicated test.

## 9. Relevant Git commits

22 commits, 2026-05-31 to 2026-06-21.

Material commits:

| Commit | Date | Artifact |
| --- | --- | --- |
| `44d8864` | 2026-06-01 | Stage closure `99_signal_fusion_llm_motors_closure.md` |
| `f1ed144` | 2026-06-21 | Raw diagnostics adapter contract `14_motor_b_raw_diagnostics_adapter_contract.md` |
| `33076e2` | 2026-06-21 | Minimal executable dry-run `src/dry_run.py` |

## 10. Current implementation and closure status

```text
stage_status = closed_as_documented_framework
operational_status = non_operational
evidence_completeness_level = framework_only
paper_trading_eligibility = blocked
paper_trading_ready = false
handoff_to_09 = blocked
confidence_status = confidence_not_available
confidence_score = null
```

The closure explicitly states it is documentation-first, with a minimal
executable dry-run for contract validation using synthetic mocks only. The
dry-run does not change the non-operational closure.

## 11. Known limitations, gaps, technical debt

- No production LLM adapter. Motor C exists as a contract only; there is no
  implementation and no LLM is wired in.
- Motor A consumes Regime Detection v1, which is in-memory diagnostics using
  global statistics, not an operational rolling/online engine.
- The Bull/Bear debate layer is contractual; no debate agents run.
- The fusion engine processes mocks, not real evidence.

## 12. Remaining V1 work

None.

## 13. Deferred V2 work

- Real Motor C with a production LLM processing real events.
- Promote Motor A from diagnostics to an operational context engine.
- Run fusion against real Motor B evidence once Stage 06 produces it.

## 14. Closure criteria

Satisfied: all 15 blocks documented, dry-run executable and passing,
blocked states preserved through closure, formal handoff to Stage 08.

## 15. Recommended next actions

None for V1.

## 16. Evidence references

- `07 Signal Fusion + LLM Motors/docs/99_signal_fusion_llm_motors_closure.md`
- `07 Signal Fusion + LLM Motors/docs/14_motor_b_raw_diagnostics_adapter_contract.md`
- `07 Signal Fusion + LLM Motors/src/dry_run.py`

## 17. Document revision history

| Rev | Date | Change |
| --- | --- | --- |
| 1.0 | 2026-12-01 | Created during Project Recovery & Historical Reconciliation |
| 1.1 | 2026-12-01 | Revision 2 reconciliation. Applied findings H01-H10. Date corrected from the UTC execution timestamp to the America/Costa_Rica reporting timezone. |
| 1.2 | 2026-12-02 | Integration check reframed as an executable contract check over synthetic-fixture artifacts, not empirical evidence. Module and test counts made explicit. |
