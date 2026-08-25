"""The four structured-output schemas the graph exchanges (SPEC.md §6.4).

These are not data-transfer objects. They are the *grammar the model is forced
to speak in*: each one is handed to a provider as a JSON Schema and constrains
decoding, so every constraint here is a hallucination control or a cost control
that runs before a single token is interpreted.

`InvestigationState`, `RecalledIncident`, `GroundingReport` and `ModelCall` also
live in §6.4 but belong to later steps -- they are deliberately absent.

RULE, enforced by tests/test_schemas.py: **a class docstring is model-facing, a
`#` comment is agent-facing.** Pydantic promotes the docstring into the emitted
JSON Schema's `description`, so build commentary written there is shipped to the
provider on every call -- it costs tokens and pollutes the P0.4 conformance
measurement with instructions the model was never meant to read.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from agent.models import RootCauseClass

# The four investigators of the §6.2 fan-out. A Literal rather than an Enum on
# purpose: triage picks from a fixed, tiny set that has no behaviour attached,
# and Literal inlines into the emitted JSON Schema instead of emitting a $ref
# into $defs -- which matters because provider structured-output support for
# $ref resolution is the thinner, more variable path (SPEC.md §2.4). Contrast
# RootCauseClass on Hypothesis below, which stays an Enum because it is shared
# vocabulary with the fault catalog and the scorer.
Investigator = Literal["metrics", "logs", "deploy", "config"]


# Shared config: an unexpected field is an error, not a shrug. Pydantic's
# default is to silently drop unknown keys; at an LLM boundary that is exactly
# backwards -- a model inventing a plausible extra field is the failure mode
# P0.4 exists to measure, and a silent drop makes it unmeasurable.
# `extra="forbid"` also emits `additionalProperties: false`, which OpenAI's
# strict json_schema mode requires (P0.3). No docstring: a base-class docstring
# is not inherited into subclass schemas today, but the rule stays uniform.
class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# DERIVED, NOT QUOTED -- agent-facing note, deliberately NOT a docstring.
# SPEC.md §6.4 references `triage: TriageResult` but never prints its fields.
# The four below are the four responsibilities the §6.2 topology box assigns to
# the TRIAGE node, one field each: "severity, blast radius, investigator
# selection, memory query". Recorded as a derivation in GRANDPLAN §2 -- if the
# spec's own field list surfaces later, this is the schema to reconcile against.
class TriageResult(_Strict):
    """Initial assessment of an alert: how bad, how wide, who investigates."""

    severity: Literal["critical", "warning", "info"]
    blast_radius: list[str]  # service names believed affected; not yet registry-validated
    selected_investigators: list[Investigator] = Field(min_length=1)
    memory_query: str


# §6.3 caps the payload, not the count -- see the observation field below.
class Evidence(_Strict):
    """A single observation an investigator made, with the tool call that produced it."""

    id: str
    source: Literal["metrics", "logs", "k8s", "code", "runbook", "memory", "web", "vision"]
    tool_call: str  # exact tool + args, for reproducibility
    observation: str = Field(max_length=400)  # forces summarization, not dumping
    relevance: Literal["strong", "weak", "contradicting"]  # self-ranked; aggregator prunes on it
    timestamp_window: tuple[str, str]
    raw_ref: str | None  # pointer, never inlined -- full data retrievable, out of context
    contains_untrusted: bool = False  # log-derived, so attacker-influenced (§6.7)


# §6.6: grounding is enforced structurally here (min_length=1) and again by a
# dedicated validator node -- prompt instructions alone were never the control.
class Hypothesis(_Strict):
    """A candidate root cause. Every claim must cite the ids of the evidence supporting it."""

    root_cause: str
    root_cause_class: RootCauseClass  # closed enum -- an invented value is a parse error
    mechanism_class: str | None
    culprit_service: str  # validated against the live service registry in a later phase
    culprit_component: str | None  # validated via code.find_symbol, later phase
    confidence: float = Field(ge=0, le=1)
    supporting_evidence: list[str] = Field(min_length=1)  # ungrounded claim -> ValidationError
    contradicting_evidence: list[str]
    influenced_by_memory: list[str]  # drop this and the anchoring eval (§8.9) collapses
    reasoning: str


# `is_mitigation_only` forces the junior/senior distinction and is scored (§6.4).
class Remediation(_Strict):
    """The proposed fix, its risk, and how to undo it."""

    action: str
    risk: Literal["low", "medium", "high"]
    is_mitigation_only: bool  # band-aid vs real fix
    rollback_plan: str
    proposed_patch: str | None


if __name__ == "__main__":
    # The P0.2 Proof line, runnable:
    #   uv run python -m agent.schemas
    # Kept here rather than in a script because the thing being proved is a
    # property of this module, and the next agent should not have to find it.
    import json

    for model in (TriageResult, Evidence, Hypothesis, Remediation):
        print(f"--- {model.__name__} ---")
        print(json.dumps(model.model_json_schema(), indent=2))
