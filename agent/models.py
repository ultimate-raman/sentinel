"""The closed taxonomy. See SPEC.md §6.6 mechanism 1: a root_cause_class

outside this enum is a parse failure, retried once, then a hard failure --
never free text the ranker can hallucinate into existence.
"""

from __future__ import annotations

from enum import StrEnum


class RootCauseClass(StrEnum):
    POOL_EXHAUSTION = "pool_exhaustion"
    MEMORY_PRESSURE = "memory_pressure"
    CPU_SATURATION = "cpu_saturation"
    CPU_THROTTLING = "cpu_throttling"
    KAFKA_LAG = "kafka_lag"
    PARTITION_SKEW = "partition_skew"
    CONFIG_ERROR = "config_error"
    DEPLOY_REGRESSION = "deploy_regression"
    DEPENDENCY_LATENCY = "dependency_latency"
    DATA_CORRECTNESS = "data_correctness"
    NETWORK_FAILURE = "network_failure"
    RESOURCE_MISCONFIGURATION = "resource_misconfiguration"
    NO_FAULT_DETECTED = "no_fault_detected"


# The four families with held-out variants (SPEC §5.3) share a root_cause_class
# but differ in *mechanism* -- e.g. F01 vs F01c are both pool_exhaustion, and
# telling them apart is exactly the discrimination the memory-anchoring eval
# (§8.9) depends on. Keyed by family, not flattened, so a lookup for "what are
# the known mechanisms of memory_pressure" stays a single dict access.
MECHANISM_CLASS_REGISTRY: dict[RootCauseClass, tuple[str, ...]] = {
    RootCauseClass.POOL_EXHAUSTION: (
        "barrier_contention",  # F01 -- shared latch holds connections, thundering-herd release
        "slow_downstream_hold",  # F01b -- slow downstream keeps connections checked out
        "exception_path_leak",  # F01c -- exception path never returns the connection
    ),
    RootCauseClass.MEMORY_PRESSURE: (
        "allocation_churn",  # F04 -- GC death spiral from allocation churn
        "cache_retention_leak",  # F04b -- cache retains references, blocking collection
    ),
    RootCauseClass.CPU_SATURATION: (
        "catastrophic_backtracking",  # F05 -- ReDoS
        "unbounded_retry_loop",  # F05b -- retry handler spins without bound
    ),
    RootCauseClass.KAFKA_LAG: (
        "slow_consumer",  # F06 -- consumer falls behind its partition
        "poison_pill_retry_storm",  # F06b -- one bad message retried indefinitely
    ),
}
