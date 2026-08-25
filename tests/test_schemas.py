"""P0.2 proof. Two halves, per the ladder's Proof line.

Half one -- `model_json_schema()` emits for each. This is the half that is easy
to under-test: what matters is not that a schema *exists* but that the
constraints survive the trip into it. A `max_length=400` that Pydantic enforces
locally but never emits is worthless, because the provider never sees it and the
model is never constrained -- the cap would only fire after the tokens were
already paid for.

Half two -- a deliberately invalid instance raises ValidationError, once per
constraint the design actually leans on.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel, ValidationError

from agent.models import RootCauseClass
from agent.schemas import Evidence, Hypothesis, Remediation, TriageResult

ALL_SCHEMAS: tuple[type[BaseModel], ...] = (TriageResult, Evidence, Hypothesis, Remediation)


def _valid_evidence() -> dict[str, object]:
    return {
        "id": "E1",
        "source": "metrics",
        "tool_call": "metrics.get_service_golden_signals(service='order-service')",
        "observation": "agroal.available at 0 for 4m, awaiting count 18 and rising",
        "relevance": "strong",
        "timestamp_window": ("2026-08-25T10:00:00Z", "2026-08-25T10:05:00Z"),
        "raw_ref": "s3://runs/abc/metrics.json",
    }


def _valid_hypothesis() -> dict[str, object]:
    return {
        "root_cause": "Connections held across a synchronization barrier",
        "root_cause_class": RootCauseClass.POOL_EXHAUSTION,
        "mechanism_class": "barrier_contention",
        "culprit_service": "order-service",
        "culprit_component": "OrderBatchProcessor.processBatch",
        "confidence": 0.82,
        "supporting_evidence": ["E1", "E2"],
        "contradicting_evidence": [],
        "influenced_by_memory": [],
        "reasoning": "Sawtooth pool-wait pattern rules out flat saturation.",
    }


# --- half one: the schema emits, and the constraints are in it ----------------


@pytest.mark.parametrize("schema", ALL_SCHEMAS, ids=lambda s: s.__name__)
def test_json_schema_emits(schema: type[BaseModel]) -> None:
    emitted = schema.model_json_schema()
    assert emitted["properties"], schema.__name__


@pytest.mark.parametrize("schema", ALL_SCHEMAS, ids=lambda s: s.__name__)
def test_unknown_fields_are_closed_in_the_emitted_schema(schema: type[BaseModel]) -> None:
    # OpenAI strict json_schema mode requires this key; without it a model can
    # invent fields and P0.4 cannot count that as a conformance failure.
    assert schema.model_json_schema()["additionalProperties"] is False


def test_the_400_char_cap_reaches_the_provider() -> None:
    assert Evidence.model_json_schema()["properties"]["observation"]["maxLength"] == 400


def test_the_confidence_bounds_reach_the_provider() -> None:
    confidence = Hypothesis.model_json_schema()["properties"]["confidence"]
    assert confidence["minimum"] == 0
    assert confidence["maximum"] == 1


def test_the_at_least_one_evidence_rule_reaches_the_provider() -> None:
    supporting = Hypothesis.model_json_schema()["properties"]["supporting_evidence"]
    assert supporting["minItems"] == 1


def test_literal_inlines_but_enum_emits_a_ref() -> None:
    # The P0.2 lesson, asserted rather than asserted-about: Literal and Enum do
    # NOT serialize the same way, and $ref/$defs is the weaker path across
    # providers (SPEC.md §2.4). If a provider fails only on Hypothesis, this is
    # the first thing to suspect.
    evidence_source = Evidence.model_json_schema()["properties"]["source"]
    assert evidence_source["enum"] == [
        "metrics",
        "logs",
        "k8s",
        "code",
        "runbook",
        "memory",
        "web",
        "vision",
    ]
    assert "$ref" not in evidence_source

    hypothesis_schema = Hypothesis.model_json_schema()
    assert "$ref" in hypothesis_schema["properties"]["root_cause_class"]
    assert "RootCauseClass" in hypothesis_schema["$defs"]


def test_nullable_fields_are_still_required() -> None:
    # Pydantic v2 dropped v1's "Optional implies a default". `raw_ref: str | None`
    # is therefore required-but-nullable, which is what we want at an LLM
    # boundary: the model must say "no pointer" rather than omit the key, and
    # OpenAI strict mode requires every property in `required` anyway.
    assert "raw_ref" in Evidence.model_json_schema()["required"]


# --- half two: deliberately invalid instances -------------------------------


def test_the_valid_fixtures_are_actually_valid() -> None:
    # Guard rail. Every negative test below mutates these, so if a fixture rots
    # the negatives could pass for the wrong reason.
    Evidence.model_validate(_valid_evidence())
    Hypothesis.model_validate(_valid_hypothesis())


def test_observation_over_400_chars_is_rejected() -> None:
    payload = _valid_evidence() | {"observation": "x" * 401}
    with pytest.raises(ValidationError):
        Evidence.model_validate(payload)


def test_an_invented_root_cause_class_is_rejected() -> None:
    # The whole point of P0.1's closed enum: a confident wrong answer becomes a
    # countable parse failure instead of an unfalsifiable string.
    payload = _valid_hypothesis() | {"root_cause_class": "thread_pool_starvation"}
    with pytest.raises(ValidationError):
        Hypothesis.model_validate(payload)


@pytest.mark.parametrize("confidence", [-0.01, 1.01])
def test_confidence_outside_zero_to_one_is_rejected(confidence: float) -> None:
    with pytest.raises(ValidationError):
        Hypothesis.model_validate(_valid_hypothesis() | {"confidence": confidence})


def test_a_hypothesis_with_no_supporting_evidence_is_rejected() -> None:
    # An ungrounded claim cannot even be constructed -- §6.6's grounding rule
    # enforced by the type system, before the validator node ever runs.
    with pytest.raises(ValidationError):
        Hypothesis.model_validate(_valid_hypothesis() | {"supporting_evidence": []})


def test_an_extra_field_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Evidence.model_validate(_valid_evidence() | {"severity_guess": "high"})


def test_triage_must_select_at_least_one_investigator() -> None:
    # An empty fan-out would produce an investigation with zero evidence and a
    # ranker asked to rank nothing.
    with pytest.raises(ValidationError):
        TriageResult.model_validate(
            {
                "severity": "critical",
                "blast_radius": ["order-service"],
                "selected_investigators": [],
                "memory_query": "pool exhaustion order-service",
            }
        )


def test_an_unknown_investigator_is_rejected() -> None:
    with pytest.raises(ValidationError):
        TriageResult.model_validate(
            {
                "severity": "critical",
                "blast_radius": ["order-service"],
                "selected_investigators": ["metrics", "tracing"],
                "memory_query": "pool exhaustion order-service",
            }
        )


def test_remediation_risk_is_closed() -> None:
    with pytest.raises(ValidationError):
        Remediation.model_validate(
            {
                "action": "Raise the Agroal pool ceiling to 60",
                "risk": "catastrophic",
                "is_mitigation_only": True,
                "rollback_plan": "helm rollback order-service",
                "proposed_patch": None,
            }
        )


# --- the docstring-is-a-prompt rule ------------------------------------------

# Pydantic promotes a class docstring into the emitted schema's `description`,
# which means it is shipped to the provider on every call. Discovered at P0.2:
# an internal derivation note in TriageResult's docstring was 38% of that
# schema's payload -- paid tokens, and instructions the model was never meant to
# read, inside the exact schema the P0.4 conformance gate is measured on.
AGENT_FACING_MARKERS = ("SPEC.md", "GRANDPLAN", "§", "P0.", "TODO", "DERIVED")


@pytest.mark.parametrize("schema", ALL_SCHEMAS, ids=lambda s: s.__name__)
def test_docstrings_are_model_facing_not_agent_facing(schema: type[BaseModel]) -> None:
    description = schema.model_json_schema().get("description", "")
    for marker in AGENT_FACING_MARKERS:
        assert marker not in description, (
            f"{schema.__name__}: '{marker}' in the docstring is shipped to the provider. "
            "Agent-facing prose belongs in a # comment."
        )
    assert len(description) <= 120, (
        f"{schema.__name__}: docstring is {len(description)} chars of prompt on every call."
    )
