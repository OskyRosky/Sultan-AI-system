"""Block A audit remediation tests for findings A-01 and A-02.

A-01: a promoted hypothesis whose falsification criteria contain only empty or
whitespace strings is ineligible for strategy design.
A-02: registry lineage and closure falsification references are validated at
their source, so an incorrect value is rejected even when every downstream
record repeats it.
All inputs are fictitious mockups. No empirical evidence is involved.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys

import pytest


STRATEGY_ENGINE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STRATEGY_ENGINE_ROOT))

from candidates.candidate_registry import validate_registry_entry  # noqa: E402
from mockups.candidate_registry_mockups import FICTITIOUS_REGISTRY_ENTRY  # noqa: E402
from mockups.quality_gate_mockups import FICTITIOUS_QUALITY_GATE_ASSESSMENT  # noqa: E402
from mockups.strategy_closure_mockups import FICTITIOUS_STRATEGY_CLOSURE_RECORD  # noqa: E402
from mockups.strategy_dossier_mockups import FICTITIOUS_STRATEGY_DOSSIER  # noqa: E402
from mockups.strategy_inputs_contract_mockups import (  # noqa: E402
    FICTITIOUS_FINDING_ELIGIBLE,
    FICTITIOUS_HYPOTHESIS_ELIGIBLE,
)
from quality.quality_gates import validate_quality_gate_assessment  # noqa: E402
from reports.strategy_closure import validate_strategy_closure_record  # noqa: E402
from reports.strategy_dossier import (  # noqa: E402
    DossierHandoffStatus,
    validate_strategy_dossier,
)
from strategy.inputs_contract import (  # noqa: E402
    EligibilityStatus,
    decide_strategy_input_eligibility,
)


UNRELATED_HYPOTHESIS_ID = "unrelated-hypothesis-not-in-candidate"
UNRELATED_FALSIFICATION_REFERENCE = "unrelated-falsification-reference-not-in-chain"


# --- A-01 -------------------------------------------------------------------


@pytest.mark.parametrize(
    "criteria",
    [("",), ("   ",), ("", " ", "\t\n")],
    ids=["empty", "spaces", "mixed-blank"],
)
def test_a01_blank_only_falsification_criteria_are_rejected(criteria) -> None:
    hypothesis = replace(FICTITIOUS_HYPOTHESIS_ELIGIBLE, falsification_criteria=criteria)

    decision = decide_strategy_input_eligibility(hypothesis)

    assert decision.eligible_for_strategy_design is False
    assert decision.eligibility_status is EligibilityStatus.INELIGIBLE_FOR_STRATEGY_DESIGN
    assert decision.falsification_criteria_present is False
    assert "hypothesis falsification criteria are missing" in decision.decision_reason


def test_a01_valid_hypothesis_remains_eligible() -> None:
    decision = decide_strategy_input_eligibility(FICTITIOUS_HYPOTHESIS_ELIGIBLE)

    assert decision.eligible_for_strategy_design is True
    assert decision.falsification_criteria_present is True


def test_a01_hypothesis_with_one_real_criterion_among_blanks_remains_eligible() -> None:
    hypothesis = replace(
        FICTITIOUS_HYPOTHESIS_ELIGIBLE,
        falsification_criteria=("", "Synthetic rejection criterion exists."),
    )

    decision = decide_strategy_input_eligibility(hypothesis)

    assert decision.eligible_for_strategy_design is True
    assert decision.falsification_criteria_present is True


def test_a01_finding_eligibility_rule_unchanged() -> None:
    decision = decide_strategy_input_eligibility(FICTITIOUS_FINDING_ELIGIBLE)

    assert decision.eligible_for_strategy_design is True
    assert decision.falsification_criteria_present is None


# --- A-02: registry lineage ---------------------------------------------------


@pytest.mark.parametrize(
    "field_name",
    ["source_hypothesis_ids", "signal_ids", "regime_frame_ids", "rule_ids"],
)
def test_a02_registry_rejects_lineage_not_derived_from_candidate(field_name) -> None:
    tampered = replace(FICTITIOUS_REGISTRY_ENTRY, **{field_name: ("unrelated-id",)})

    with pytest.raises(ValueError, match=f"{field_name} must match the strategy candidate lineage"):
        validate_registry_entry(tampered)


def _chain_repeating_unrelated_hypothesis():
    entry = replace(
        FICTITIOUS_REGISTRY_ENTRY,
        source_hypothesis_ids=(UNRELATED_HYPOTHESIS_ID,),
    )
    assessment = replace(FICTITIOUS_QUALITY_GATE_ASSESSMENT, registry_entry=entry)
    closure = replace(
        FICTITIOUS_STRATEGY_CLOSURE_RECORD,
        quality_assessment=assessment,
        source_hypothesis_ids=(UNRELATED_HYPOTHESIS_ID,),
    )
    dossier = replace(
        FICTITIOUS_STRATEGY_DOSSIER,
        closure_record=closure,
        source_hypothesis_ids=(UNRELATED_HYPOTHESIS_ID,),
    )
    return assessment, closure, dossier


def test_a02_unrelated_hypothesis_rejected_when_repeated_downstream() -> None:
    assessment, closure, dossier = _chain_repeating_unrelated_hypothesis()
    message = "source_hypothesis_ids must match the strategy candidate lineage"

    with pytest.raises(ValueError, match=message):
        validate_quality_gate_assessment(assessment)
    with pytest.raises(ValueError, match=message):
        validate_strategy_closure_record(closure)
    with pytest.raises(ValueError, match=message):
        validate_strategy_dossier(dossier)


# --- A-02: closure falsification references -----------------------------------


def _chain_repeating_unrelated_falsification_reference():
    references = (
        *FICTITIOUS_STRATEGY_CLOSURE_RECORD.upstream_falsification_references,
        UNRELATED_FALSIFICATION_REFERENCE,
    )
    closure = replace(
        FICTITIOUS_STRATEGY_CLOSURE_RECORD,
        upstream_falsification_references=references,
    )
    dossier = replace(
        FICTITIOUS_STRATEGY_DOSSIER,
        closure_record=closure,
        upstream_falsification_references=references,
    )
    return closure, dossier


def test_a02_unrelated_falsification_reference_rejected_when_repeated_downstream() -> None:
    closure, dossier = _chain_repeating_unrelated_falsification_reference()
    message = "upstream_falsification_references must match the governed source chain"

    with pytest.raises(ValueError, match=message):
        validate_strategy_closure_record(closure)
    with pytest.raises(ValueError, match=message):
        validate_strategy_dossier(dossier)


# --- A-02: valid lineage reaches the dossier intact ---------------------------


def test_a02_valid_lineage_reaches_dossier_intact() -> None:
    dossier = validate_strategy_dossier(FICTITIOUS_STRATEGY_DOSSIER)
    closure = dossier.closure_record
    entry = closure.quality_assessment.registry_entry
    rules = entry.strategy_candidate.rule_definitions

    expected_hypotheses = tuple(
        dict.fromkeys(rule.signal_definition.source_hypothesis_decision.input_id for rule in rules)
    )
    assert dossier.source_hypothesis_ids == expected_hypotheses
    assert dossier.signal_ids == tuple(dict.fromkeys(r.signal_definition.signal_id for r in rules))
    assert dossier.regime_frame_ids == tuple(dict.fromkeys(r.regime_context_frame.frame_id for r in rules))
    assert dossier.rule_ids == tuple(dict.fromkeys(r.rule_id for r in rules))
    assert dossier.upstream_falsification_references == closure.upstream_falsification_references
    assert entry.falsification_references[0] in dossier.upstream_falsification_references
    assert dossier.handoff_status is DossierHandoffStatus.DOSSIER_PREPARED_PENDING_FINAL_AUDIT
