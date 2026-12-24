import pytest

from app.services.approval_service import evaluate


@pytest.mark.unit
@pytest.mark.parametrize(
    ("amount_paise", "risk_score", "expected_level", "shortfall"),
    [
        (358_056_999, 0, "senior", 0),
        (358_057_000, 0, "senior", 0),
        (358_057_100, 0, "blocked", 100),
        (358_057_001, 0, "blocked", 1),
        (358_057_001, 100, "blocked", 1),
    ],
)
def test_budget_limit_precedes_approval_thresholds(
    amount_paise, risk_score, expected_level, shortfall, app_context, seeded
):
    result = evaluate(
        amount_paise,
        risk_score=risk_score,
        policy=seeded["policy"],
        available_budget_paise=358_057_000,
    )

    assert result["level"] == expected_level
    assert result["budget_shortfall_paise"] == shortfall
