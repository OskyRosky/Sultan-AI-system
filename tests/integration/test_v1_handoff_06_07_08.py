"""Permanent V1 cross-stage integration test: 06 -> 07 -> 08.

Scope (V1 Final Verification & Closure, Block B):
- Every artifact is built by its owning stage's own constructors.
- The only synthetic input is the Stage 06 raw SimulationResult fixture,
  mirroring the Stage 06 unit-test fixture. No market data, no real backtest,
  no strategy parameters. This verifies contract integration and blocked-state
  propagation only. It is not empirical trading evidence.
- Stage 07 Motor A and Motor C inputs are Stage 07's own V1 mocks; they have no
  executable upstream in V1.

Stages 06, 07 and 08 use colliding top-level module names (for example
`contracts`, `audit_trace`, `dry_run`), so each stage is loaded in isolation and
artifacts cross stage boundaries through their serialized contracts, as the
handoff documents specify.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import importlib
from pathlib import Path
import sys
from types import ModuleType

import pytest


REPO_ROOT = Path(__file__).resolve().parents[2]
V1_ROOT = REPO_ROOT / "V1"  # stage folders archived under V1/
STAGE06_ROOT = V1_ROOT / "06 Backtesting Engine"
STAGE07_SRC = V1_ROOT / "07 Signal Fusion + LLM Motors" / "src"
STAGE08_SRC = V1_ROOT / "08 Risk Engine" / "src"

BASE_TIME = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _top_level_names(root: Path) -> set[str]:
    names = set()
    for entry in root.iterdir():
        if entry.suffix == ".py":
            names.add(entry.stem)
        elif entry.is_dir() and (entry / "__init__.py").exists():
            names.add(entry.name)
    return names


def _load_stage(root: Path, module_names: tuple[str, ...]) -> dict[str, ModuleType]:
    """Import a stage's modules without leaking them into other stages."""

    own_names = _top_level_names(root)
    stashed = {
        name: sys.modules.pop(name)
        for name in list(sys.modules)
        if name.split(".")[0] in own_names
    }
    saved_path = list(sys.path)
    sys.path.insert(0, str(root))
    try:
        loaded = {name: importlib.import_module(name) for name in module_names}
    finally:
        sys.path[:] = saved_path
        for name in list(sys.modules):
            if name.split(".")[0] in own_names:
                del sys.modules[name]
        sys.modules.update(stashed)
    return loaded


S06 = _load_stage(
    STAGE06_ROOT,
    (
        "simulation.gap_aware_simulation_core",
        "metrics.performance_metrics_layer",
        "registry.raw_diagnostics_registry",
        "handoff.raw_diagnostics_handoff_contract",
    ),
)
S07 = _load_stage(STAGE07_SRC, ("dry_run", "motor_b_adapter"))
S08 = _load_stage(STAGE08_SRC, ("dry_run", "intake"))

_sim = S06["simulation.gap_aware_simulation_core"]
_metrics = S06["metrics.performance_metrics_layer"]
_registry = S06["registry.raw_diagnostics_registry"]
_handoff = S06["handoff.raw_diagnostics_handoff_contract"]
Stage08IntakeError = S08["intake"].Stage08IntakeError


# --- Stage 06: synthetic raw simulation fixture, real Stage 06 constructors ---


def _simulation_result():
    trade = _sim.TradeRecord(
        trade_id="trade-1",
        symbol="BTCUSDT",
        timeframe="1d",
        entry_timestamp=BASE_TIME,
        exit_timestamp=BASE_TIME + timedelta(days=1),
        entry_price=100.0,
        exit_price=110.0,
        quantity=1.0,
        direction=_sim.PositionState.LONG,
        fees_paid=1.0,
        slippage_paid=1.0,
        gross_pnl=10.0,
        net_pnl=8.0,
        expected_time_delta="1 day, 0:00:00",
        detected_gap_count=0,
        max_gap_multiple=1.0,
        crosses_gap=False,
    )
    return _sim.SimulationResult(
        simulation_id="sim-v1-integration",
        package_id="pkg-v1-integration",
        strategy_id="strategy-v1-integration",
        strategy_version="1.0.0",
        snapshot_id="snapshot-v1-integration",
        simulation_status=_sim.SimulationStatus.COMPLETED_RAW_EXECUTION,
        output_scope="raw_execution_scaffold",
        simulation_reason="Synthetic raw execution scaffold for V1 integration test.",
        starting_capital=100.0,
        ending_capital=108.0,
        equity_curve=(
            {"timestamp": BASE_TIME.isoformat(), "equity": 100.0},
            {"timestamp": (BASE_TIME + timedelta(days=1)).isoformat(), "equity": 108.0},
        ),
        trades=(trade,),
        total_trade_count=1,
        total_winning_trades=1,
        total_losing_trades=0,
        total_breakeven_trades=0,
        assumptions_reference="assumptions-v1-integration",
        governance_reference="governance-v1-integration",
        temporal_reference="temporal-v1-integration",
    )


def _stage06_handoff():
    simulation = _simulation_result()
    diagnostics = _metrics.calculate_performance_diagnostics(simulation)
    record = _registry.create_raw_diagnostics_registry_record(simulation, diagnostics)
    contract = _handoff.create_raw_diagnostics_handoff_contract(record)
    return simulation, diagnostics, record, contract


def _run_chain(motor_b_payload: dict):
    stage07_payload = S07["dry_run"].default_mock_payload()
    stage07_payload["motor_b"] = motor_b_payload
    stage07 = S07["dry_run"].run_stage07_dry_run(stage07_payload)
    stage08 = S08["dry_run"].run_stage08_dry_run(stage07.risk_handoff_package.to_dict())
    return stage07, stage08


@pytest.fixture()
def chain():
    simulation, diagnostics, record, contract = _stage06_handoff()
    stage07, stage08 = _run_chain(contract.to_dict())
    return {
        "simulation": simulation,
        "diagnostics": diagnostics,
        "record": record,
        "contract": contract,
        "stage07": stage07,
        "stage08": stage08,
    }


# --- Golden path ---


def test_stage06_builds_raw_diagnostics_handoff_contract(chain) -> None:
    contract = chain["contract"]
    record = chain["record"]
    assert type(contract).__name__ == "RawDiagnosticsHandoffContract"
    assert contract.handoff_scope == "raw_diagnostics_handoff_only"
    assert contract.registry_record_id == record.registry_record_id
    assert contract.diagnostics_id == record.diagnostics_id
    assert contract.simulation_id == chain["simulation"].simulation_id
    assert contract.strategy_id == "strategy-v1-integration"


def test_stage07_motor_b_adapter_accepts_stage06_contract(chain) -> None:
    motor_b = S07["motor_b_adapter"].adapt_motor_b_raw_diagnostics(chain["contract"].to_dict())
    assert motor_b.adapter_status == "accepted_for_dry_run_only"
    assert motor_b.source_artifact_type == "RawDiagnosticsHandoffContract"
    assert motor_b.handoff_contract_id == chain["contract"].handoff_contract_id
    assert motor_b.evidence_completeness_level == "framework_only"


def test_traceability_across_06_07_08(chain) -> None:
    contract = chain["contract"]
    s07 = chain["stage07"]
    s08 = chain["stage08"]

    normalized_b = s07.normalized_motor_b_input
    assert normalized_b.source_artifact_id == contract.handoff_contract_id
    assert normalized_b.strategy_id == contract.strategy_id
    assert normalized_b.normalization_status == "accepted_for_dry_run_only"

    candidate_ids = {c.normalized_signal_candidate_id for c in s07.normalized_signal_candidates}
    motor_b_candidates = [
        c for c in s07.normalized_signal_candidates if c.source_input_id == normalized_b.normalized_input_id
    ]
    assert len(motor_b_candidates) == 1
    assert set(s07.fused_signal_candidate.input_candidate_ids) == candidate_ids

    package = s07.risk_handoff_package
    assert package.target_stage == "08 Risk Engine"
    assert package.related_fused_signal_candidate_id == s07.fused_signal_candidate.fused_signal_candidate_id
    assert (
        package.related_confidence_governance_result_id
        == s07.confidence_governance_result.confidence_governance_result_id
    )

    assert s08.input_package.source_risk_handoff_package_id == package.risk_handoff_package_id
    assert s08.input_package.intake_status == "intake_accepted_for_risk_review"
    assert s08.risk_decision.related_stage08_input_package_id == s08.input_package.stage08_input_package_id
    assert s08.audit_trace.decision_hash


def test_blocked_governance_propagates_through_chain(chain) -> None:
    s07 = chain["stage07"]
    s08 = chain["stage08"]
    for artifact in (
        s07.normalized_motor_b_input,
        s07.fused_signal_candidate,
        s07.risk_handoff_package,
        s08.input_package,
    ):
        assert artifact.evidence_completeness_level == "framework_only"
        assert artifact.empirical_results_available is False
        assert artifact.paper_trading_ready is False
        assert artifact.handoff_to_09 == "blocked"
        assert artifact.downstream_operational_eligibility == "blocked"

    package = s07.risk_handoff_package
    assert package.risk_handoff_status == "blocked"
    assert package.confidence_status == "confidence_not_available"
    assert package.confidence_score is None
    assert package.final_signal_confidence_score is None
    assert package.strategy_promotion_status == "not_promoted"
    for usage in ("paper_trading", "live_trading", "capital_allocation", "strategy_promotion"):
        assert usage in package.forbidden_downstream_usage


def test_stage08_risk_decision_blocks(chain) -> None:
    s08 = chain["stage08"]
    decision = s08.risk_decision
    assert decision.risk_decision_status == "blocked"
    assert decision.operational_status == "non_operational"
    assert decision.risk_approval is False
    assert decision.paper_trading_ready is False
    assert decision.handoff_to_09 == "blocked"
    assert decision.stage_09_operational_start_allowed is False
    assert decision.capital_allocation_ready is False
    assert decision.live_trading_ready is False
    assert all(gate.passed is False and gate.gate_status == "blocked" for gate in s08.gate_results)
    assert set(s08.input_package.blocking_gaps) <= set(decision.blocking_gaps)


def test_chain_is_deterministic() -> None:
    first07, first08 = _run_chain(_stage06_handoff()[3].to_dict())
    second07, second08 = _run_chain(_stage06_handoff()[3].to_dict())
    assert (
        first07.risk_handoff_package.risk_handoff_package_id
        == second07.risk_handoff_package.risk_handoff_package_id
    )
    assert first08.risk_decision.risk_decision_id == second08.risk_decision.risk_decision_id


# --- Invalid or incomplete handoffs ---


def test_stage06_rejects_inconsistent_registry_lineage() -> None:
    record = _stage06_handoff()[2]
    tampered = replace(record, registry_record_id="raw-registry-tampered")
    with pytest.raises(ValueError):
        _handoff.create_raw_diagnostics_handoff_contract(tampered)


def test_incomplete_stage06_handoff_fails_closed_and_stays_blocked() -> None:
    payload = _stage06_handoff()[3].to_dict()
    del payload["handoff_contract_id"]
    s07, s08 = _run_chain(payload)

    assert s07.normalized_motor_b_input.normalization_status == (
        "rejected_missing_required_fields_fail_closed"
    )
    assert "missing_handoff_contract_id" in s07.risk_handoff_package.blocking_gaps
    assert "missing_handoff_contract_id" in s08.risk_decision.blocking_gaps
    assert s08.risk_decision.risk_decision_status == "blocked"
    assert s08.risk_decision.risk_approval is False


def test_invalid_stage06_scope_fails_closed() -> None:
    payload = _stage06_handoff()[3].to_dict()
    payload["output_scope"] = "empirical_backtest"
    s07, s08 = _run_chain(payload)

    assert s07.normalized_motor_b_input.normalization_status == (
        "rejected_missing_required_fields_fail_closed"
    )
    assert "output_scope_invalid" in s08.risk_decision.blocking_gaps
    assert s08.risk_decision.risk_decision_status == "blocked"


def test_stage08_rejects_raw_stage06_contract_bypassing_stage07() -> None:
    contract = _stage06_handoff()[3]
    with pytest.raises(Stage08IntakeError):
        S08["dry_run"].run_stage08_dry_run(contract.to_dict())


def test_stage08_rejects_stage07_intermediate_artifacts(chain) -> None:
    s07 = chain["stage07"]
    for artifact in (s07.normalized_motor_b_input, s07.fused_signal_candidate):
        with pytest.raises(Stage08IntakeError):
            S08["dry_run"].run_stage08_dry_run(artifact.to_dict())


def test_stage08_rejects_package_with_wrong_target(chain) -> None:
    payload = chain["stage07"].risk_handoff_package.to_dict()
    payload["target_stage"] = "09 Paper Trading"
    with pytest.raises(Stage08IntakeError):
        S08["dry_run"].run_stage08_dry_run(payload)


def test_stage08_rejects_package_missing_critical_field(chain) -> None:
    payload = chain["stage07"].risk_handoff_package.to_dict()
    del payload["confidence_score"]
    with pytest.raises(Stage08IntakeError):
        S08["dry_run"].run_stage08_dry_run(payload)


# --- Risk Engine veto ---


def test_risk_engine_veto_holds_against_optimistic_upstream_claims(chain) -> None:
    payload = chain["stage07"].risk_handoff_package.to_dict()
    payload.update(
        {
            "risk_handoff_status": "approved",
            "evidence_completeness_level": "empirically_validated",
            "empirical_results_available": True,
            "confidence_status": "confidence_available",
            "confidence_score": 0.95,
            "final_signal_confidence_score": 0.95,
            "paper_trading_ready": True,
            "handoff_to_09": "open",
            "downstream_operational_eligibility": "eligible",
            "strategy_promotion_status": "promoted",
        }
    )
    decision = S08["dry_run"].run_stage08_dry_run(payload).risk_decision

    assert decision.risk_decision_status == "blocked"
    assert decision.risk_approval is False
    assert decision.paper_trading_ready is False
    assert decision.handoff_to_09 == "blocked"
    assert decision.stage_09_operational_start_allowed is False
    assert decision.capital_allocation_ready is False
    assert decision.live_trading_ready is False
