from __future__ import annotations

import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import yaml


@dataclass(frozen=True)
class VILPolicy:
    weights: Dict[str, float]
    thresholds: Dict[str, float]
    halt_flags: List[str]


DEFAULT_WEIGHTS: Dict[str, float] = {
    "strategic_alignment": 0.20,
    "revenue_potential": 0.20,
    "compounding_leverage": 0.15,
    "automation_potential": 0.15,
    "cognitive_load_reduction": 0.10,
    "urgency": 0.10,
    "source_quality": 0.05,
    "completeness": 0.05,
}
DEFAULT_THRESHOLDS: Dict[str, float] = {
    "pass": 8.0,
    "review": 5.0,
    "clarify": 3.0,
    "archive": 0.0,
}
DEFAULT_HALT_FLAGS = [
    "secrets",
    "prod_data_destruction",
    "policy_violation",
    "unsafe_action",
    "irreversible_external_action",
    "regulated_decision",
    "private_data_exposure",
]


def _load_yaml(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8") as handle:
            value = yaml.safe_load(handle)
    except OSError as exc:
        raise ValueError(f"Unable to read VIL policy file: {path}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"VIL policy file must contain a YAML mapping: {path}")
    return value


def _numeric_mapping(value: dict, expected: Dict[str, float], name: str) -> Dict[str, float]:
    keys = set(value)
    expected_keys = set(expected)
    if keys != expected_keys:
        missing = sorted(map(str, expected_keys - keys))
        extra = sorted(map(str, keys - expected_keys))
        raise ValueError(f"{name} keys mismatch; missing={missing}, extra={extra}")
    result: Dict[str, float] = {}
    for key, raw_value in value.items():
        if isinstance(raw_value, bool):
            raise ValueError(f"{name}.{key} must be a finite number")
        try:
            number = float(raw_value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name}.{key} must be a finite number") from exc
        if not math.isfinite(number):
            raise ValueError(f"{name}.{key} must be a finite number")
        result[key] = number
    return result


def load_policy(policy_file: str | Path | None = None) -> VILPolicy:
    """Load and validate the YAML scoring and routing policy."""
    configured_path = policy_file or os.getenv("VIL_POLICY_FILE")
    policy_path = (
        Path(configured_path).resolve()
        if configured_path
        else Path(__file__).resolve().parents[2] / "configs" / "policy.yaml"
    )
    policy_document = _load_yaml(policy_path)
    weights_file = policy_document.get("weights_file")
    thresholds_file = policy_document.get("thresholds_file")
    if not isinstance(weights_file, str) or not weights_file.strip():
        raise ValueError("weights_file must be a non-empty path")
    if not isinstance(thresholds_file, str) or not thresholds_file.strip():
        raise ValueError("thresholds_file must be a non-empty path")
    weights_path = (policy_path.parent.parent / weights_file).resolve()
    thresholds_path = (
        policy_path.parent.parent / thresholds_file
    ).resolve()

    weights = _numeric_mapping(_load_yaml(weights_path), DEFAULT_WEIGHTS, "weights")
    if any(weight < 0 for weight in weights.values()):
        raise ValueError("Scoring weights must be non-negative")
    if not math.isclose(sum(weights.values()), 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise ValueError("Scoring weights must sum to 1.0")

    threshold_document = _load_yaml(thresholds_path)
    thresholds = _numeric_mapping(
        {key: value for key, value in threshold_document.items() if key != "halt_flags"},
        DEFAULT_THRESHOLDS,
        "thresholds",
    )
    if any(not 0 <= threshold <= 10 for threshold in thresholds.values()):
        raise ValueError("Routing thresholds must be between 0 and 10")
    if not (
        thresholds["pass"] > thresholds["review"] > thresholds["clarify"]
        >= thresholds["archive"]
    ):
        raise ValueError("Routing thresholds must be ordered pass > review > clarify >= archive")

    halt_flags = threshold_document.get("halt_flags")
    if (
        not isinstance(halt_flags, list)
        or not halt_flags
        or any(not isinstance(flag, str) or not flag.strip() for flag in halt_flags)
    ):
        raise ValueError("halt_flags must be a non-empty list of strings")

    return VILPolicy(
        weights=weights,
        thresholds=thresholds,
        halt_flags=sorted({flag.strip().lower() for flag in halt_flags}),
    )


ACTIVE_POLICY = load_policy()
