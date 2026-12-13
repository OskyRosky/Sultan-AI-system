"""V1 handoff regression test: 04 Research Layer -> 05 Strategy Engine.

Stage 05 does not import Stage 04 code. It keeps its own copy of the Stage 04
lifecycle vocabulary in `strategy/inputs_contract.py::SourceStatus`. This test
detects drift between that copy and the vocabularies Stage 04 actually
validates against (`research/hypothesis_registry.py::VALID_STATUSES` and
`research/findings_registry.py::VALID_STATUSES`), reading both sides from their
implementations. It also checks that Stage 05's separate eligibility decisions
still map to exactly one status that Stage 04 can emit for each input type.

No market data, Parquet, PostgreSQL or external services are used.
"""

from __future__ import annotations

from dataclasses import replace
import importlib.util
from pathlib import Path
import sys

import pytest


REPO_ROOT = Path(__file__).resolve().parents[2]
V1_ROOT = REPO_ROOT / "V1"  # stage folders archived under V1/
STAGE04_RESEARCH = V1_ROOT / "04 Research Layer" / "research"
STAGE05_ROOT = V1_ROOT / "05 Strategy Engine"


def _load_stage04_module(name: str):
    spec = importlib.util.spec_from_file_location(
        f"stage04_{name}", STAGE04_RESEARCH / f"{name}.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


STAGE04_HYPOTHESIS_STATUSES = tuple(_load_stage04_module("hypothesis_registry").VALID_STATUSES)
STAGE04_FINDING_STATUSES = tuple(_load_stage04_module("findings_registry").VALID_STATUSES)

if str(STAGE05_ROOT) not in sys.path:
    sys.path.insert(0, str(STAGE05_ROOT))

from mockups.strategy_inputs_contract_mockups import (  # noqa: E402
    FICTITIOUS_FINDING_ELIGIBLE,
    FICTITIOUS_HYPOTHESIS_ELIGIBLE,
)
from strategy.inputs_contract import (  # noqa: E402
    SourceStatus,
    decide_strategy_input_eligibility,
)


STAGE05_SOURCE_STATUSES = tuple(status.value for status in SourceStatus)


def test_stage04_vocabularies_are_loaded() -> None:
    assert STAGE04_HYPOTHESIS_STATUSES
    assert STAGE04_FINDING_STATUSES


@pytest.mark.parametrize(
    "status",
    sorted(set(STAGE04_HYPOTHESIS_STATUSES) | set(STAGE04_FINDING_STATUSES)),
)
def test_every_stage04_status_is_known_to_stage05(status) -> None:
    assert status in STAGE05_SOURCE_STATUSES, (
        f"Stage 04 emits '{status}', which Stage 05 SourceStatus does not define"
    )


@pytest.mark.parametrize("status", sorted(STAGE05_SOURCE_STATUSES))
def test_every_stage05_status_is_emitted_by_stage04(status) -> None:
    assert status in set(STAGE04_HYPOTHESIS_STATUSES) | set(STAGE04_FINDING_STATUSES), (
        f"Stage 05 SourceStatus defines '{status}', which no Stage 04 registry emits"
    )


def _eligible_statuses(template, statuses) -> list[str]:
    return [
        status
        for status in statuses
        if decide_strategy_input_eligibility(
            replace(template, source_status=status)
        ).eligible_for_strategy_design
    ]


def test_exactly_one_stage04_hypothesis_status_is_eligible_in_stage05() -> None:
    eligible = _eligible_statuses(FICTITIOUS_HYPOTHESIS_ELIGIBLE, STAGE04_HYPOTHESIS_STATUSES)
    assert len(eligible) == 1, eligible


def test_exactly_one_stage04_finding_status_is_eligible_in_stage05() -> None:
    eligible = _eligible_statuses(FICTITIOUS_FINDING_ELIGIBLE, STAGE04_FINDING_STATUSES)
    assert len(eligible) == 1, eligible
