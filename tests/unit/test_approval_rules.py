from types import SimpleNamespace

import pytest

from app.services.approval_service import evaluate


@pytest.fixture
def default_policy():
    return SimpleNamespace(
        version=7,
        auto_limit_paise=5_000_000,
        senior_limit_paise=10_000_000,
        high_risk_threshold=60,
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    ("amount", "decision"),
    [
        (4_999_900, "automatic"),
        (5_000_000, "automatic"),
        (5_000_100, "manager"),
        (9_999_900, "manager"),
        (10_000_000, "manager"),
        (10_000_100, "senior"),
    ],
)
def test_default_policy_approval_boundaries(default_policy, amount, decision):
    result = evaluate(amount, policy=default_policy)
    assert result["level"] == decision
    assert result["policy_version"] == 7


@pytest.mark.unit
def test_custom_policy_thresholds_are_used(default_policy):
    default_policy.auto_limit_paise = 700_000
    default_policy.senior_limit_paise = 1_500_000

    assert evaluate(700_000, policy=default_policy)["level"] == "automatic"
    assert evaluate(700_001, policy=default_policy)["level"] == "manager"
    assert evaluate(1_500_001, policy=default_policy)["level"] == "senior"


@pytest.mark.unit
@pytest.mark.parametrize("risk_score", [60, 75, 100])
def test_high_risk_escalates_otherwise_automatic_purchase(default_policy, risk_score):
    result = evaluate(100_000, risk_score=risk_score, policy=default_policy)
    assert result["level"] == "manager"
    assert any(factor["rule"] == "RISK-01" for factor in result["factors"])


@pytest.mark.unit
@pytest.mark.parametrize("indicator", ["duplicate", "split"])
def test_duplicate_and_split_indicators_escalate_automatic_decisions(
    default_policy, indicator
):
    result = evaluate(100_000, policy=default_policy, **{indicator: True})
    assert result["level"] == "manager"
    expected_rule = "DUP-01" if indicator == "duplicate" else "SPLIT-01"
    assert any(factor["rule"] == expected_rule for factor in result["factors"])


@pytest.mark.unit
def test_senior_amount_remains_senior_when_duplicate_detected(default_policy):
    result = evaluate(10_000_100, duplicate=True, policy=default_policy)
    assert result["level"] == "senior"
    assert "senior approval" in result["recommendation"]


@pytest.mark.unit
def test_policy_decision_reports_automatic_rule(default_policy):
    result = evaluate(5_000_000, policy=default_policy)
    assert result["factors"][0]["rule"] == "BR-01"
    assert result["factors"][0]["result"] == "passed"
