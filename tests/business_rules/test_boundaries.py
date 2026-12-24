import pytest

from app.services.order_service import create_order
from app.services.approval_service import evaluate


BOUNDARIES = [
    (4_999_999, "automatic"),
    (5_000_000, "automatic"),
    (5_000_001, "manager"),
    (9_999_999, "manager"),
    (10_000_000, "manager"),
    (10_000_001, "senior"),
]


@pytest.mark.business_rules
@pytest.mark.parametrize(("amount_paise", "expected"), BOUNDARIES)
def test_default_approval_policy_paise_boundaries(seeded, amount_paise, expected):
    result = evaluate(amount_paise, policy=seeded["policy"])
    assert result["level"] == expected


@pytest.mark.business_rules
@pytest.mark.parametrize(
    ("available", "amount", "quantity", "stock", "should_pass"),
    [
        (1_000_000, 1_000_000, 1, 1, True),
        (999_999, 1_000_000, 1, 1, False),
        (3_000_000, 1_000_000, 2, 1, False),
        (3_000_000, 1_000_000, 0, 1, False),
    ],
)
def test_budget_and_stock_boundaries_are_independent(
    seeded, available, amount, quantity, stock, should_pass
):
    product = seeded["products"]["standard"]
    budget = seeded["departments"]["IT"].budget
    product.unit_price_paise = amount
    product.physical_stock = stock
    budget.allocated_paise = available
    budget.approved_paise = 0
    budget.reserved_paise = 0
    result, reason, status = create_order(
        seeded["users"]["employee"],
        [{"product": product, "quantity": quantity}],
        "Boundary test request",
        idempotency_key=f"boundary-{available}-{amount}-{quantity}-{stock}",
    )
    assert (status == 201) is should_pass, reason
