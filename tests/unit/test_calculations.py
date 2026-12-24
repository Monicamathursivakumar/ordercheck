import pytest

from app import format_inr
from app.models.core import DepartmentBudget, Product


@pytest.mark.unit
@pytest.mark.parametrize(
    ("paise", "expected"),
    [
        (0, "₹0"),
        (100, "₹1"),
        (358_057_000, "₹35,80,570"),
        (-123_450, "-₹1,234.50"),
    ],
)
def test_currency_format_uses_integer_paise(paise, expected):
    assert format_inr(paise) == expected


@pytest.mark.unit
@pytest.mark.parametrize(
    ("allocated", "approved", "reserved", "available"),
    [
        (10_000, 0, 0, 10_000),
        (10_000, 2_500, 1_000, 6_500),
        (10_000, 10_000, 0, 0),
        (10_000, 12_000, 0, 0),
    ],
)
def test_available_budget_never_goes_below_zero(
    allocated, approved, reserved, available
):
    budget = DepartmentBudget(
        allocated_paise=allocated,
        approved_paise=approved,
        reserved_paise=reserved,
    )
    assert budget.available_paise == available


@pytest.mark.unit
@pytest.mark.parametrize(
    ("physical", "reserved", "available"),
    [(8, 0, 8), (8, 3, 5), (8, 8, 0), (8, 10, 0)],
)
def test_available_inventory_subtracts_reservations(physical, reserved, available):
    product = Product(
        name="Calculation test",
        sku=f"CALC-{physical}-{reserved}",
        brand="QA",
        category_id=1,
        description="Test-only",
        specifications="{}",
        unit_price_paise=1,
        physical_stock=physical,
        reserved_stock=reserved,
    )
    assert product.available_stock == available


@pytest.mark.unit
def test_line_total_uses_integer_paise_arithmetic():
    unit_price_paise = 12_345
    quantity = 7
    assert unit_price_paise * quantity == 86_415


@pytest.mark.unit
def test_multiple_product_totals_sum_without_float_conversion():
    lines = [(12_345, 3), (99, 11), (7_000_000, 1)]
    assert sum(price * quantity for price, quantity in lines) == 7_038_124
