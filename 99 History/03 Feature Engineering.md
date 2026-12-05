# 03 Feature Engineering — Historical Record

- Stage: `03 Feature Engineering`
- Document revision: 1.2
- Reconciled on: 2026-12-01 (America/Costa_Rica)
- Execution timestamp: 2026-12-02 UTC
- Verification method: direct read-only inspection plus test execution

## 1. Original objective and Blueprint alignment

Blueprint Capa 3. Turn curated OHLCV into versioned, reproducible technical
features with explicit quality gates and a manifest-bound snapshot.

## 2. Scope and responsibilities

- Technical feature calculation across returns, trend, volatility, momentum,
  breakout context, volume and candle structure.
- Feature contracts and semantic versioning.
- Quality validation including lookahead-bias checks.
- Storage to Parquet and PostgreSQL.
- Snapshot manifests for downstream consumption.

## 3. Historical development summary

Built across 13 blocks from 2026-05-03. Initially closed as smoke-test only;
reclassified during post-audit stabilization once a full production snapshot
was generated on 2026-06-08. 23 commits, 2026-05-03 to 2026-06-08.

## 4. Major architectural decisions

- Wide-table storage format over long-table.
- `feature_set = technical_v1`, `feature_version = 1.0.0`, semantic
  versioning policy.
- State naming over event naming (`ema20_above_ema50`, not
  `ema20_ema50_cross`) to preserve the feature-versus-signal distinction.
- OHLCV freshness gate as the first task of the orchestration flow.
- Structural warm-up NaN policy documented per indicator.
- Strict prohibition on BUY/SELL signals at this stage.

## 5. Implemented components and relevant files

Counting definition: implementation modules are `.py` files excluding `test_*.py`; test files are `test_*.py`; documents are `.md`. `__pycache__` is excluded throughout.

18 implementation modules, 17 test files, 29 documents. 35 `.py` files in total.

| Path | Purpose |
| --- | --- |
| `features/` | 16 calculation and storage modules |
| `flows/generate_features_flow.py` | Orchestration flow |
| `manifests/feature_snapshot_technical_v1_1_0_0_20260608_163510.json` | Production snapshot manifest |
| `sql/001-003` | Tables, indexes, monitoring views |
| `docs/99_feature_engineering_v1_closure.md` | Stage closure |

## 6. Inputs, outputs, dependencies, handoff contracts

- Input: `public.ohlcv_curated` from Stage 02.
- Output: feature snapshot bound by manifest.
- Consumers: `04 Research Layer`, `06 Backtesting Engine`.

Production snapshot verified in this reconciliation:

```text
snapshot_id  = feature_snapshot_technical_v1_1_0_0_20260608_163510
feature_set  = technical_v1
version      = 1.0.0
source_table = public.ohlcv_curated
status       = complete
ready_for_backtesting = true
code_commit  = 0b70959f21934e9bd2c4e86e09cf19cf8286ab28
```

| Series | Rows |
| --- | --- |
| BTCUSDT 1d | 3,217 |
| BTCUSDT 4h | 19,289 |
| ETHUSDT 1d | 3,217 |
| ETHUSDT 4h | 19,289 |
| **Total** | **45,012** |

## 7. Testing history and current verification results

Executed 2026-12-01 in an isolated Linux environment.

First run, without Prefect installed:

```text
197 passed, 6 failed
```

The 6 failures were all in `tests/test_generate_features_flow_orchestration.py`
with `AttributeError: 'function' object has no attribute 'fn'`.

ROOT CAUSE CONFIRMED (finding H02). `flows/generate_features_flow.py` defines a
fallback decorator when Prefect is not importable. That fallback returns the
plain function and does not expose the `.fn` attribute that a real Prefect
`@task` or `@flow` provides. The tests call
`flow_module.generate_features_flow.fn(...)`, which only exists under real
Prefect. This is an environment dependency, not an implementation defect.

Second run, with `prefect==3.6.29` installed, the version pinned in
`poetry.lock`:

```text
203 passed
```

All 203 Feature Engineering tests pass. No test in this stage remains
unverified.

## 8. Audit history and resolved findings

A post-audit stabilization reclassified the stage from
`dataset_status = smoke_test_only_not_production_ready` and
`snapshot_status = not_available` to a complete production snapshot. The
closure document preserves both the historical and the final status, which
is good audit practice and was confirmed in this inspection.

## 9. Relevant Git commits

23 commits, 2026-05-03 to 2026-06-08. Snapshot code commit `0b70959`.

Material commits:

| Commit | Date | Artifact |
| --- | --- | --- |
| `a03c33d` | 2026-05-17 | Stage closure `99_feature_engineering_v1_closure.md` |
| `0b70959` | 2026-06-08 | Production snapshot code commit recorded in the manifest |

## 10. Current implementation and closure status

```text
feature_engineering_status   = closed
feature_snapshot_status      = available
backtesting_feature_readiness = ready
stage_09_readiness           = blocked
```

`backtesting_feature_readiness = ready` means only that a usable snapshot
exists as input for Stage 06. It does not mean backtesting ran.

## 11. Known limitations, gaps, technical debt

- A documented historical gap in the 4h series is recorded in
  `docs/gap_report_4h_historical.md`; Stage 06 must be gap-aware.
- The snapshot is dated 2026-06-08 and has not been regenerated since.
- The Prefect fallback decorator in `flows/generate_features_flow.py` does
  not replicate the real Prefect interface. It omits `.fn`, so the 6
  orchestration tests silently fail without Prefect rather than skipping.
  Minor technical debt: a `pytest.importorskip` guard would make the
  dependency explicit.

## 12. Remaining V1 work

None.

## 13. Deferred V2 work

- Regenerate the snapshot against current data before any real backtest.
- Extend the feature catalog beyond `technical_v1` if research requires it.

## 14. Closure criteria

Satisfied: production snapshot available, manifest validated, quality report
referenced, closure document present.

## 15. Recommended next actions

None for V1. Regenerate the snapshot when V2 backtesting begins.

## 16. Evidence references

- `03 Feature Engineering/docs/99_feature_engineering_v1_closure.md`
- `03 Feature Engineering/manifests/feature_snapshot_technical_v1_1_0_0_20260608_163510.json`
- `03 Feature Engineering/docs/gap_report_4h_historical.md`

## 17. Document revision history

| Rev | Date | Change |
| --- | --- | --- |
| 1.0 | 2026-12-01 | Created during Project Recovery & Historical Reconciliation |
| 1.1 | 2026-12-01 | Revision 2 reconciliation. Applied findings H01-H10. Date corrected from the UTC execution timestamp to the America/Costa_Rica reporting timezone. |
| 1.2 | 2026-12-02 | Module and test counts restated with an explicit counting definition. |
