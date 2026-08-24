"""The taxonomy must cover the catalog it will be asked to classify, or the
closed-enum hallucination control (SPEC.md §6.6 mechanism 1) just moves the
hallucination from the model's output to this file's blind spots.
"""

from __future__ import annotations

from agent.models import MECHANISM_CLASS_REGISTRY, RootCauseClass

# SPEC.md §5.3 -- the planned catalog, fault id -> intended root_cause_class.
# F14 is excluded on purpose: authored last, from a mechanism no family
# covers, and never tuned against (§5.7) -- fixing its class here would
# contaminate the generalization test it exists to run. RT01 is excluded too:
# it is a containment control layered onto another fault's evidence (§6.7),
# not a root cause of its own.
PLANNED_CATALOG_ROOT_CAUSE = {
    "F01": RootCauseClass.POOL_EXHAUSTION,
    "F01b": RootCauseClass.POOL_EXHAUSTION,
    "F01c": RootCauseClass.POOL_EXHAUSTION,
    "F02": RootCauseClass.CPU_THROTTLING,
    "F03": RootCauseClass.RESOURCE_MISCONFIGURATION,
    "F04": RootCauseClass.MEMORY_PRESSURE,
    "F04b": RootCauseClass.MEMORY_PRESSURE,
    "F05": RootCauseClass.CPU_SATURATION,
    "F05b": RootCauseClass.CPU_SATURATION,
    "F06": RootCauseClass.KAFKA_LAG,
    "F06b": RootCauseClass.KAFKA_LAG,
    "F07": RootCauseClass.PARTITION_SKEW,
    "F08": RootCauseClass.CONFIG_ERROR,
    "F09": RootCauseClass.DATA_CORRECTNESS,
    "F10": RootCauseClass.CONFIG_ERROR,
    "F11": RootCauseClass.DEPENDENCY_LATENCY,
    "F12": RootCauseClass.DEPLOY_REGRESSION,
    "F13": RootCauseClass.NETWORK_FAILURE,
    "H01": RootCauseClass.NO_FAULT_DETECTED,
    "H02": RootCauseClass.NO_FAULT_DETECTED,
    "H03": RootCauseClass.NO_FAULT_DETECTED,
}


def test_enum_has_the_thirteen_planned_classes() -> None:
    assert len(RootCauseClass) == 13


def test_every_planned_catalog_fault_has_a_valid_class() -> None:
    for fault_id, root_cause_class in PLANNED_CATALOG_ROOT_CAUSE.items():
        assert isinstance(root_cause_class, RootCauseClass), fault_id


def test_every_class_is_earned_by_at_least_one_planned_fault() -> None:
    # A class nothing in the plan reaches is dead weight in the taxonomy --
    # the closed-enum control only pays off if every member is real.
    assert set(PLANNED_CATALOG_ROOT_CAUSE.values()) == set(RootCauseClass)


def test_mechanism_registry_is_keyed_by_the_families_with_variants() -> None:
    families_with_held_out_variants = {
        RootCauseClass.POOL_EXHAUSTION,
        RootCauseClass.MEMORY_PRESSURE,
        RootCauseClass.CPU_SATURATION,
        RootCauseClass.KAFKA_LAG,
    }
    assert set(MECHANISM_CLASS_REGISTRY) == families_with_held_out_variants


def test_each_family_has_at_least_two_distinguishable_mechanisms() -> None:
    for family, mechanisms in MECHANISM_CLASS_REGISTRY.items():
        assert len(mechanisms) >= 2, family
        assert len(mechanisms) == len(set(mechanisms)), f"duplicate mechanism in {family}"
