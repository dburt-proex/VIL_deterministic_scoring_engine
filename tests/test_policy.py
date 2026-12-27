import yaml
import pytest

from app.core.policy import DEFAULT_HALT_FLAGS, DEFAULT_THRESHOLDS, DEFAULT_WEIGHTS, load_policy


def write_policy_files(root, weights=None, thresholds=None):
    config_dir = root / "configs"
    config_dir.mkdir(parents=True)
    (config_dir / "policy.yaml").write_text(
        "weights_file: configs/scoring_weights.yaml\n"
        "thresholds_file: configs/route_thresholds.yaml\n",
        encoding="utf-8",
    )
    (config_dir / "scoring_weights.yaml").write_text(
        yaml.safe_dump(weights or DEFAULT_WEIGHTS), encoding="utf-8"
    )
    (config_dir / "route_thresholds.yaml").write_text(
        yaml.safe_dump(
            {**DEFAULT_THRESHOLDS, "halt_flags": DEFAULT_HALT_FLAGS}
            if thresholds is None
            else thresholds
        ),
        encoding="utf-8",
    )
    return config_dir / "policy.yaml"


def test_load_policy_matches_repository_defaults():
    policy = load_policy()

    assert policy.weights == DEFAULT_WEIGHTS
    assert policy.thresholds == DEFAULT_THRESHOLDS
    assert policy.halt_flags == sorted(DEFAULT_HALT_FLAGS)


def test_load_policy_applies_valid_yaml_overrides(tmp_path):
    weights = dict(DEFAULT_WEIGHTS)
    weights["strategic_alignment"] += 0.05
    weights["revenue_potential"] -= 0.05
    policy_file = write_policy_files(tmp_path, weights=weights)

    policy = load_policy(policy_file)

    assert policy.weights == weights


def test_load_policy_rejects_weights_that_do_not_sum_to_one(tmp_path):
    weights = {**DEFAULT_WEIGHTS, "strategic_alignment": 0.3}
    policy_file = write_policy_files(tmp_path, weights=weights)

    with pytest.raises(ValueError, match="sum to 1.0"):
        load_policy(policy_file)


def test_load_policy_rejects_unordered_thresholds(tmp_path):
    thresholds = {**DEFAULT_THRESHOLDS, "review": 8.5, "halt_flags": DEFAULT_HALT_FLAGS}
    policy_file = write_policy_files(tmp_path, thresholds=thresholds)

    with pytest.raises(ValueError, match="ordered"):
        load_policy(policy_file)
