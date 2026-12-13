# 09 Strategy Quality Gates

## Purpose

Strategy Quality Gates define whether a registered conceptual candidate is sufficiently coherent, traceable, constrained, and testable to proceed to future Strategy Closure review.

Quality Gates operate only on a valid `StrategyCandidateRegistryEntry` from Block 08 with status `registered_pending_quality_gates`.

They are structural governance checks. They are not empirical validation and do not demonstrate edge, profitability, robustness, safety, or trading readiness.

## Required Origin

The required flow is:

```text
Eligible Hypothesis Decision -> SignalDefinition -> RegimeContextFrame -> RuleDefinition -> StrategyCandidate -> RiskTemplate -> Registry Entry -> Quality Gate Assessment
```

Quality Gates cannot originate directly from evidence, findings, hypotheses, signals, regime frames, rules, candidates, or risk templates outside the Registry contract.

## Gate Themes

Quality gates should evaluate:

- Maximum acceptable complexity.
- Traceability to governed 04 artifacts.
- Evidence governance readiness.
- Explicit assumptions and limitations.
- Structural overfitting risk.
- Rule clarity.
- Risk template completeness.
- Falsification readiness.
- Explicit non-performance scope.

## Block 09 Gate Types

The initial gate set is:

- `traceability`
- `governance_fields`
- `structural_complexity`
- `evidence_governance_readiness`
- `risk_template_completeness`
- `falsification_readiness`
- `non_performance_scope`

Every assessment must include all gate types.

## Assessment Status

Block 09 allows only derived assessment statuses:

- `passed_pending_strategy_closure`
- `failed_requires_revision`

`passed_pending_strategy_closure` means the conceptual registry entry may later be reviewed by Block 10. It does not mean closure, dossier readiness, backtest authorization, trading approval, or validated strategy status.

## Falsification References

`StrategyQualityGateAssessment` is a procedural governance-evaluation artifact. It verifies that upstream falsification references remain present through the registry entry, candidate, and risk template chain, but it does not generate a new falsification reference set of its own.

## Complexity

Candidate design should avoid unnecessary degrees of freedom. Complexity must be justified before downstream testing.

### V1 Manual Complexity Review Rubric

Status: ready for owner review (added 2026-12-12, V1 closure Block A, audit finding A-04). Not yet accepted.

This rubric operationalizes the existing conceptual `structural_complexity` gate. It does not replace the gate, add automated scoring, or set numerical limits. A human reviewer applies it and records the outcome in the `structural_complexity` `QualityGateResult` (`passed`, `assessment_summary`, `limitations`, `audit_reference`).

Components in scope: every rule, filter, condition, threshold, regime restriction, and risk-template element of the candidate.

What the reviewer checks for each component:

1. Purpose. The component has a written purpose that states what it is meant to capture or prevent.
2. Traceability. The purpose traces to a governed source: a hypothesis, finding, signal definition, regime context frame, or rule falsification reference already in the candidate chain.
3. Justification for added complexity. Any component beyond the minimal expression of the source hypothesis has a written reason why the simpler form is insufficient.
4. Threshold rationale. Every threshold or parameter value states where it comes from (source research, domain convention, or explicit assumption) and is not justified by expected historical performance.
5. Non-redundancy. The component is not a duplicate or near-duplicate of another component.
6. Falsifiability. The component does not prevent the candidate's falsification criteria from being evaluated.

Evidence required to justify a rule, filter, or threshold:

- a reference to the governed source in the candidate chain;
- the written purpose and, where applicable, the reason for added complexity;
- for thresholds, the stated origin of the value;
- any known limitation recorded in the component's `limitations`.

Pass: every component has a documented purpose and traceability, every addition beyond the minimal form has a written justification, and no check above raises an open concern.

Return for revision (gate `passed = False`, assessment `failed_requires_revision`) when any component is:

- undocumented: no written purpose or no traceable source;
- unsupported: added complexity or a threshold without a stated justification or origin, or justified by expected historical performance;
- redundant: duplicating another component without a stated reason.

The reviewer records which components triggered revision and why. The rubric judges design discipline only. It does not assess profitability, edge, or empirical robustness, and passing it authorizes nothing downstream.

## Structural Overfitting

Quality gates must challenge candidates that appear shaped around expected historical performance, excessive filters, brittle thresholds, or unstated optimization.

## Explicit Non-Scope

Quality gates do not:

- validate profitability;
- confirm edge;
- assert empirical robustness;
- close a candidate;
- prepare dossier handoff;
- authorize backtesting;
- approve deployment;
- authorize trading;
- calculate return, PnL, drawdown, hit rate, Sharpe, Sortino, Calmar, or other performance statistics;
- assign capital, sizing, stops, targets, leverage, or execution settings.
