"""Block A audit remediation test for finding A-03.

The normal Stage 06 adapter entry point must apply the official Stage 05
StrategyDossier validator. Uses the fictitious Stage 05 dossier and the local
Stage 03 feature snapshot (see finding F-17: the parquet files are local and
not tracked by git).
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys

import pytest


BACKTESTING_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKTESTING_ROOT.parents[0]
STRATEGY_ENGINE_ROOT = REPO_ROOT / "05 Strategy Engine"
if str(BACKTESTING_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKTESTING_ROOT))
if str(STRATEGY_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(STRATEGY_ENGINE_ROOT))

from adapters.strategy_dossier_adapter import adapt_strategy_dossier  # noqa: E402
from loaders.feature_snapshot_loader import FeatureSnapshotLoader  # noqa: E402
from mockups.strategy_dossier_mockups import FICTITIOUS_STRATEGY_DOSSIER  # noqa: E402
from packages.input_package_builder import InputPackageBuilder  # noqa: E402
from reports.strategy_dossier import DossierHandoffStatus  # noqa: E402


MANIFEST_PATH = REPO_ROOT / (
    "03 Feature Engineering/manifests/"
    "feature_snapshot_technical_v1_1_0_0_20260608_163510.json"
)
SCHEMA_PATH = REPO_ROOT / "03 Feature Engineering/schemas/feature_snapshot_manifest_schema.json"


def _input_package():
    loaded_snapshot = FeatureSnapshotLoader(MANIFEST_PATH, schema_path=SCHEMA_PATH).load()
    return InputPackageBuilder(loaded_snapshot).build()


@pytest.mark.parametrize(
    ("changes", "detail"),
    [
        ({"sections": ()}, "sections must contain at least one item"),
        ({"candidate_id": "unrelated-candidate-id"}, "candidate_id must match the closure record"),
        ({"handoff_status": "unrecognized_handoff_status"}, "handoff_status must be a DossierHandoffStatus"),
    ],
    ids=["empty-sections", "mismatched-candidate-id", "unrecognized-handoff-status"],
)
def test_a03_stage06_intake_rejects_invalid_stage05_dossier(changes, detail) -> None:
    dossier = replace(FICTITIOUS_STRATEGY_DOSSIER, **changes)

    with pytest.raises(ValueError, match="StrategyDossier failed Stage 05 validation") as excinfo:
        adapt_strategy_dossier(_input_package(), dossier)

    assert detail in str(excinfo.value)


def test_a03_valid_dossier_passes_with_non_operational_governance() -> None:
    adapted = adapt_strategy_dossier(_input_package(), FICTITIOUS_STRATEGY_DOSSIER)
    governance = adapted.governance_state

    assert FICTITIOUS_STRATEGY_DOSSIER.handoff_status is (
        DossierHandoffStatus.DOSSIER_PREPARED_PENDING_FINAL_AUDIT
    )
    assert governance.strategy_dossier_bound is True
    assert governance.strategy_dossier_id == FICTITIOUS_STRATEGY_DOSSIER.dossier_id
    assert governance.temporal_admissibility_status == "temporal_admissibility_not_certified"
    assert governance.simulation_status == "backtest_not_implemented"
    assert governance.oos_validation_status == "oos_not_available"
    assert governance.walk_forward_status == "walk_forward_not_available"
    assert governance.robustness_status == "robustness_not_available"
    assert governance.empirical_results_available is False
    assert governance.confidence_status == "confidence_not_available"
    assert governance.confidence_score is None
    assert governance.paper_trading_eligibility == "blocked"
    assert governance.stage_09_readiness == "blocked"
    assert governance.handoff_to_09 == "blocked"
